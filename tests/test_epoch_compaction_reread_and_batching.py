"""Unit tests for Theorems 92-93 harness implementations: Block-Epoch Compaction, SHA-256 Read Dedup & Parallel Batching."""
from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from ple_coder.harness.agent import (
    PLECoderAgent,
    _compact_messages_for_llm,
    _compute_compaction_cutoff,
)
from ple_coder.harness.llm_client import (
    AgentAction,
    LLMClient,
    parse_openai_message_to_actions,
)
from ple_coder.protocol import LocalWorkspaceBridge, TaskMessage
from ple_coder.tree.registry import SkillTreeRegistry

TREE_PATH = Path(__file__).resolve().parents[1] / "ple_coder" / "leaves" / "tree.json"


class _BatchMockLLM(LLMClient):
    """Mock LLM emitting multi-tool action batches per turn and recording prompt snapshots."""

    model = "mock-batch-gemini"

    def __init__(self, turns: list[list[AgentAction]]) -> None:
        self._turns = turns
        self._idx = 0
        self.prompt_snapshots: list[list[dict[str, Any]]] = []

    async def next_action(self, messages: list[dict[str, Any]]) -> AgentAction:
        acts = await self.next_actions(messages, max_batch=1)
        return acts[0]

    async def next_actions(
        self,
        messages: list[dict[str, Any]],
        max_batch: int = 6,
    ) -> list[AgentAction]:
        self.prompt_snapshots.append([dict(m) for m in messages])
        if self._idx >= len(self._turns):
            return [AgentAction(action="finish", args={"summary": "Done."})]
        batch = self._turns[self._idx][:max_batch]
        self._idx += 1
        return batch


