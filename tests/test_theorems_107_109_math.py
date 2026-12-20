"""Unit tests verifying Theorems 107-109 mathematical bounds (Iterations 95-98)."""

from __future__ import annotations

import unittest

from ple_coder.sleep.theory_metrics import (
    contradiction_graph_recall_lift,
    parametric_deliverable_closure_bound,
    stratified_mining_coverage_lift,
)


class TestTheorems107To109Math(unittest.TestCase):
    def test_theorem_107_stratified_mining_dominance(self) -> None:
        res = stratified_mining_coverage_lift(
            n_docs=16, greedy_visited_docs=2, r_max=120, m_hard_families=21
        )
        self.assertEqual(res["stratified_doc_coverage"], 1.0)
        self.assertAlmostEqual(res["greedy_doc_coverage"], 0.125, places=6)
        self.assertGreater(res["expected_recall_stratified"], 0.99)
        self.assertGreater(res["recall_lift_ratio"], 7.5)
        self.assertGreater(res["p_h1_stratified"], res["p_h1_greedy"] * 1e6)

    def test_theorem_108_parametric_deliverable_closure(self) -> None:
        # 3 plants x 2 parametric files (CT_SCHEDULE_P.dxf, CT_CALC_P.xlsx)
        res = parametric_deliverable_closure_bound(
            k_items=3, m_param_templates=2, delta_omission=0.35, repair_prob=0.80, repair_rounds=2
        )
        self.assertEqual(res["parametric_file_count"], 6.0)
        self.assertAlmostEqual(res["p_valid_literal_only_audit"], 0.65**6, places=6)
        self.assertGreater(res["p_valid_parametric_closure"], 0.95)
        self.assertGreater(res["validity_lift_ratio"], 12.0)

    def test_theorem_109_contradiction_graph_recall_and_antidilution(self) -> None:
        res = contradiction_graph_recall_lift(
            n_docs=20, k_read=10, eps_parse=0.10, digest_tokens=160, prompt_tokens=4000
        )
        self.assertAlmostEqual(res["p_naive_quadratic"], 0.25, places=6)
        self.assertAlmostEqual(res["p_contradiction_graph"], 0.90, places=6)
        self.assertAlmostEqual(res["recall_lift_ratio"], 3.6, places=6)
        self.assertEqual(res["anti_dilution_safe"], 1.0)


if __name__ == "__main__":
    unittest.main()
