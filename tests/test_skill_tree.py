"""Tests for SkillTree loading, progressive disclosure, seeded leaves, and Theorem 2 contract guards."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ple_coder.tree.registry import SkillTreeRegistry

TREE_PATH = Path(__file__).resolve().parent.parent / "ple_coder" / "leaves" / "tree.json"


class TestSeededSkillTree(unittest.TestCase):
    def setUp(self) -> None:
        self.registry = SkillTreeRegistry.from_file(TREE_PATH)

    def test_tree_structure_and_theorem1_branching_cap(self) -> None:
        tree = self.registry.tree
        self.assertEqual(tree.root_id, "root")
        self.assertGreaterEqual(len(tree.leaves()), 5)
        self.assertLessEqual(tree.max_branching_factor(), 5)
        self.assertEqual(tree.overloaded_branches(b_max=5), [])

        # Progressive disclosure at trunk loads strictly fewer tokens than dumping all leaf specs.
        _, trunk_tokens = self.registry.inspect_node("root")
        flat_tokens = sum(leaf.full_spec_token_cost() for leaf in tree.leaves())
        self.assertLess(trunk_tokens, flat_tokens)

    def test_unit_converter_and_contract_guard(self) -> None:
        ok_res = self.registry.run_leaf(
            "shared.unit_converter",
            {"value": 10.0, "from_unit": "ft", "to_unit": "m"},
        )
        self.assertTrue(ok_res.ok)
        self.assertAlmostEqual(ok_res.output["converted_value"], 3.048, places=6)

        # Theorem 2 guard: cross-dimension conversion must fail with contract_error=True
        bad_res = self.registry.run_leaf(
            "shared.unit_converter",
            {"value": 10.0, "from_unit": "ft", "to_unit": "kN"},
        )
        self.assertFalse(bad_res.ok)
        self.assertTrue(bad_res.contract_error)

    def test_voltage_drop_leaf(self) -> None:
        res = self.registry.run_leaf(
            "domains.electrical.voltage_drop",
            {
                "current_a": 40.0,
                "one_way_length_m": 30.0,
                "conductor_area_mm2": 10.0,
                "system_voltage_v": 240.0,
                "phases": 1,
                "material": "copper",
                "max_drop_pct": 3.0,
            },
        )
        self.assertTrue(res.ok)
        self.assertAlmostEqual(res.output["voltage_drop_v"], 5.136, places=3)
        self.assertTrue(res.output["compliant"])

        # Contract refusal on invalid phase count
        bad = self.registry.run_leaf(
            "domains.electrical.voltage_drop",
            {
                "current_a": 40.0,
                "one_way_length_m": 30.0,
                "conductor_area_mm2": 10.0,
                "system_voltage_v": 240.0,
                "phases": 2,
            },
        )
        self.assertFalse(bad.ok)
        self.assertTrue(bad.contract_error)

    def test_beam_bending_and_safety_gate_checker(self) -> None:
        beam = self.registry.run_leaf(
            "domains.structural.beam_bending",
            {
                "span_m": 6.0,
                "uniform_load_n_per_m": 12000.0,
                "section_modulus_m3": 5.0e-4,
                "moment_of_inertia_m4": 8.0e-5,
                "youngs_modulus_pa": 200e9,
                "allowable_stress_pa": 165e6,
                "deflection_limit_ratio": 360.0,
            },
        )
        self.assertTrue(beam.ok)
        self.assertTrue(beam.output["all_checks_passed"])

        gate = self.registry.run_leaf(
            "verify.safety_gate_checker",
            {
                "checks": [
                    {
                        "name": "beam_stress",
                        "actual": beam.output["max_bending_stress_pa"],
                        "limit": beam.output["allowable_stress_pa"],
                        "operator": "<=",
                        "unit": "Pa",
                    },
                    {
                        "name": "beam_deflection",
                        "actual": beam.output["max_deflection_m"],
                        "limit": beam.output["allowable_deflection_m"],
                        "operator": "<=",
                        "unit": "m",
                    },
                ]
            },
        )
        self.assertTrue(gate.ok)
        self.assertEqual(gate.output["safety_gate_indicator"], 1)

    def test_workspace_manifest_leaf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "spec.pdf").write_bytes(b"%PDF-1.4")
            (p / "loads.csv").write_text("a,b\n1,2\n", encoding="utf-8")
            res = self.registry.run_leaf("shared.workspace_manifest", {"root_dir": tmp})
            self.assertTrue(res.ok)
            self.assertEqual(res.output["total_files"], 2)
            self.assertEqual(res.output["by_extension"][".pdf"], 1)


if __name__ == "__main__":
    unittest.main()
