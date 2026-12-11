"""Unit tests for Forensic Deep Optimizations (Theorems 71-73)."""

from __future__ import annotations

import asyncio
import tempfile
import unittest
import zipfile
from pathlib import Path

from ple_coder.harness.agent import PLECoderAgent, _audit_archive_and_templates_via_bridge
from ple_coder.harness.llm_client import AgentAction, ScriptedMockLLMClient
from ple_coder.protocol import LocalWorkspaceBridge, TaskMessage
from ple_coder.sleep.theory_metrics import (
    grounded_register_recall_bound,
    self_audit_feasibility_lift,
)
from ple_coder.tree.registry import SkillTreeRegistry

try:
    import openpyxl

    HAS_OPENPYXL = True
except Exception:
    HAS_OPENPYXL = False


class TestForensicOptimizations(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        tree_path = Path(__file__).resolve().parents[1] / "ple_coder" / "leaves" / "tree.json"
        cls.registry = SkillTreeRegistry.from_file(tree_path)

    def test_theorem_71_csv_stub_and_ungrounded_register_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project").mkdir()
            (root / "output").mkdir()
            (root / "project" / "23_25_16_flush_spec.pdf").write_bytes(b"%PDF-1.4\n" + b"x" * 300)
            (root / "project" / "structural_criteria_memo.pdf").write_bytes(b"%PDF-1.4\n" + b"x" * 300)

            zpath = root / "output" / "submission.zip"
            bridge = LocalWorkspaceBridge(root)

            # Case 1: 2-row CSV stub register (exact cooling-water-flush-plan failure)
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr(
                    "constraint_register.csv",
                    "id,document,clause,requirement,value\n"
                    "CR-01,23_25_16,3.2,Velocity,3.0 fps\n"
                    "CR-02,23_25_16,4.1,Turbidity,5 NTU\n",
                )
            issues_stub = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(zpath)],
                    output_dirs=[str(root / "output")],
                    inspected_refs=["23_25_16_flush_spec.pdf", "structural_criteria_memo.pdf"],
                )
            )
            self.assertTrue(any("stub CSV requirements/constraint register rejected" in i for i in issues_stub), issues_stub)

            # Case 2: 9 rows but ZERO project/ document grounding (exact roof-deck-design failure!)
            ungrounded_rows = ["document,clause,value,applies_to"] + [
                f"ASCE 7-22,Section {i},{10+i} psf,Roof" for i in range(1, 10)
            ]
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr("constraint_register.csv", "\n".join(ungrounded_rows) + "\n")
            issues_ungrounded = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(zpath)],
                    output_dirs=[str(root / "output")],
                    inspected_refs=["23_25_16_flush_spec.pdf", "structural_criteria_memo.pdf"],
                )
            )
            self.assertTrue(any("ungrounded CSV register" in i for i in issues_ungrounded), issues_ungrounded)

            # Case 3: 10 rows grounded in actual project/ documents -> 0 issues
            grounded_rows = ["document,clause,value,applies_to"] + [
                f"23_25_16_flush_spec.pdf,Clause 3.{i},{3.0 + 0.1*i} fps,Circuit {i}" for i in range(1, 11)
            ]
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr("constraint_register.csv", "\n".join(grounded_rows) + "\n")
            issues_clean = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(zpath)],
                    output_dirs=[str(root / "output")],
                    inspected_refs=["23_25_16_flush_spec.pdf", "structural_criteria_memo.pdf"],
                )
            )
            self.assertEqual(issues_clean, [])

    @unittest.skipUnless(HAS_OPENPYXL, "openpyxl required")
    def test_theorem_72_catches_append_below_blank_template_rows(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "templates").mkdir()
            (root / "output").mkdir()

            tpl_wb = openpyxl.Workbook()
            ws = tpl_wb.active
            ws.title = "Drifts"
            ws.append(["location", "face", "peak_surcharge_psf", "band_from_ft", "band_to_ft"])
            for loc, face in [("MEP-PH-1", "W"), ("SCR-N", "S"), ("PARAPET", "N"), ("RTU-1", "E")]:
                ws.append([loc, face, None, None, None])
            tpl_wb.save(root / "templates" / "deck_design_template.xlsx")

            # Exact roof-deck-design bug: original 4 rows left blank, populated duplicates appended below!
            bad_wb = openpyxl.Workbook()
            bws = bad_wb.active
            bws.title = "Drifts"
            bws.append(["location", "face", "peak_surcharge_psf", "band_from_ft", "band_to_ft"])
            for loc, face in [("MEP-PH-1", "W"), ("SCR-N", "S"), ("PARAPET", "N"), ("RTU-1", "E")]:
                bws.append([loc, face, None, None, None])
            for loc, face in [("MEP-PH-1", "W"), ("SCR-N", "S"), ("PARAPET", "N"), ("RTU-1", "E")]:
                bws.append([loc, face, 32.5, 0.0, 12.0])
            bad_path = root / "bad_deck.xlsx"
            bad_wb.save(bad_path)

            zpath = root / "output" / "submission.zip"
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.write(bad_path, arcname="deck_design.xlsx")

            bridge = LocalWorkspaceBridge(root)
            issues = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(zpath)],
                    output_dirs=[str(root / "output")],
                )
            )
            self.assertTrue(any("IN-PLACE" in i for i in issues), issues)

            # Properly filled in-place -> 0 issues
            good_wb = openpyxl.Workbook()
            gws = good_wb.active
            gws.title = "Drifts"
            gws.append(["location", "face", "peak_surcharge_psf", "band_from_ft", "band_to_ft"])
            for loc, face in [("MEP-PH-1", "W"), ("SCR-N", "S"), ("PARAPET", "N"), ("RTU-1", "E")]:
                gws.append([loc, face, 32.5, 0.0, 12.0])
            good_path = root / "good_deck.xlsx"
            good_wb.save(good_path)
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.write(good_path, arcname="deck_design.xlsx")

            clean = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(zpath)],
                    output_dirs=[str(root / "output")],
                )
            )
            self.assertEqual(clean, [])

    def test_theorem_73_post_write_self_audit_gate_enforces_verification(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "output").mkdir()
            llm = ScriptedMockLLMClient(
                [
                    AgentAction(
                        action="write_file",
                        args={"path": "output/report.txt", "content": "Engineering design results: DCR = 0.72 <= 1.0 across all load cases."},
                    ),
                    # Premature finish BEFORE post-write verification -> should be blocked once!
                    AgentAction(action="finish", args={"summary": "All design files generated."}),
                    # Now run verify.safety_gate_checker -> unlocks finish!
                    AgentAction(
                        action="leaf_run",
                        args={
                            "leaf_id": "verify.safety_gate_checker",
                            "leaf_args": {
                                "checks": [{"name": "bending_dcr", "actual": 0.72, "limit": 1.0, "operator": "<="}]
                            },
                        },
                    ),
                    AgentAction(action="finish", args={"summary": "Verified all hard constraints (DCR=0.72 <= 1.0)."}),
                ]
            )
            agent = PLECoderAgent(
                registry=self.registry,
                llm=llm,
                max_steps=10,
                require_post_write_audit=True,
            )
            task = TaskMessage(
                session="self-audit-test",
                instruction="Write output/report.txt with computed results.",
                workdir=str(root),
            )
            res = asyncio.run(agent.solve(task=task, bridge=LocalWorkspaceBridge(root)))
            self.assertEqual(res.status, "completed")
            finish_steps = [s for s in res.trace.steps if s.action == "finish"]
            self.assertEqual(len(finish_steps), 2)
            self.assertFalse(finish_steps[0].ok)
            self.assertTrue(finish_steps[1].ok)

    def test_empty_run_command_recovers_without_crashing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            llm = ScriptedMockLLMClient(
                [
                    AgentAction(action="run_command", args={"command": "   "}),
                    AgentAction(action="finish", args={"summary": "Recovered cleanly from empty command."}),
                ]
            )
            agent = PLECoderAgent(registry=self.registry, llm=llm, max_steps=5)
            task = TaskMessage(session="empty-cmd-test", instruction="Test empty command guard.", workdir=str(root))
            res = asyncio.run(agent.solve(task=task, bridge=LocalWorkspaceBridge(root)))
            self.assertEqual(res.status, "completed")
            self.assertFalse(res.trace.steps[0].ok)
            self.assertTrue(res.trace.steps[1].ok)

    def test_ifc_header_integrity_gate_catches_stub_and_accepts_valid_header(self) -> None:
        from ple_coder.harness.agent import _audit_ifc_deliverables_via_bridge

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bad_ifc = root / "bad.ifc"
            bad_ifc.write_text("not an ifc file", encoding="utf-8")
            bridge = LocalWorkspaceBridge(root)
            issues = asyncio.run(_audit_ifc_deliverables_via_bridge(bridge, [str(bad_ifc)]))
            self.assertTrue(any("ISO-10303-21" in i for i in issues), issues)

            good_ifc = root / "good.ifc"
            good_ifc.write_text(
                "ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('ViewDefinition'),'2;1');\nENDSEC;\nDATA;\nENDSEC;\nEND-ISO-10303-21;\n",
                encoding="utf-8",
            )
            clean = asyncio.run(_audit_ifc_deliverables_via_bridge(bridge, [str(good_ifc)]))
            self.assertEqual(clean, [])

    def test_theorems_71_73_theory_evaluators(self) -> None:
        self.assertEqual(grounded_register_recall_bound(rows_filed=8, grounding_ratio=0.0, required_rows=21), 0.0)
        self.assertGreater(grounded_register_recall_bound(rows_filed=21, grounding_ratio=0.85, required_rows=21), 0.80)
        lift = self_audit_feasibility_lift(k_hard=20, eps_raw=0.12, repair_efficacy_beta=0.80, econ_opt=0.80)
        self.assertGreater(lift["score_lift"], 0.25)

    def test_gemma_tpm_pacer_default_and_window(self) -> None:
        from ple_coder.harness.llm_client import OpenAICompatibleLLMClient

        gemma_client = OpenAICompatibleLLMClient(
            base_url="http://localhost:9999/v1",
            model="gemini/gemma-4-26b-a4b-it",
            api_key="test",
        )
        self.assertEqual(gemma_client.tpm_limit, 13_500)
        gemma_client._pace_for_tpm(4_000)
        gemma_client._pace_for_tpm(4_000)
        self.assertEqual(len(gemma_client._recent_token_events), 2)

        flash_client = OpenAICompatibleLLMClient(
            base_url="http://localhost:9999/v1",
            model="gemini/gemini-3.5-flash-lite",
            api_key="test",
        )
        self.assertEqual(flash_client.tpm_limit, 0)
        flash_client._pace_for_tpm(50_000)
        self.assertEqual(len(flash_client._recent_token_events), 0)


if __name__ == "__main__":
    unittest.main()
