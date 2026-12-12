"""Unit tests for Theorem 85 and the General Cross-Channel Entity Provenance Graph."""

from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from ple_coder.harness.provenance_graph import (
    build_turn0_provenance_digest,
    extract_seed_entities,
    format_provenance_digest,
    probe_mcp_provenance_channels,
    scan_workspace_provenance_via_bridge,
    select_readonly_mcp_search_tools,
)
from ple_coder.protocol import LocalWorkspaceBridge
from ple_coder.sleep.theory_metrics import (
    harness_vs_scale_substitution_bound,
    two_hop_multichannel_closure_bound,
)


class _FakeMCPClient:
    def __init__(self, responses: dict[str, Any]) -> None:
        self.responses = responses
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        self.calls.append((name, dict(arguments)))
        return self.responses.get(name, [])


class TestProvenanceGraphAndTheorem85(unittest.TestCase):
    def test_theorem_85_harness_vs_scale_bound(self) -> None:
        fill = harness_vs_scale_substitution_bound(
            w_prov=67.0 / 108.0, rho_idx=0.60, p_reason=0.70, num_files=2400, turn_budget=160, l_prov_tokens=400
        )
        self.assertGreater(fill["expected_rubric_lift_lb"], 0.20)
        self.assertEqual(fill["anti_dilution_safe"], 1.0)
        self.assertLess(fill["dilution_ratio_vs_flat"], 0.12)

    def test_extract_seed_entities_generic(self) -> None:
        txt = (
            "Review submittal Item 054 referencing report VMT-25-0918-P04, field report SF-26-0708, "
            "drawing S-101, and CSI Specification Section 31 20 00. Ignore 2026-07-08."
        )
        seeds = extract_seed_entities(txt)
        self.assertIn("VMT-25-0918-P04", seeds)
        self.assertIn("SF-26-0708", seeds)
        self.assertIn("Item 054", seeds)
        self.assertIn("S-101", seeds)
        self.assertIn("31 20 00", seeds)
        self.assertNotIn("2026-07-08", seeds)

    def test_select_readonly_mcp_search_tools_blocks_mutations(self) -> None:
        tools = [
            {"name": "mail_send_message", "description": "Send an email", "inputSchema": {"properties": {"query": {"type": "string"}}}},
            {"name": "mail_search_threads", "description": "Search email threads", "inputSchema": {"properties": {"query": {"type": "string"}, "limit": {"type": "integer"}}}},
            {"name": "rfi_create_issue", "description": "Create RFI", "inputSchema": {"properties": {"title": {"type": "string"}}}},
            {"name": "rfi_search_records", "description": "Search RFIs", "inputSchema": {"properties": {"q": {"type": "string"}}}},
            {"name": "chat_get_message", "description": "Get by id", "inputSchema": {"properties": {"message_id": {"type": "string"}}, "required": ["message_id"]}},
        ]
        selected = select_readonly_mcp_search_tools(tools)
        names = [s["name"] for s in selected]
        self.assertIn("mail_search_threads", names)
        self.assertIn("rfi_search_records", names)
        self.assertNotIn("mail_send_message", names)
        self.assertNotIn("rfi_create_issue", names)
        self.assertNotIn("chat_get_message", names)

    def test_fastmcp_wrapped_request_and_noise_filtering(self) -> None:
        tools = [
            {
                "name": "freecad_mcp_get_spreadsheet_cells",
                "description": "Read FreeCAD spreadsheet cells",
                "inputSchema": {"properties": {"request": {"$ref": "#/$defs/Req"}}, "$defs": {"Req": {"properties": {"query": {"type": "string"}}}}},
            },
            {
                "name": "gmail_v2_search_messages",
                "description": "Search email messages",
                "inputSchema": {
                    "properties": {"request": {"$ref": "#/$defs/SearchReq"}},
                    "$defs": {"SearchReq": {"properties": {"query": {"type": "string"}, "max_results": {"type": "integer"}}}},
                },
            },
        ]
        selected = select_readonly_mcp_search_tools(tools)
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0]["name"], "gmail_v2_search_messages")
        self.assertTrue(selected[0]["wrapped_request"])
        # Error / empty MCP results must be completely stripped
        fake_err = _FakeMCPClient(
            {
                "gmail_v2_search_messages": {
                    "content": [{"type": "text", "text": "Internal error: 1 validation error"}],
                    "isError": True,
                }
            }
        )
        hits = asyncio.run(
            probe_mcp_provenance_channels(
                mcp_clients={"m": fake_err},  # type: ignore[dict-item]
                mcp_tool_cache={"m": tools},
                seeds=["SF-26-0708"],
            )
        )
        self.assertEqual(hits, [])
        # Verify wrapped payload shape {"request": {"query": ...}}
        self.assertTrue(fake_err.calls)
        self.assertIn("request", fake_err.calls[0][1])

    def test_workspace_2hop_and_date_conflict_plus_mcp_digest_bounded(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "RFI_Log.md").write_text(
                "Verification Item 054 references VMT-25-0918-P04; superseded by RFI 079 approving Block C Stockpile.\n"
                "Drawing S-101 dated 09/12/2025.\n",
                encoding="utf-8",
            )
            (root / "Drawing_Register.csv").write_text(
                "sheet,rev,date\nS-101,Rev.2,09/25/2025\n",
                encoding="utf-8",
            )
            bridge = LocalWorkspaceBridge(root)
            fake_mcp = _FakeMCPClient(
                {
                    "mail_search_threads": [
                        {"id": "m1", "subject": "RFI 079 Block C Stockpile Approval", "date": "2026-06-15", "from": "geor@firm.com"}
                    ]
                }
            )
            tool_cache = {
                "project_mcp": [
                    {
                        "name": "mail_search_threads",
                        "description": "Search project email threads",
                        "inputSchema": {"properties": {"query": {"type": "string"}, "limit": {"type": "integer"}}},
                    }
                ]
            }
            digest = asyncio.run(
                build_turn0_provenance_digest(
                    bridge=bridge,
                    workdir=str(root),
                    instruction_and_task_md="Review Item 054 and VMT-25-0918-P04 and S-101.",
                    mcp_clients={"project_mcp": fake_mcp},  # type: ignore[dict-item]
                    mcp_tool_cache=tool_cache,
                )
            )
            self.assertIsNotNone(digest)
            assert digest is not None
            # Must respect Theorem 85 Part 3 anti-dilution cap (<= 1,750 chars ~ 440 tokens)
            self.assertLessEqual(len(json.dumps(digest)), 1800)
            # Must detect 1-hop RFI 079 neighbor, S-101 date conflict, and MCP email hit!
            self.assertTrue(any("RFI 079" in nb for nb in digest.get("discovered_1hop_entities", [])))
            self.assertTrue(any(c["entity"] == "S-101" for c in digest.get("date_or_revision_conflicts", [])))
            self.assertTrue(digest.get("mcp_cross_channel_hits"))

    def test_theorem_86_list_client_filtering_and_hyphen_normalization(self) -> None:
        bound = two_hop_multichannel_closure_bound(
            rho_files=0.90, k_list=40, n_mcp_records=50, rho_match=0.95, pdf_pages_total=10, pdf_pages_old=2, pdf_pages_new=8
        )
        self.assertEqual(bound["rho_mcp_search_only_collapse"], 0.0)
        self.assertGreater(bound["joint_two_hop_recall"], 0.65)
        self.assertAlmostEqual(bound["pdf_recall_gain_ratio"], 4.0, places=6)

        # Zero-arg list_emails tool (no q_param) must be selected and filtered client-side matching RFI 079 <-> RFI-079!
        tools = [
            {
                "name": "mail_list_emails",
                "description": "List inbox email messages",
                "inputSchema": {"properties": {"limit": {"type": "integer"}}},
            }
        ]
        selected = select_readonly_mcp_search_tools(tools)
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0]["name"], "mail_list_emails")
        self.assertIsNone(selected[0]["q_param"])

        fake_list = _FakeMCPClient(
            {
                "mail_list_emails": {
                    "emails": [
                        {"id": "e1", "subject": "Weekly Coffee", "body": "Nothing relevant"},
                        {"id": "e2", "subject": "Re: RFI-079 Borrow Approval", "body": "Approved Block C stockpile subject to gradation retest"},
                        {"id": "e3", "subject": "Parking Notice", "body": "Lot B closed"},
                    ]
                }
            }
        )
        hits = asyncio.run(
            probe_mcp_provenance_channels(
                mcp_clients={"m": fake_list},  # type: ignore[dict-item]
                mcp_tool_cache={"m": tools},
                seeds=["RFI 079"],
            )
        )
        self.assertEqual(len(hits), 1)
        self.assertEqual(len(hits[0]["hits"]), 1)
        self.assertIn("RFI-079", hits[0]["hits"][0])


if __name__ == "__main__":
    unittest.main()
