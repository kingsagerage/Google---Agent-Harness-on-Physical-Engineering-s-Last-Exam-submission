"""Unit tests for PLE offline kit_check and Theorem 20 EscalatingDevSuiteRunner."""

from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
from pathlib import Path

from ple_coder.harness.llm_client import (
    AgentAction,
    FallbackLLMClient,
    LLMClient,
    QuotaExhaustedError,
    ScriptedMockLLMClient,
    _is_daily_quota_error,
)
from ple_coder.harness.runner import EngineeringTaskSpec, EscalatingDevSuiteRunner
from ple_coder.kit_check import check_submission
from ple_coder.tree.registry import SkillTreeRegistry

TREE_PATH = Path(__file__).resolve().parent.parent / "ple_coder" / "leaves" / "tree.json"


class TestKitCheckAndEscalationRunner(unittest.TestCase):
    def test_offline_kit_check_passes(self) -> None:
        ok, errors = check_submission()
        self.assertTrue(ok, f"kit_check failed with errors: {errors}")

    def test_escalating_runner_escalates_only_tier1_failures(self) -> None:
        reg = SkillTreeRegistry.from_file(TREE_PATH)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tasks = []
            for idx in range(4):
                w = root / f"t_{idx}"
                w.mkdir()

                def _make_v():
                    def _v(wd: Path) -> tuple[bool, float]:
                        fp = wd / "deliverable.json"
                        if not fp.exists():
                            return False, 0.0
                        d = json.loads(fp.read_text(encoding="utf-8"))
                        ok = bool(d.get("safe", False))
                        return ok, 0.95 if ok else 0.0
                    return _v

                tasks.append(
                    EngineeringTaskSpec(f"t_{idx}", "electrical", "Check feeder.", w, _make_v())
                )

            # Tier 1 passes tasks 0, 1, 2 (75%) and fails task 3; Tier 2 rescues task 3!
            def t1_factory(spec: EngineeringTaskSpec) -> ScriptedMockLLMClient:
                if spec.task_id == "t_3":
                    return ScriptedMockLLMClient([AgentAction("finish", {"summary": "Oops forgot deliverable."})])
                return ScriptedMockLLMClient(
                    [
                        AgentAction("write_file", {"path": "deliverable.json", "content": json.dumps({"safe": True})}),
                        AgentAction("finish", {"summary": "Passed."}),
                    ]
                )

            def t2_factory(_spec: EngineeringTaskSpec) -> ScriptedMockLLMClient:
                return ScriptedMockLLMClient(
                    [
                        AgentAction("write_file", {"path": "deliverable.json", "content": json.dumps({"safe": True})}),
                        AgentAction("finish", {"summary": "Rescued by Tier 2."}),
                    ]
                )

            runner = EscalatingDevSuiteRunner(
                registry=reg,
                tier1_llm_factory=t1_factory,
                tier2_llm_factory=t2_factory,
                tier1_relative_cost=1.0,
                tier2_relative_cost=10.0,
            )
            rep = runner.run(tasks)
            self.assertEqual(rep.tier1_safety_pass_rate, 0.75)
            self.assertEqual(rep.escalated_task_ids, ["t_3"])
            self.assertEqual(rep.final_safety_pass_rate, 1.0)
            self.assertGreater(rep.final_mean_reward, rep.tier1_mean_reward)
            # Cost: 4*1 + 1*10 = 14 vs Tier-2-only 4*10 = 40 -> 65% savings
            self.assertAlmostEqual(rep.estimated_cost_savings_vs_tier2_pct, 65.0, places=5)

    def test_quota_detection_and_fallback_client(self) -> None:
        self.assertTrue(
            _is_daily_quota_error(
                '{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier", "limit": 20}'
            )
        )
        self.assertFalse(
            _is_daily_quota_error(
                'Quota exceeded for metric: generativelanguage.googleapis.com/generate_content_free_tier_requests, '
                'limit: 15, quotaId: GenerateRequestsPerMinutePerProjectPerModel-FreeTier'
            )
        )

        class _QuotaFailClient(LLMClient):
            model = "tier2-primary"

            async def next_action(self, messages):
                raise QuotaExhaustedError("Daily cap hit")

        backup = ScriptedMockLLMClient([AgentAction("finish", {"summary": "Fallback succeeded."})])
        backup.model = "tier2-backup"
        fb = FallbackLLMClient([_QuotaFailClient(), backup], verbose=False)
        act = asyncio.run(fb.next_action([{"role": "user", "content": "hi"}]))
        self.assertEqual(act.action, "finish")
        self.assertEqual(fb.model, "tier2-backup")
        self.assertEqual(fb.models_used, ["tier2-backup"])

    def test_pre_finish_deliverable_gate_blocks_premature_finish(self) -> None:
        from ple_coder.harness.agent import PLECoderAgent
        from ple_coder.protocol import LocalWorkspaceBridge, TaskMessage

        reg = SkillTreeRegistry.from_file(TREE_PATH)
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp)
            # Model tries to finish first without writing deliverable.json, then writes it, then finishes.
            llm = ScriptedMockLLMClient(
                [
                    AgentAction("finish", {"summary": "Premature finish."}),
                    AgentAction("write_file", {"path": "deliverable.json", "content": '{"ok": true}'}),
                    AgentAction("finish", {"summary": "Now finished with deliverable."}),
                ]
            )
            agent = PLECoderAgent(registry=reg, llm=llm, max_steps=10)
            res = asyncio.run(
                agent.solve(
                    TaskMessage(
                        session="gate-test",
                        instruction="Size the duct and write deliverable.json with results.",
                        workdir=str(w),
                    ),
                    LocalWorkspaceBridge(w),
                )
            )
            self.assertEqual(res.status, "completed")
            self.assertTrue((w / "deliverable.json").exists())
            self.assertEqual(len(res.trace.steps), 3)
            self.assertFalse(res.trace.steps[0].ok)
            self.assertTrue(res.trace.steps[2].ok)

    def test_mcp_client_streamable_http_and_sse_parsing(self) -> None:
        from ple_coder.protocol import ExecResult, MCPClient, TaskBridge

        class _FakeMCPBridge(TaskBridge):
            def __init__(self) -> None:
                self.seen_headers: list[dict[str, str]] = []

            async def run_command(self, command: str) -> ExecResult:
                return ExecResult(0, "")

            async def read_file(self, path: str) -> bytes:
                return b""

            async def write_file(self, path: str, content: bytes) -> None:
                return None

            async def http_request(self, url, method="POST", headers=None, body=None, timeout_sec=120):
                self.seen_headers.append(dict(headers or {}))
                req = json.loads((body or b"{}").decode("utf-8"))
                m = req.get("method")
                rid = req.get("id")
                if m == "initialize":
                    resp = {"jsonrpc": "2.0", "id": rid, "result": {"protocolVersion": "2025-03-26"}}
                    return {"status": 200, "headers": {"Mcp-Session-Id": "sess-42"}, "body": json.dumps(resp).encode(), "truncated": False}
                if m == "notifications/initialized":
                    return {"status": 202, "headers": {}, "body": b"", "truncated": False}
                if m == "tools/list":
                    sse = 'event: message\ndata: ' + json.dumps({"jsonrpc": "2.0", "id": rid, "result": {"tools": [{"name": "ping", "description": "Ping server", "inputSchema": {}}]}}) + "\n\n"
                    return {"status": 200, "headers": {}, "body": sse.encode(), "truncated": False}
                if m == "tools/call":
                    resp = {"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": "pong"}]}}
                    return {"status": 200, "headers": {}, "body": json.dumps(resp).encode(), "truncated": False}
                return {"status": 404, "headers": {}, "body": b"not found", "truncated": False}

        bridge = _FakeMCPBridge()
        client = MCPClient(bridge=bridge, url="http://127.0.0.1:8000/mcp/")
        tools = asyncio.run(client.list_tools())
        self.assertEqual(len(tools), 1)
        self.assertEqual(tools[0]["name"], "ping")
        out = asyncio.run(client.call_tool("ping", {}))
        self.assertEqual(out["content"][0]["text"], "pong")
        # Verify Mcp-Session-Id and MCP-Protocol-Version were propagated after initialize
        self.assertEqual(bridge.seen_headers[-1].get("Mcp-Session-Id"), "sess-42")
        self.assertEqual(bridge.seen_headers[-1].get("MCP-Protocol-Version"), "2025-03-26")


if __name__ == "__main__":
    unittest.main()
