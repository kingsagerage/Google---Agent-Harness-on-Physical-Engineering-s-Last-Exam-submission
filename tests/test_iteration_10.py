"""Unit tests for Iteration 10 (Theorems 30-32, message compaction, TPM delay parsing, usage frames)."""

from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
from pathlib import Path

from experiments.iteration_10_validation import run_validation
from ple_coder.harness.agent import PLECoderAgent, _compact_messages_for_llm
from ple_coder.harness.llm_client import (
    AgentAction,
    LLMClient,
    _parse_retry_delay_sec,
)
from ple_coder.protocol import LocalWorkspaceBridge, TaskMessage
from ple_coder.tree.registry import SkillTreeRegistry

TREE_PATH = Path(__file__).resolve().parent.parent / "ple_coder" / "leaves" / "tree.json"


class TestIteration10CompactionTpmAndUsage(unittest.TestCase):
    def test_theorems_30_31_32_empirical_validation(self) -> None:
        res = run_validation()
        self.assertTrue(res["P31_sliding_window_compaction"]["passed"])
        self.assertTrue(res["P32_tpm_backoff_survival"]["passed"])
        self.assertTrue(res["P33_sustainable_turn_horizon"]["passed"])

    def test_sliding_window_compaction_pins_task_md_and_compacts_old_large_reads(self) -> None:
        big_text = "X" * 5000
        msgs: list[dict[str, str]] = [
            {"role": "system", "content": "SYS"},
            {"role": "user", "content": "INIT"},
            {"role": "assistant", "content": "a0"},
            {"role": "user", "content": json.dumps({"observation": {"ok": True, "path": "/app/task.md", "content": big_text}})},
            {"role": "assistant", "content": "a1"},
            {"role": "user", "content": json.dumps({"observation": {"ok": True, "path": "/app/project/spec.pdf", "auto_extracted_from": "pdf", "content": big_text}})},
        ]
        # Add 10 newer observations so task.md and spec.pdf both fall outside keep_recent_obs=8
        for k in range(10):
            msgs.append({"role": "assistant", "content": f"act-{k}"})
            msgs.append({"role": "user", "content": json.dumps({"observation": {"ok": True, "path": f"/app/f{k}.txt", "content": "Y" * 1000}})})

        comp = _compact_messages_for_llm(msgs, keep_recent_obs=8, max_old_obs_chars=600)
        self.assertEqual(len(comp), len(msgs))
        # task.md (index 3) MUST stay verbatim!
        self.assertEqual(len(comp[3]["content"]), len(msgs[3]["content"]))
        # spec.pdf (index 5) MUST be compacted!
        self.assertLess(len(comp[5]["content"]), 800)
        parsed_spec = json.loads(comp[5]["content"])["observation"]
        self.assertTrue(parsed_spec["compacted"])
        self.assertEqual(parsed_spec["path"], "/app/project/spec.pdf")
        # Latest observation MUST stay verbatim!
        self.assertEqual(comp[-1]["content"], msgs[-1]["content"])

    def test_retry_delay_parser_handles_ms_and_seconds(self) -> None:
        self.assertAlmostEqual(_parse_retry_delay_sec("Please retry in 877.8ms.", 5.0), 2.3778, places=3)
        self.assertAlmostEqual(_parse_retry_delay_sec('{"retryDelay": "12.5s"}', 5.0), 14.0, places=3)
        self.assertAlmostEqual(_parse_retry_delay_sec("generic 503 error", 9.0), 9.0, places=3)

    def test_agent_emits_protocol_usage_callback(self) -> None:
        class _UsageMockLLM(LLMClient):
            model = "mock-gemini"

            async def next_action(self, messages):
                self.last_usage = {
                    "model": self.model,
                    "input_tokens": 1234,
                    "output_tokens": 56,
                    "cache_read_tokens": 100,
                }
                return AgentAction("finish", {"summary": "Done with usage."})

        reg = SkillTreeRegistry.from_file(TREE_PATH)
        seen_usage: list[dict] = []

        async def _capture(u: dict) -> None:
            seen_usage.append(u)

        with tempfile.TemporaryDirectory() as tmp:
            agent = PLECoderAgent(registry=reg, llm=_UsageMockLLM(), max_steps=5)
            res = asyncio.run(
                agent.solve(
                    TaskMessage(session="u-test", instruction="Compute beam.", workdir=tmp),
                    bridge=LocalWorkspaceBridge(tmp),
                    on_usage=_capture,
                )
            )
            self.assertEqual(res.status, "completed")
            self.assertEqual(len(seen_usage), 1)
            self.assertEqual(seen_usage[0]["input_tokens"], 1234)
            self.assertEqual(seen_usage[0]["output_tokens"], 56)


if __name__ == "__main__":
    unittest.main()