class TestEpochCompactionRereadAndBatching(unittest.TestCase):
    def test_block_epoch_compaction_preserves_bit_for_bit_prefix_invariance(self) -> None:
        # Simulate 35 turns with large observations; compare prefix mutation count for E=1 vs E=12!
        msgs: list[dict[str, Any]] = [
            {"role": "system", "content": "SYS"},
            {"role": "user", "content": "TURN0"},
        ]
        prev_slide: list[dict[str, Any]] | None = None
        prev_epoch: list[dict[str, Any]] | None = None
        slide_prefix_breaks = 0
        epoch_prefix_breaks = 0

        for t in range(1, 36):
            msgs.append({"role": "assistant", "content": f"act-{t}"})
            msgs.append(
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "observation": {
                                "ok": True,
                                "path": f"/app/doc_{t}.txt",
                                "content": f"Load = {10 + t}.5 psf per ASCE 7-22. " + ("X" * 1800),
                            }
                        }
                    ),
                }
            )
            cur_slide = _compact_messages_for_llm(msgs, keep_recent_obs=8, compaction_epoch=1)
            cur_epoch = _compact_messages_for_llm(msgs, keep_recent_obs=8, compaction_epoch=12)
            if prev_slide is not None:
                if cur_slide[: len(prev_slide)] != prev_slide:
                    slide_prefix_breaks += 1
            if prev_epoch is not None:
                if cur_epoch[: len(prev_epoch)] != prev_epoch:
                    epoch_prefix_breaks += 1
            prev_slide = cur_slide
            prev_epoch = cur_epoch

        # Sliding window mutates prefix on EVERY turn past T=8 -> 27 breaks!
        self.assertEqual(slide_prefix_breaks, 27)
        # Block-Aligned Epoch (E=12, W_min=8) mutates ONLY at T=20 and T=32 -> 2 breaks (>13x fewer!)
        self.assertEqual(epoch_prefix_breaks, 2)
        self.assertEqual(_compute_compaction_cutoff(20, keep_recent_obs=8, compaction_epoch=12), 12)
        self.assertEqual(_compute_compaction_cutoff(31, keep_recent_obs=8, compaction_epoch=12), 12)
        self.assertEqual(_compute_compaction_cutoff(32, keep_recent_obs=8, compaction_epoch=12), 24)

    def test_parse_openai_message_to_actions_keeps_parallel_tool_calls(self) -> None:
        msg = {
            "role": "assistant",
            "content": "Inspecting three source docs in parallel.",
            "tool_calls": [
                {"id": "c1", "type": "function", "function": {"name": "read_file", "arguments": '{"path": "a.txt"}'}},
                {"id": "c2", "type": "function", "function": {"name": "read_file", "arguments": '{"path": "b.txt"}'}},
                {"id": "c3", "type": "function", "function": {"name": "tree_inspect", "arguments": '{"node_id": "verify"}'}},
            ],
        }
        acts = parse_openai_message_to_actions(msg, max_batch=6)
        self.assertEqual(len(acts), 3)
        self.assertEqual([a.action for a in acts], ["read_file", "read_file", "tree_inspect"])
        self.assertEqual(acts[0].thought, "Inspecting three source docs in parallel.")
        self.assertEqual(acts[1].args["path"], "b.txt")
        # max_batch=1 preserves exact single-action behavior
        acts_one = parse_openai_message_to_actions(msg, max_batch=1)
        self.assertEqual(len(acts_one), 1)

    def test_sha256_read_dedup_suppresses_unchanged_and_allows_modified(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec = root / "spec.txt"
            big_v1 = "Allowable stress = 36.0 ksi per AISC 360.\n" + ("A" * 6000)
            spec.write_text(big_v1, encoding="utf-8")

            big_v2 = "Allowable stress = 50.0 ksi per AISC 360.\n" + ("B" * 6000)
            turns = [
                [AgentAction("read_file", {"path": str(spec)})],  # 1st read -> full content
                [AgentAction("read_file", {"path": str(spec)})],  # 2nd unmodified in same epoch -> deduplicated!
                [AgentAction("write_file", {"path": str(spec), "content": big_v2})],  # modify file on disk
                [AgentAction("read_file", {"path": str(spec)})],  # modified SHA-256 -> full fresh content!
                [AgentAction("finish", {"summary": "Verified spec."})],
            ]
            llm = _BatchMockLLM(turns)
            agent = PLECoderAgent(SkillTreeRegistry.from_file(TREE_PATH), llm=llm, max_steps=10, require_post_write_audit=False)
            bridge = LocalWorkspaceBridge(root)
            res = asyncio.run(agent.solve(TaskMessage(session="dedup-test", instruction="Inspect spec.", workdir=str(root)), bridge))
            self.assertEqual(res.status, "completed")

            # Snapshot before turn 3 has obs from turn 1 (full) and turn 2 (deduplicated pointer)
            final_msgs = llm.prompt_snapshots[-1]
            obs1 = json.loads(final_msgs[3]["content"])["observation"]
            obs2 = json.loads(final_msgs[5]["content"])["observation"]
            obs4 = json.loads(final_msgs[9]["content"])["observation"]
            self.assertIn("content", obs1)
            self.assertNotIn("deduplicated_unchanged_read", obs1)
            self.assertTrue(obs2.get("deduplicated_unchanged_read"))
            self.assertNotIn("content", obs2)
            self.assertEqual(obs2["already_read_at_step"], 1)
            self.assertTrue(any("36.0 ksi" in f for f in obs2.get("numeric_facts", [])))
            # After write_file changed SHA-256, obs4 MUST have full fresh content!
            self.assertIn("content", obs4)
            self.assertIn("50.0 ksi", obs4["content"])
            self.assertNotIn("deduplicated_unchanged_read", obs4)

    def test_parallel_read_batch_executes_in_single_llm_turn(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.txt").write_text("Alpha = 12.5 kips", encoding="utf-8")
            (root / "b.txt").write_text("Beta = 24.0 kips", encoding="utf-8")
            turns = [
                [
                    AgentAction("tree_inspect", {"node_id": "verify"}, thought="Gather docs + verify branch in 1 turn"),
                    AgentAction("read_file", {"path": str(root / "a.txt")}),
                    AgentAction("read_file", {"path": str(root / "b.txt")}),
                ],
                [
                    AgentAction("write_file", {"path": str(root / "out.txt"), "content": "total=36.5 kips"}),
                    AgentAction("finish", {"summary": "Computed total 36.5 kips."}),
                ],
            ]
            llm = _BatchMockLLM(turns)
            agent = PLECoderAgent(SkillTreeRegistry.from_file(TREE_PATH), llm=llm, max_steps=10, require_post_write_audit=False)
            bridge = LocalWorkspaceBridge(root)
            res = asyncio.run(agent.solve(TaskMessage(session="batch-test", instruction="Sum values.", workdir=str(root)), bridge))
            self.assertEqual(res.status, "completed")
            # Completed 5 tool operations in just 2 LLM round-trips (2.5x batching speedup)!
            self.assertEqual(len(llm.prompt_snapshots), 2)
            self.assertEqual(len(res.trace.steps), 5)
            batch_obs = json.loads(llm.prompt_snapshots[1][-1]["content"])
            self.assertEqual(batch_obs["batch_size"], 3)
            self.assertEqual(len(batch_obs["batch_observations"]), 3)
            self.assertTrue((root / "out.txt").exists())


if __name__ == "__main__":
    unittest.main()
