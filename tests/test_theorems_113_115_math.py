"""Unit tests verifying Theorems 113-115 OOD generalization bounds (Iterations 103-106)."""

from __future__ import annotations

import unittest

from ple_coder.sleep.theory_metrics import (
    dual_floor_register_precision_survival,
    ood_unit_contradiction_generalization_lift,
    schema_induced_deliverable_closure_bound,
)


class TestTheorems113To115Math(unittest.TestCase):
    def test_theorem_113_ood_unit_contradiction_lift(self) -> None:
        res = ood_unit_contradiction_generalization_lift(
            k_dom_concepts=60, k_whitelist=8, p_unit_bearing=0.85, eps_parse=0.10
        )
        self.assertAlmostEqual(res["ood_recall_static_whitelist"], 0.12, places=6)
        self.assertAlmostEqual(res["ood_recall_open_unit_graph"], 0.765, places=6)
        self.assertAlmostEqual(res["ood_generalization_lift_ratio"], 6.375, places=6)

    def test_theorem_114_schema_induced_deliverable_closure(self) -> None:
        res = schema_induced_deliverable_closure_bound(
            s_sheets=2, s_sections=2, s_dxf_keys=2, delta_sch=0.25, repair_prob=0.85, repair_rounds=2
        )
        self.assertAlmostEqual(res["p_valid_unchecked"], 0.75**6, places=6)
        self.assertGreater(res["p_valid_schema_induced"], 0.98)
        self.assertGreater(res["compliance_lift_ratio"], 5.5)

    def test_theorem_115_dual_floor_precision_recovery(self) -> None:
        # Mirrors wind-diaphragm-shear: 7 grounded + 5 ungrounded -> 0.583 < 0.60 voided!
        res = dual_floor_register_precision_survival(
            n_grounded=7, n_ungrounded=5, precision_floor=0.60, gate_rejection_eta=0.60
        )
        self.assertEqual(res["voided_before"], 1.0)
        self.assertEqual(res["voided_after"], 0.0)
        self.assertEqual(res["max_tolerable_ungrounded_rows"], 4.0)
        self.assertGreater(res["precision_after"], 0.75)


if __name__ == "__main__":
    unittest.main()
