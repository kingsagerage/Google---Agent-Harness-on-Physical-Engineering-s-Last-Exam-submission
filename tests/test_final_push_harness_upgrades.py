"""Unit tests for Final Push harness upgrades:
1. serve.py defaulting to Sleep-evolved tree_sleep_evolved.json
2. Theorem 91 Part 1: Row-aware .xlsx provenance indexing (preserving intra-row links)
3. Theorem 91 Part 2: Search-to-List MCP fallback when search_* returns zero hits
4. Theorem 90: Pre-Finish Executable Constraint-Assertion Audit (#DIV/0! & DCR > 1.0)
"""

from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from typing import Any

import openpyxl

import serve
from ple_coder.harness.agent import _audit_archive_and_templates_via_bridge
from ple_coder.harness.provenance_graph import (
    probe_mcp_provenance_channels,
    scan_workspace_provenance_via_bridge,
    select_readonly_mcp_search_tools,
)
from ple_coder.protocol import LocalWorkspaceBridge
from ple_coder.tree.registry import SkillTreeRegistry


class _EmptySearchWorkingListMCPClient:
    """Mock MCP where search_emails returns 'No emails found' but list_emails contains the target RFI."""

    def __init__(self) -> None:
        self.called_tools: list[str] = []

    async def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        self.called_tools.append(tool_name)
        if tool_name == "mail_search_emails":
            return {"content": [{"type": "text", "text": "No emails found"}], "isError": False}
        if tool_name == "mail_list_emails":
            return {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(
                            {
                                "messages": [
                                    {
                                        "id": "m-79",
                                        "subject": "RFI-079 Borrow Stockpile Block C",
                                        "body": "Conditional approval requires ASTM D6913 gradation retest.",
                                    },
                                    {
                                        "id": "m-80",
                                        "subject": "Cafeteria hours",
                                        "body": "Open 8am to 5pm.",
                                    },
                                ]
                            }
                        ),
                    }
                ],
                "isError": False,
            }
        return {"content": [{"type": "text", "text": "{}"}], "isError": False}


class TestFinalPushHarnessUpgrades(unittest.TestCase):
    def test_serve_defaults_to_sleep_evolved_skill_tree(self) -> None:
        self.assertEqual(serve.DEFAULT_TREE_PATH.name, "tree_sleep_evolved.json")
        self.assertTrue(serve.DEFAULT_TREE_PATH.is_file())
        reg = SkillTreeRegistry.from_file(serve.DEFAULT_TREE_PATH)
        self.assertGreaterEqual(len(reg.tree.leaves()), 33)
        self.assertGreater(reg.tree.get("domains").stats.visits, 0)

    def test_theorem_91_row_aware_xlsx_provenance_preserves_intrarow_neighbors(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "REGISTER"
            ws.append(["Item #", "Reference", "Linked RFI", "Status"])
            # Put 20 filler rows between Item 054 and unrelated Item 099
            ws.append(["Item 054", "SF-26-0708", "RFI 079 Block C Stockpile", "Open"])
            for i in range(1, 22):
                ws.append([f"Row {i}", f"DOC-2026-{100 + i}", "Routine submittal closed no action required", "Closed"])
            ws.append(["Item 099", "SF-26-9999", "RFI 999 Unrelated Roofing", "Closed"])
            wb.save(root / "Thelbridge_Verification_Register_PkgA.xlsx")

            bridge = LocalWorkspaceBridge(workdir=root)
            res = asyncio.run(
                scan_workspace_provenance_via_bridge(
                    bridge=bridge,
                    workdir=str(root),
                    seeds=["SF-26-0708"],
                    snippet_chars=360,
                )
            )
            hits = res.get("entity_hits", {}).get("SF-26-0708", [])
            self.assertTrue(hits, f"Expected SF-26-0708 hit in {res}")
            self.assertIn("RFI 079", hits[0]["snippet"])
            nbs = res.get("one_hop_neighbors", [])
            self.assertTrue(any("RFI 079" in nb for nb in nbs), f"Expected intra-row RFI 079 in {nbs}")
            self.assertFalse(any("RFI 999" in nb for nb in nbs), f"Unrelated row RFI 999 leaked into {nbs}")

    def test_theorem_91_search_to_list_mcp_fallback(self) -> None:
        tools = [
            {
                "name": "mail_search_emails",
                "description": "Search project emails by keyword",
                "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
            },
            {
                "name": "mail_list_emails",
                "description": "List recent project emails in inbox",
                "inputSchema": {"type": "object", "properties": {"limit": {"type": "integer"}}},
            },
        ]
        selected = select_readonly_mcp_search_tools(tools, max_per_channel=1)
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0]["name"], "mail_search_emails")
        self.assertIn("fallback_list_tool", selected[0])
        self.assertEqual(selected[0]["fallback_list_tool"]["name"], "mail_list_emails")

        fake_client = _EmptySearchWorkingListMCPClient()
        hits = asyncio.run(
            probe_mcp_provenance_channels(
                mcp_clients={"mail_srv": fake_client},  # type: ignore[dict-item]
                mcp_tool_cache={"mail_srv": tools},
                seeds=["RFI 079"],
                max_total_calls=6,
                expanded=True,
            )
        )
        self.assertIn("mail_search_emails", fake_client.called_tools)
        self.assertIn("mail_list_emails", fake_client.called_tools)
        self.assertTrue(hits, "Expected Search-to-List fallback to recover RFI 079 email")
        self.assertIn("ASTM D6913", json.dumps(hits))

    def test_theorem_90_prefinish_constraint_assertion_catches_dcr_and_excel_errors(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            out_dir = root / "output"
            out_dir.mkdir()
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Design"
            ws.append(["Member", "Demand_kips", "Capacity_kips", "Utilization", "Notes"])
            ws.append(["B-1", 120.0, 100.0, 1.20, "Overstressed beam"])
            ws.append(["B-2", 50.0, 100.0, "#DIV/0!", "Broken formula"])
            xlsx_path = out_dir / "design_schedule.xlsx"
            wb.save(xlsx_path)

            zip_path = out_dir / "submission.zip"
            with zipfile.ZipFile(zip_path, "w") as zf:
                zf.write(xlsx_path, arcname="design_schedule.xlsx")

            bridge = LocalWorkspaceBridge(workdir=root)
            issues = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(zip_path)],
                    output_dirs=[str(out_dir)],
                    inspected_refs=[],
                )
            )
            joined = "\n".join(issues)
            self.assertIn("#DIV/0!", joined)
            self.assertIn("constraint assertion warning:", joined)
            self.assertIn("utilization=1.200>1.0", joined.lower())


if __name__ == "__main__":
    unittest.main()
