"""Unit tests verifying Theorems 110-112 mathematical bounds (Iterations 99-102)."""

from __future__ import annotations

import unittest

from ple_coder.sleep.theory_metrics import (
    deep_pdf_ocr_recall_lift,
    sku_grounding_closure_bound,
    version_lattice_quarantine_survival,
)


class TestTheorems110To112Math(unittest.TestCase):
    def test_theorem_110_sku_grounding_closure_lift(self) -> None:
        res = sku_grounding_closure_bound(n_skus=3, delta_sku=0.35, repair_prob=0.85, repair_rounds=2)
        self.assertAlmostEqual(res["p_grounded_unchecked"], 0.65**3, places=6)
        self.assertGreater(res["p_grounded_with_sku_gate"], 0.98)
        self.assertGreater(res["grounding_lift_ratio"], 3.5)

    def test_theorem_111_version_lattice_quarantine_survival(self) -> None:
        res = version_lattice_quarantine_survival(
            k_ver_traps=2, k_prose_traps=1, eps_trap=0.40, eps_residual=0.02
        )
        self.assertEqual(res["total_stealth_traps"], 3.0)
        self.assertAlmostEqual(res["p_zero_wrong_before"], 0.216, places=6)
        self.assertGreater(res["p_zero_wrong_after"], 0.94)
        self.assertGreater(res["survival_lift_ratio"], 4.3)

    def test_theorem_112_deep_pdf_ocr_recall_lift(self) -> None:
        res = deep_pdf_ocr_recall_lift(a_shallow=10, a_deep=6, a_scan=4, eps_ocr=0.15)
        self.assertAlmostEqual(res["recall_shallow_10p"], 0.50, places=6)
        self.assertAlmostEqual(res["recall_deep_40p_ocr"], 0.97, places=6)
        self.assertGreater(res["recall_lift_ratio"], 1.9)


if __name__ == "__main__":
    unittest.main()
