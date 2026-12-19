import asyncio
import json
import tempfile
import unittest
from pathlib import Path

from ple_coder.harness.agent import PLECoderAgent, _compute_budget_status
from ple_coder.harness.flexible_dispatch import (
    TrajectoryTelemetryMonitor,
    compute_turn_cost_usd,
    get_model_pricing,
    model_supports_reasoning_effort,
    select_reasoning_effort,
)
from ple_coder.harness.llm_client import (
    AgentAction,
    LLMClient,
    build_openai_request_body,
)
from ple_coder.protocol import LocalWorkspaceBridge, TaskLimits, TaskMessage
from ple_coder.tree.registry import SkillTreeRegistry


class _RecordingEffortLLM(LLMClient):
    model = "gemini-4-argon"

    def __init__(self, actions: list[AgentAction]) -> None:
        self._actions = list(actions)
        self._idx = 0
        self.recorded_efforts: list[str | None] = []
        self.recorded_dts: list[dict] = []

    async def next_action(self, messages: list[dict[str, str]]) -> AgentAction:
        acts = await self.next_actions(messages, max_batch=1)
        return acts[0]

    async def next_actions(
        self,
        messages: list[dict],
        max_batch: int = 6,
        reasoning_effort: str | None = None,
    ) -> list[AgentAction]:
        self.recorded_efforts.append(reasoning_effort)
        if len(messages) > 2:
            try:
                parsed = json.loads(str(messages[-1].get("content", "")))
                if isinstance(parsed, dict) and "dts" in parsed:
                    self.recorded_dts.append(parsed["dts"])
            except Exception:
                pass
        self.last_usage = {
            "model": self.model,
            "input_tokens": 20_000,
            "cache_read_tokens": 16_000,
            "output_tokens": 500 if reasoning_effort == "low" else (1500 if reasoning_effort == "medium" else 4000),
        }
        if self._idx >= len(self._actions):
            return [AgentAction(action="finish", args={"summary": "Done."})]
        act = self._actions[self._idx]
        self._idx += 1
        return [act]


