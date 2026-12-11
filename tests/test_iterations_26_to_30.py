"""Unit tests for Iterations 26-30 (Theorems 53-60)."""

from __future__ import annotations

import asyncio
import tempfile
import unittest
import zipfile
from pathlib import Path

from ple_coder.harness.agent import (
    _audit_archive_and_templates_via_bridge,
    _bootstrap_workspace_dossier,
)
from ple_coder.protocol import LocalWorkspaceBridge
from ple_coder.sleep.theory_metrics import (
    ple_official_score,
    register_forfeit_survival_prob,
    unevaluated_formula_score_ceiling,
)
from ple_coder.tree.registry import SkillTreeRegistry

try:
    import openpyxl

    HAS_OPENPYXL = True
except Exception:
    HAS_OPENPYXL = False


class TestIterations26To30(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        tree_path = Path(__file__).resolve().parents[1] / "ple_coder" / "leaves" / "tree.json"
        cls.registry = SkillTreeRegistry.from_file(tree_path)
        cls.tree = cls.registry.tree

    def test_tree_25_leaves_and_branching_cap(self) -> None:
        leaves = [n for n in self.tree.nodes.values() if n.kind == "leaf"]
        self.assertGreaterEqual(len(leaves), 25)
        for node in self.tree.nodes.values():
            if node.kind == "branch":
                self.assertLessEqual(len(node.children), 5, f"Branch {node.node_id} exceeds b_max=5")

    @unittest.skipUnless(HAS_OPENPYXL, "openpyxl required")
    def test_theorem_53_54_55_register_completeness_formula_audit_and_dossier(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "templates").mkdir()
            (root / "output").mkdir()
            (root / "task.md").write_text("Save final package to `output/submission.zip`.\n", encoding="utf-8")

            # Template with 5 pre-seeded register rows R01..R05 having blank Value & Status columns
            tpl_wb = openpyxl.Workbook()
            ws = tpl_wb.active
            ws.title = "Register"
            ws.append(["Req_ID", "Requirement", "Computed_Value", "Status"])
            for i in range(1, 6):
                ws.append([f"R0{i}", f"Check {i}", None, None])
            tpl_wb.save(root / "templates" / "flush_register_template.xlsx")

            bridge = LocalWorkspaceBridge(root)

            # Theorem 55: Turn-0 dossier exposes template_row_keys
            dossier = asyncio.run(_bootstrap_workspace_dossier(bridge, str(root), "Solve task"))
            self.assertIsNotNone(dossier)
            assert dossier is not None
            rk = dossier["template_row_keys"]["flush_register_template.xlsx"]["Register"]
            self.assertEqual(rk["data_rows"], 5)
            self.assertEqual(rk["keys_preview"], ["R01", "R02", "R03", "R04", "R05"])

            # Bad output #1: leaves 3/5 register rows unpopulated AND writes an unevaluated Excel formula
            bad_xlsx = root / "bad.xlsx"
            bad_wb = openpyxl.Workbook()
            bws = bad_wb.active
            bws.title = "Register"
            bws.append(["Req_ID", "Requirement", "Computed_Value", "Status"])
            bws.append(["R01", "Check 1", "=SUM(1,2)", "PASS"])
            bws.append(["R02", "Check 2", 2.1, "PASS"])
            for i in range(3, 6):
                bws.append([f"R0{i}", f"Check {i}", None, None])
            bad_wb.save(bad_xlsx)

            zip_path = root / "output" / "submission.zip"
            with zipfile.ZipFile(zip_path, "w") as zf:
                zf.write(bad_xlsx, arcname="flush_register.xlsx")

            issues = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(zip_path)],
                    output_dirs=[str(root / "output")],
                )
            )
            joined = " ; ".join(issues)
            self.assertIn("unevaluated Excel formulas detected", joined)
            self.assertIn("template register rows unpopulated", joined)

            # Good output: all 5 rows populated with evaluated numeric values
            good_xlsx = root / "good.xlsx"
            good_wb = openpyxl.Workbook()
            gws = good_wb.active
            gws.title = "Register"
            gws.append(["Req_ID", "Requirement", "Computed_Value", "Status"])
            for i in range(1, 6):
                gws.append([f"R0{i}", f"Check {i}", 1.5 + 0.1 * i, "PASS"])
            good_wb.save(good_xlsx)
            with zipfile.ZipFile(zip_path, "w") as zf:
                zf.write(good_xlsx, arcname="flush_register.xlsx")

            clean_issues = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(zip_path)],
                    output_dirs=[str(root / "output")],
                )
            )
            self.assertEqual(clean_issues, [])

    def test_theorem_56_theory_evaluators(self) -> None:
        p_surv = register_forfeit_survival_prob(n_rows=32, blank_fraction=0.45, row_forfeit_hazard=0.25)
        self.assertLess(p_surv, 0.02)
        self.assertAlmostEqual(unevaluated_formula_score_ceiling(0.80, 0.75), 0.20, places=6)
        self.assertAlmostEqual(ple_official_score(0.5, False, 1.0), 0.20, places=6)
        self.assertAlmostEqual(ple_official_score(1.0, True, 0.8), 0.88, places=6)

    def test_theorem_57_seismic_base_shear(self) -> None:
        res = self.registry.run_leaf(
            "domains.structural.seismic_base_shear",
            {
                "sds": 0.90,
                "sd1": 0.45,
                "r_factor": 6.0,
                "period_t_sec": 0.45,
                "story_weights_kips": [1200.0, 1000.0],
                "story_heights_ft": [15.0, 30.0],
                "importance_ie": 1.0,
            },
        )
        self.assertTrue(res.ok, res.error)
        self.assertAlmostEqual(res.output["cs"], 0.15, places=5)
        self.assertAlmostEqual(res.output["base_shear_kips"], 330.0, places=4)
        self.assertLess(res.output["equilibrium_error_kips"], 1e-6)
        self.assertEqual(len(res.output["diaphragm_forces_kips"]), 2)

    def test_theorem_58_concrete_beam_flexure(self) -> None:
        res = self.registry.run_leaf(
            "domains.structural.concrete_beam_flexure",
            {
                "width_in": 14.0,
                "eff_depth_in": 24.0,
                "fc_psi": 4000.0,
                "fy_psi": 60000.0,
                "steel_area_in2": 3.16,
                "mu_kip_ft": 280.0,
                "vu_kips": 25.0,
            },
        )
        self.assertTrue(res.ok, res.error)
        self.assertTrue(res.output["tension_controlled"])
        self.assertAlmostEqual(res.output["phi_flexure"], 0.90, places=4)
        self.assertTrue(res.output["all_checks_passed"])

    def test_theorem_59_cooling_tower_heat_rejection(self) -> None:
        res = self.registry.run_leaf(
            "domains.mechanical.cooling_tower_heat_rejection",
            {
                "flow_gpm": 1500.0,
                "entering_water_f": 95.0,
                "leaving_water_f": 85.0,
                "ambient_wet_bulb_f": 78.0,
                "cycles_of_concentration": 4.0,
            },
        )
        self.assertTrue(res.ok, res.error)
        self.assertAlmostEqual(res.output["heat_rejection_tons"], 625.0, places=4)
        self.assertAlmostEqual(res.output["approach_f"], 7.0, places=4)
        self.assertLess(res.output["mass_balance_residual_gpm"], 1e-9)
        self.assertTrue(res.output["all_checks_passed"])

    def test_theorem_60_short_circuit_fault_current(self) -> None:
        res = self.registry.run_leaf(
            "domains.electrical.short_circuit_fault_current",
            {
                "secondary_voltage_v": 480.0,
                "transformer_kva": 1500.0,
                "transformer_pct_z": 5.75,
                "breaker_aic_ka": 42.0,
                "utility_sc_mva": 500.0,
            },
        )
        self.assertTrue(res.ok, res.error)
        self.assertGreater(res.output["bolted_fault_current_ka"], 25.0)
        self.assertLess(res.output["bolted_fault_current_ka"], 35.0)
        self.assertTrue(res.output["all_checks_passed"])


if __name__ == "__main__":
    unittest.main()
