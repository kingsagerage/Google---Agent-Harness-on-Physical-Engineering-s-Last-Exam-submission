"""Unit tests for Iterations 36-50 (Theorems 61-70, 30-leaf v0.5.0 Skill Tree)."""

from __future__ import annotations

import asyncio
import importlib
import tempfile
import unittest
import zipfile
from pathlib import Path

from ple_coder.harness.agent import _audit_archive_and_templates_via_bridge
from ple_coder.protocol import LocalWorkspaceBridge
from ple_coder.sleep.theory_metrics import (
    blank_register_credited_fraction,
    register_cardinality_gate_lift,
    subbranch_refactor_savings,
)
from ple_coder.tree.registry import SkillTreeRegistry

try:
    import openpyxl

    HAS_OPENPYXL = True
except Exception:
    HAS_OPENPYXL = False


class TestIterations36To50(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        tree_path = Path(__file__).resolve().parents[1] / "ple_coder" / "leaves" / "tree.json"
        cls.registry = SkillTreeRegistry.from_file(tree_path)
        cls.tree = cls.registry.tree

    def test_tree_30_leaves_refactor_and_zero_broken_entrypoints(self) -> None:
        leaves = [n for n in self.tree.nodes.values() if n.kind == "leaf"]
        self.assertGreaterEqual(len(leaves), 30)
        self.assertLessEqual(self.tree.max_branching_factor(), 5)
        self.assertEqual(len(self.tree.nodes["shared"].children), 5)
        self.assertEqual(len(self.tree.nodes["verify"].children), 5)
        self.assertEqual(len(self.tree.nodes["domains.structural"].children), 5)
        self.assertEqual(len(self.tree.nodes["domains.mechanical"].children), 5)
        self.assertEqual(len(self.tree.nodes["domains.electrical"].children), 5)
        self.assertEqual(len(self.tree.nodes["domains.civil"].children), 5)
        # Verify every single leaf entrypoint imports cleanly
        for leaf in leaves:
            mod_name, fn_name = leaf.callable_path.split(":", 1)
            mod = importlib.import_module(mod_name)
            self.assertTrue(callable(getattr(mod, fn_name)), f"Unresolvable leaf {leaf.node_id}")

    @unittest.skipUnless(HAS_OPENPYXL, "openpyxl required")
    def test_theorem_61_blank_template_stub_register_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "templates").mkdir()
            (root / "output").mkdir()

            # Blank-template requirements register (header row only, 0 pre-seeded rows)
            tpl_wb = openpyxl.Workbook()
            ws = tpl_wb.active
            ws.title = "Requirements_Register"
            ws.append(["Req_ID", "Requirement", "Source_Citation", "Limit", "Computed_Value", "Status"])
            tpl_wb.save(root / "templates" / "design_register_template.xlsx")

            # Bad output: 1-row stub register (reproducing roof-deck-design's register_filed=1 failure!)
            stub_xlsx = root / "stub.xlsx"
            swb = openpyxl.Workbook()
            sws = swb.active
            sws.title = "Requirements_Register"
            sws.append(["Req_ID", "Requirement", "Source_Citation", "Limit", "Computed_Value", "Status"])
            sws.append(["R01", "Gravity bending DCR <= 1.0", "spec.pdf p.4", 1.0, 0.72, "PASS"])
            swb.save(stub_xlsx)

            zpath = root / "output" / "submission.zip"
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.write(stub_xlsx, arcname="design_register.xlsx")

            bridge = LocalWorkspaceBridge(root)
            issues = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(zpath)],
                    output_dirs=[str(root / "output")],
                )
            )
            self.assertTrue(any("stub requirements/compliance register rejected" in i for i in issues), issues)

            # Good output: 10 real populated requirement rows
            good_xlsx = root / "good.xlsx"
            gwb = openpyxl.Workbook()
            gws = gwb.active
            gws.title = "Requirements_Register"
            gws.append(["Req_ID", "Requirement", "Source_Citation", "Limit", "Computed_Value", "Status"])
            for i in range(1, 11):
                gws.append([f"R{i:02d}", f"Engineering requirement {i}", f"spec.pdf p.{i}", 1.0, 0.65 + 0.02 * i, "PASS"])
            gwb.save(good_xlsx)
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.write(good_xlsx, arcname="design_register.xlsx")

            clean = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(zpath)],
                    output_dirs=[str(root / "output")],
                )
            )
            self.assertEqual(clean, [])

    def test_theorem_65_project_requirements_miner(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pdir = Path(tmp) / "project"
            pdir.mkdir()
            (pdir / "structural_spec.md").write_text(
                "Overview narrative with no requirement.\n"
                "Roof deck shall resist minimum gravity live load of 20 psf per ASCE 7-22.\n"
                "Diaphragm drift shall not exceed 1.5 in under factored wind load.\n"
                "Fastener uplift capacity must be >= 65 psf in corner zones.\n",
                encoding="utf-8",
            )
            res = self.registry.run_leaf("shared.project_requirements_miner", {"root_dir": str(pdir)})
            self.assertTrue(res.ok, res.error)
            self.assertGreaterEqual(res.output["requirement_count"], 3)
            self.assertIn("structural_spec.md", res.output["files_scanned"])

    def test_theorem_66_register_completeness_checker(self) -> None:
        bad = self.registry.run_leaf(
            "verify.register_completeness_checker",
            {"entries": [{"req_id": "R01", "source": "spec.pdf", "value": 0.8, "status": "PASS"}]},
        )
        self.assertTrue(bad.ok)
        self.assertFalse(bad.output["register_passed"])

        good_entries = [
            {"req_id": f"R{i:02d}", "source": f"spec.pdf p.{i}", "limit": 1.0, "actual_value": 0.7, "status": "PASS"}
            for i in range(1, 11)
        ]
        good = self.registry.run_leaf("verify.register_completeness_checker", {"entries": good_entries})
        self.assertTrue(good.ok)
        self.assertTrue(good.output["register_passed"])

    def test_theorem_67_psychrometric_cooling_coil(self) -> None:
        res = self.registry.run_leaf(
            "domains.mechanical.psychrometric_cooling_coil",
            {
                "airflow_cfm": 10_000.0,
                "entering_db_f": 80.0,
                "entering_rh_pct": 50.0,
                "leaving_db_f": 55.0,
                "leaving_rh_pct": 90.0,
            },
        )
        self.assertTrue(res.ok, res.error)
        self.assertGreater(res.output["total_cooling_tons"], 25.0)
        self.assertGreater(res.output["sensible_heat_ratio"], 0.60)
        self.assertGreater(res.output["condensate_gpm"], 0.1)

    def test_theorem_68_retaining_wall_stability(self) -> None:
        res = self.registry.run_leaf(
            "domains.civil.retaining_wall_stability",
            {
                "wall_height_ft": 12.0,
                "base_width_ft": 8.0,
                "backfill_unit_weight_pcf": 120.0,
                "friction_angle_deg": 32.0,
                "total_vertical_weight_plf": 12_000.0,
                "resisting_moment_ft_lb_per_ft": 55_000.0,
                "allowable_bearing_psf": 3000.0,
                "base_friction_coeff": 0.45,
            },
        )
        self.assertTrue(res.ok, res.error)
        self.assertGreaterEqual(res.output["fs_sliding"], 1.5)
        self.assertGreaterEqual(res.output["fs_overturning"], 2.0)
        self.assertTrue(res.output["middle_third_ok"])
        self.assertTrue(res.output["all_checks_passed"])

    def test_theorem_69_transformer_sizing_and_losses(self) -> None:
        res = self.registry.run_leaf(
            "domains.electrical.transformer_sizing_and_losses",
            {
                "load_kva": 1100.0,
                "rated_kva": 1500.0,
                "no_load_loss_kw": 2.4,
                "full_load_copper_loss_kw": 14.5,
                "power_factor": 0.90,
                "pct_r": 0.97,
                "pct_x": 5.67,
            },
        )
        self.assertTrue(res.ok, res.error)
        self.assertGreater(res.output["efficiency_pct"], 98.5)
        self.assertTrue(res.output["all_checks_passed"])

    def test_theorems_61_64_theory_metrics(self) -> None:
        self.assertAlmostEqual(blank_register_credited_fraction(1, 21), 1.0 / 21.0, places=6)
        lift = register_cardinality_gate_lift(p_phys=0.50, rows_stub=1, rows_full=21, required_rows=21)
        self.assertGreater(lift, 0.15)
        ref = subbranch_refactor_savings(old_branch_size=6, subbranch_sizes=[3, 3])
        self.assertAlmostEqual(ref["fractional_reduction"], 1.0 / 6.0, places=6)


if __name__ == "__main__":
    unittest.main()