class TestFlexibleDispatchAndTelemetry(unittest.TestCase):
    def test_model_pricing_and_reasoning_effort_safety(self) -> None:
        p_argon = get_model_pricing("google-cloud/gemini-4-argon")
        p_neon = get_model_pricing("google-cloud/gemini-4-neon")
        p_claude = get_model_pricing("google-cloud/claude-opus-5-5")
        self.assertEqual(p_argon.input_per_m, 4.0)
        self.assertEqual(p_argon.output_per_m, 20.0)
        self.assertLess(p_neon.output_per_m, p_argon.output_per_m)
        self.assertEqual(p_claude.cache_read_per_m, 0.20)

        # Exact turn USD calculation with 80% cache hit
        usd = compute_turn_cost_usd(p_argon, input_tokens=100_000, cache_read_tokens=80_000, output_tokens=5_000)
        # uncached 20k * $4/M = $0.08; cached 80k * $0.40/M = $0.032; out 5k * $20/M = $0.10 -> $0.212
        self.assertAlmostEqual(usd, 0.212, places=6)

        # Model API contract safety (ple/docs/models.md)
        self.assertTrue(model_supports_reasoning_effort("gemini-4-argon"))
        self.assertTrue(model_supports_reasoning_effort("gemini-4-neon"))
        self.assertTrue(model_supports_reasoning_effort("gemini-3.5-flash-lite"))
        self.assertTrue(model_supports_reasoning_effort("gpt-oss-120b"))
        self.assertFalse(model_supports_reasoning_effort("claude-opus-5-5"))
        self.assertFalse(model_supports_reasoning_effort("gemma-4-26b"))
        self.assertFalse(model_supports_reasoning_effort("llama-4-maverick"))

        # Request builder enforces Claude / Gemma / Argon contracts
        body_argon_low = build_openai_request_body("gemini-4-argon", [{"role": "user", "content": "hi"}], True, "low")
        self.assertEqual(body_argon_low["reasoning_effort"], "low")
        body_argon_default = build_openai_request_body("gemini-4-argon", [{"role": "user", "content": "hi"}], True)
        self.assertEqual(body_argon_default["reasoning_effort"], "high")
        body_claude = build_openai_request_body("claude-opus-5-5", [{"role": "user", "content": "hi"}], True, "low")
        self.assertNotIn("reasoning_effort", body_claude)
        self.assertNotIn("temperature", body_claude)
        body_gemma = build_openai_request_body("gemma-4-26b", [{"role": "user", "content": "hi"}], True, "low")
        self.assertNotIn("reasoning_effort", body_gemma)

    def test_phase_adaptive_reasoning_effort_selection(self) -> None:
        # Turn 1 -> high
        self.assertEqual(select_reasoning_effort(step_idx=1, budget_phase="explore"), "high")
        # Routine discovery reads -> low
        self.assertEqual(
            select_reasoning_effort(step_idx=5, budget_phase="explore", last_action="read_file", last_ok=True),
            "low",
        )
        self.assertEqual(
            select_reasoning_effort(step_idx=6, budget_phase="explore", last_action="tree_inspect", last_ok=True),
            "low",
        )
        # Calculation / scripting -> medium
        self.assertEqual(
            select_reasoning_effort(step_idx=7, budget_phase="explore", last_action="run_command", last_ok=True),
            "medium",
        )
        # Inflection points -> high
        self.assertEqual(
            select_reasoning_effort(step_idx=8, budget_phase="explore", last_finish_blocked=True),
            "high",
        )
        self.assertEqual(
            select_reasoning_effort(step_idx=9, budget_phase="explore", stall_streak=3),
            "high",
        )
        self.assertEqual(
            select_reasoning_effort(step_idx=10, budget_phase="SYNTHESIS_RESERVE", last_action="read_file"),
            "high",
        )
        # Baseline constant-high ablation
        self.assertEqual(
            select_reasoning_effort(step_idx=5, budget_phase="explore", last_action="read_file", flex_enabled=False),
            "high",
        )

    def test_das_dts_stall_and_wallclock_reserve_trigger(self) -> None:
        mon = TrajectoryTelemetryMonitor(model="gemini-4-argon", timeout_sec=3600.0, stall_threshold=3)
        self.assertTrue(mon.record_step_outcome("read_file", "a.txt", ok=True))
        self.assertEqual(mon.stall_streak, 0)
        # 3 consecutive duplicate/failed turns trigger DTS stall alert
        self.assertFalse(mon.record_step_outcome("read_file", "a.txt", ok=True, deduped=True))
        self.assertFalse(mon.record_step_outcome("read_file", "a.txt", ok=True, deduped=True))
        self.assertFalse(mon.record_step_outcome("run_command", "bad", ok=False))
        self.assertEqual(mon.stall_streak, 3)
        self.assertEqual(mon.stall_breakouts, 1)
        suf = mon.compact_suffix("high")
        self.assertIn("stall_directive", suf)

        # Dual turn + wall-clock reserve triggers even at early step 5 when wall clock is low
        b_wall = _compute_budget_status(step_idx=5, max_steps=90, elapsed_sec=3200.0, timeout_sec=3600.0)
        self.assertEqual(b_wall["phase"], "SYNTHESIS_RESERVE")
        b_final = _compute_budget_status(step_idx=5, max_steps=90, elapsed_sec=3540.0, timeout_sec=3600.0)
        self.assertEqual(b_final["phase"], "FINAL_EMIT")

    def test_end_to_end_agent_flexible_dispatch_and_dts_suffix(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "notes.txt").write_text("Design load = 50 psf", encoding="utf-8")
            tree_path = Path(__file__).resolve().parents[1] / "ple_coder" / "leaves" / "tree.json"
            reg = SkillTreeRegistry.from_file(tree_path)
            llm = _RecordingEffortLLM(
                [
                    AgentAction(action="tree_inspect", args={"node_id": "domains"}),
                    AgentAction(action="read_file", args={"path": "notes.txt"}),
                    AgentAction(action="run_command", args={"command": "python3 -c 'print(50*2)'"}),
                    AgentAction(action="finish", args={"summary": "Verified 100 psf."}),
                ]
            )
            agent = PLECoderAgent(registry=reg, llm=llm, max_steps=30, require_post_write_audit=False, enforce_stratum_coverage=False)
            task = TaskMessage(
                session="flex-test-1",
                instruction="Inspect notes.txt and finish.",
                workdir=str(root),
                limits=TaskLimits(agent_timeout_sec=3600),
            )
            res = asyncio.run(agent.solve(task=task, bridge=LocalWorkspaceBridge(root)))
            self.assertEqual(res.status, "completed")
            # Turn 1: high; Turn 2 (after tree_inspect): low; Turn 3 (after read_file): low; Turn 4 (after run_command): medium
            self.assertEqual(llm.recorded_efforts, ["high", "low", "low", "medium"])
            self.assertTrue(len(llm.recorded_dts) >= 2)
            self.assertGreater(llm.recorded_dts[-1]["usd"], 0.0)
            self.assertEqual(llm.recorded_dts[-1]["cache_pct"], 80.0)


if __name__ == "__main__":
    unittest.main()
