"""Unit tests for Theorem 87 (BATS Budget Control) & Theorem 88 (2-Hop Provenance + Spec Clauses)."""

from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from ple_coder.harness.agent import _compute_budget_status
from ple_coder.harness.provenance_graph import (
    _compact_mcp_result_snippets,
    build_turn0_provenance_digest,
    run_two_hop_provenance_search,
)
from ple_coder.protocol import LocalWorkspaceBridge


class _FakeTwoHopMCPClient:
    """Mock MCP server with a list-only mail tool returning a long (>250 char) Hop-2 RFI condition."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        self.calls.append((tool_name, arguments))
        return {
            "content": [
                {
                    "text": json.dumps(
                        {
                            "messages": [
                                {
                                    "id": "msg-401",
                                    "subject": "RE: RFI 079 — Borrow Stockpile Block C Conditional Approval",
                                    "date": "2026-07-09",
                                    "from": "geor@firm.example",
                                    "body": (
                                        "Per RFI 079 and Specification Section 31 23 00 Article 3.4.B, Block C Stockpile "
                                        "is conditionally approved ONLY AFTER a passing ASTM D6913 gradation retest and "
                                        "verification of Proctor curve VMT-25-0918-P04 (MDD = 124.5 pcf, OMC = 11.2%). "
                                        "Without the signed gradation retest report, all lifts using Block C fill must be REJECTED."
                                    ),
                                },
                                {
                                    "id": "msg-402",
                                    "subject": "Weekly parking notice",
                                    "date": "2026-07-08",
                                    "body": "Please avoid lot B on Friday morning.",
                                },
                            ]
                        }
                    )
                }
            ]
        }


class TestBudgetControlAndTwoHopProvenance(unittest.TestCase):
    def test_theorem_87_budget_status_phases(self) -> None:
        # At B=60, reserve=13 -> t*=47
        early = _compute_budget_status(step_idx=10, max_steps=60)
        self.assertEqual(early["phase"], "explore")
        self.assertEqual(early["remaining"], 50)
        self.assertEqual(early["reserve_steps"], 13)
        self.assertNotIn("directive", early)

        reserve = _compute_budget_status(step_idx=47, max_steps=60)
        self.assertEqual(reserve["phase"], "SYNTHESIS_RESERVE")
        self.assertEqual(reserve["remaining"], 13)
        self.assertIn("RESERVE HORIZON", reserve["directive"])

        final = _compute_budget_status(step_idx=57, max_steps=60)
        self.assertEqual(final["phase"], "FINAL_EMIT")
        self.assertEqual(final["remaining"], 3)
        self.assertIn("FINAL 3 TURNS", final["directive"])

        # At B=160, reserve caps cleanly at 22 so normal runs are never rushed
        s160 = _compute_budget_status(step_idx=100, max_steps=160)
        self.assertEqual(s160["phase"], "explore")
        self.assertEqual(s160["reserve_steps"], 22)

    def test_theorem_88_expanded_mcp_snippets_preserve_full_condition(self) -> None:
        raw = {
            "messages": [
                {
                    "id": "m1",
                    "subject": "RFI 079 Condition",
                    "body": "A" * 80 + " CONDITIONAL_GRADATION_RETEST_REQUIRED_BEFORE_LIFT_APPROVAL " + "B" * 40,
                }
            ]
        }
        compact = _compact_mcp_result_snippets(raw, max_items=2, max_chars=140, expanded=False)
        expanded = _compact_mcp_result_snippets(raw, max_items=2, max_chars=520, expanded=True)
        self.assertEqual(len(compact), 1)
        self.assertEqual(len(expanded), 1)
        # Compact truncates body at 65 chars (losing the trailing condition)
        self.assertNotIn("CONDITIONAL_GRADATION_RETEST_REQUIRED_BEFORE_LIFT_APPROVAL", compact[0])
        # Expanded preserves the full controlling condition intact
        self.assertIn("CONDITIONAL_GRADATION_RETEST_REQUIRED_BEFORE_LIFT_APPROVAL", expanded[0])

    def test_theorem_88_two_hop_bfs_and_spec_clause_coindexing(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "proctor_log.md").write_text(
                "Lab report VMT-25-0918-P04 references RFI 079 for Block C borrow source. "
                "Governing earthwork specification: Section 31 23 00, Article 3.4.B, ASTM D1557.\n",
                encoding="utf-8",
            )
            (root / "rfi_079_notes.md").write_text(
                "RFI 079 formal directive: Contractor must submit passing ASTM D6913 gradation retest "
                "under Section 31 23 00 before placing Lift 6 fill from Block C Stockpile.\n",
                encoding="utf-8",
            )
            bridge = LocalWorkspaceBridge(workdir=root)
            fake_mcp = _FakeTwoHopMCPClient()
            mcp_clients = {"project_mail": fake_mcp}
            mcp_tool_cache = {
                "project_mail": [
                    {
                        "name": "list_inbox_messages",
                        "description": "List recent project emails",
                        "inputSchema": {"type": "object", "properties": {"limit": {"type": "integer"}}},
                    }
                ]
            }

            async def _run() -> tuple[dict[str, Any], int, dict[str, Any] | None]:
                res, hits = await run_two_hop_provenance_search(
                    bridge=bridge,
                    workdir=str(root),
                    query="VMT-25-0918-P04",
                    mcp_clients=mcp_clients,  # type: ignore[arg-type]
                    mcp_tool_cache=mcp_tool_cache,
                )
                digest = await build_turn0_provenance_digest(
                    bridge=bridge,
                    workdir=str(root),
                    instruction_and_task_md="Verify compaction using VMT-25-0918-P04.",
                    mcp_clients=mcp_clients,  # type: ignore[arg-type]
                    mcp_tool_cache=mcp_tool_cache,
                )
                return res, hits, digest

            res, hits, digest = asyncio.run(_run())
            self.assertTrue(res["ok"])
            self.assertGreaterEqual(hits, 1)
            # Governing CSI / ASTM spec clauses extracted cleanly
            clauses = [c["clause"] for c in res.get("governing_spec_clauses", [])]
            self.assertTrue(any("31 23 00" in c for c in clauses), f"Missing CSI clause in {clauses}")
            self.assertTrue(any("ASTM D1557" in c for c in clauses), f"Missing ASTM clause in {clauses}")
            # Hop-2 expansion automatically chased RFI 079 and preserved full condition text
            two_hop = res.get("two_hop_expansions", [])
            self.assertTrue(two_hop, f"Expected two_hop_expansions in {res}")
            blob = json.dumps(two_hop)
            self.assertIn("RFI 079", blob)
            self.assertIn("ASTM D6913 gradation retest", blob)
            # Turn-0 digest stays strictly bounded (Theorem 85 Part 3)
            self.assertIsNotNone(digest)
            self.assertLessEqual(len(json.dumps(digest)), 1100)

    def test_corollary_88b_local_window_blocks_cross_topic_graph_drift(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            # Simulate shared Progress Meeting Minutes with unrelated agenda item 900 chars away
            minutes = (
                "Agenda 4.1: Review Item 051 spread footing settlement with Round 15 monitoring and S-101 Rev.2.\n"
                + ("General project logistics discussion regarding site fencing and deliveries. " * 14)
                + "\nAgenda 4.9: Unrelated fill compaction report SF-26-0708 under Item 054 and RFI 079.\n"
            )
            (root / "Progress_Meeting_Minutes_026.md").write_text(minutes, encoding="utf-8")
            bridge = LocalWorkspaceBridge(workdir=root)
            res, _ = asyncio.run(
                run_two_hop_provenance_search(
                    bridge=bridge,
                    workdir=str(root),
                    query="Item 051",
                    mcp_clients={},
                    mcp_tool_cache={},
                )
            )
            neighbors = res.get("discovered_1hop_entities", [])
            self.assertTrue(any("Round 15" in n for n in neighbors), f"Expected local Round 15 in {neighbors}")
            self.assertFalse(any("SF-26-0708" in n for n in neighbors), f"Off-topic SF-26-0708 leaked into {neighbors}")
            self.assertFalse(any("RFI 079" in n for n in neighbors), f"Off-topic RFI 079 leaked into {neighbors}")


if __name__ == "__main__":
    unittest.main()
