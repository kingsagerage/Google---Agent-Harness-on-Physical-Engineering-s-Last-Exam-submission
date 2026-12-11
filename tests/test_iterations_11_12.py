"""Unit tests for Iterations 11-12 (Theorems 33-38, format-magic audit, and 5 new PLE skill leaves)."""

from __future__ import annotations

import asyncio
import math
import tempfile
import unittest
import zipfile
from pathlib import Path

from ple_coder.harness.agent import _audit_archive_and_templates_via_bridge
from ple_coder.protocol import LocalWorkspaceBridge
from ple_coder.sleep.theory_metrics import format_magic_gate_lift, header_corruption_score_ceiling
from ple_coder.tree.registry import SkillTreeRegistry

TREE_PATH = Path(__file__).resolve().parent.parent / "ple_coder" / "leaves" / "tree.json"


class TestIterations11And12FormatMagicAndCrossDisciplineLeaves(unittest.TestCase):
    def test_tree_integrity_and_theorem1_branching_after_expansion(self) -> None:
        reg = SkillTreeRegistry.from_file(TREE_PATH)
        self.assertLessEqual(reg.tree.max_branching_factor(), 5)
        self.assertGreaterEqual(len(reg.tree.nodes["domains.structural"].children), 3)
        self.assertGreaterEqual(len(reg.tree.nodes["domains.electrical"].children), 2)
        self.assertGreaterEqual(len(reg.tree.nodes["domains.mechanical"].children), 2)
        self.assertGreaterEqual(len(reg.tree.nodes["domains.civil"].children), 2)

    def test_theorem33_format_magic_rejects_placeholder_xlsx_and_dxf(self) -> None:
        self.assertAlmostEqual(format_magic_gate_lift(0.4, 0.9, 0.75), 0.27, places=6)
        self.assertAlmostEqual(header_corruption_score_ceiling(10, 3), 0.7, places=6)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "output").mkdir()
            zp = root / "output" / "submission.zip"
            with zipfile.ZipFile(zp, "w") as zf:
                # Reproduces exact Iteration 10 wind-diaphragm-shear Goodhart shortcut!
                zf.writestr("lateral_schedule.xlsx", b"placeholder")
                zf.writestr("diaphragm_plan.dxf", b"placeholder")
                zf.writestr("bad.json", b"{not valid json")
            issues = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=LocalWorkspaceBridge(root),
                    zip_paths=[str(zp)],
                    output_dirs=[str(root / "output")],
                )
            )
            joined = "\n".join(issues)
            self.assertIn("corrupt/fake Office file rejected", joined)
            self.assertIn("corrupt/stub DXF rejected", joined)
            self.assertIn("invalid JSON deliverable rejected", joined)

    def test_structural_diaphragm_and_steel_deck_leaves(self) -> None:
        reg = SkillTreeRegistry.from_file(TREE_PATH)
        r_diaph = reg.run_leaf(
            "domains.structural.diaphragm_shear",
            {
                "span_ft": 100.0,
                "depth_ft": 60.0,
                "uniform_load_plf": 480.0,
                "nominal_shear_plf": 1240.0,
                "phi_shear": 0.70,
                "chord_area_in2": 4.0,
                "chord_allowable_kips": 120.0,
                "g_prime_kip_per_in": 22.9,
                "allowable_drift_in": 1.5,
            },
        )
        self.assertTrue(r_diaph.ok)
        self.assertAlmostEqual(r_diaph.output["max_unit_shear_plf"], 400.0, places=4)
        self.assertAlmostEqual(r_diaph.output["chord_force_kips"], 10.0, places=4)
        self.assertTrue(r_diaph.output["all_checks_passed"])

        r_deck = reg.run_leaf(
            "domains.structural.steel_deck_design",
            {
                "joist_spacing_ft": 5.0,
                "gravity_load_psf": 45.0,
                "live_load_psf": 20.0,
                "uplift_load_psf": 30.0,
                "diaphragm_shear_plf": 400.0,
                "moment_capacity_ft_lb_per_ft": 450.0,
                "moment_of_inertia_in4_per_ft": 0.16,
                "design_shear_capacity_plf": 868.0,
                "uplift_capacity_psf": 60.0,
                "zone_area_sf": 2000.0,
                "unit_cost_usd_per_sf": 3.34,
            },
        )
        self.assertTrue(r_deck.ok)
        self.assertTrue(r_deck.output["all_checks_passed"])
        self.assertAlmostEqual(r_deck.output["zone_installed_cost_usd"], 6680.0, places=2)

    def test_electrical_mechanical_civil_new_leaves(self) -> None:
        reg = SkillTreeRegistry.from_file(TREE_PATH)

        # Theorem 36: NEC 310.15 derating catches ambient+bundling under-sizing
        r_elec = reg.run_leaf(
            "domains.electrical.cable_ampacity_derating",
            {
                "base_ampacity_a": 115.0,
                "load_current_a": 80.0,
                "ambient_temp_c": 40.0,
                "num_current_carrying": 6,
                "continuous_load": True,
                "one_way_length_m": 40.0,
                "conductor_area_mm2": 33.6,
                "system_voltage_v": 480.0,
                "phases": 3,
            },
        )
        self.assertTrue(r_elec.ok)
        # 115 * sqrt(35/45) * 0.8 = 81.14 A < 1.25 * 80 = 100 A -> MUST fail ampacity!
        self.assertFalse(r_elec.output["ampacity_compliant"])
        self.assertFalse(r_elec.output["all_checks_passed"])

        # Theorem 37: Exact UPW LCC when r == g vs r != g
        r_lcc_eq = reg.run_leaf(
            "domains.mechanical.cooling_lcc_analyzer",
            {
                "capital_cost_usd": 100_000.0,
                "annual_electric_kwh": 100_000.0,
                "electric_rate_usd_per_kwh": 0.10,
                "discount_rate": 0.05,
                "escalation_rate": 0.05,
                "horizon_years": 20,
            },
        )
        self.assertTrue(r_lcc_eq.ok)
        self.assertAlmostEqual(r_lcc_eq.output["upw_factor"], 20.0 / 1.05, places=6)

        # Theorem 38: OC vs NC clay consolidation settlement continuity & accuracy
        r_geo = reg.run_leaf(
            "domains.civil.footing_settlement",
            {
                "footing_width_m": 2.5,
                "net_bearing_kpa": 120.0,
                "clay_thickness_m": 4.0,
                "initial_void_ratio": 0.9,
                "compression_index_cc": 0.30,
                "recompression_index_cr": 0.06,
                "initial_eff_stress_kpa": 80.0,
                "preconsolidation_kpa": 120.0,
                "stress_increment_kpa": 60.0,
                "allowable_settlement_mm": 120.0,
            },
        )
        self.assertTrue(r_geo.ok)
        expected_sc_mm = (
            (0.06 * 4.0 / 1.9) * math.log10(120.0 / 80.0)
            + (0.30 * 4.0 / 1.9) * math.log10(140.0 / 120.0)
        ) * 1000.0
        self.assertAlmostEqual(r_geo.output["consolidation_settlement_mm"], expected_sc_mm, places=4)


if __name__ == "__main__":
    unittest.main()
