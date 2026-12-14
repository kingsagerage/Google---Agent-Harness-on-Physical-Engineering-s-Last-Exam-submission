"""Unit tests for Theorems 90-91 (Constraint-Repair Convergence & Row-Aware Provenance)."""

from __future__ import annotations

import unittest

from ple_coder.sleep.theory_metrics import (
    iterative_constraint_repair_convergence,
    row_aware_provenance_and_fallback_bound,
)


class TestFinalPushTheorems90To91(unittest.TestCase):
    def test_theorem_90_doubly_exponential_repair_recovery(self) -> None:
        res = iterative_constraint_repair_convergence(
            num_checks=23,
            eps_0=0.15,
            repair_rate_q=0.65,
            rounds=3,
            optimality_o_prime=0.956,
            target_delta=0.05,
        )
        self.assertLess(res["p_feasible_baseline"], 0.03)
        self.assertGreater(res["p_feasible_after_repair"], 0.85)
        self.assertGreaterEqual(res["p_feasible_after_repair"], res["p_feasible_bernoulli_lb"])
        self.assertGreater(res["closure_lift_ratio"], 35.0)
        self.assertGreater(res["expected_bonus_recovery"], 0.45)
        self.assertLessEqual(res["r_star_rounds"], 5.0)

    def test_theorem_91_row_aware_xlsx_and_search_to_list_fallback(self) -> None:
        res = row_aware_provenance_and_fallback_bound(
            num_unique_strings=600,
            window_strings=12,
            p_search_tok=0.0,
            k_list=40,
            n_mcp_records=35,
            rho_match=0.95,
        )
        self.assertLessEqual(res["shared_strings_row_recall_ub"], 0.05)
        self.assertEqual(res["row_aware_recall"], 1.0)
        self.assertGreaterEqual(res["row_recall_gain_factor"], 20.0)
        self.assertEqual(res["rho_search_only"], 0.0)
        self.assertAlmostEqual(res["rho_list_fallback_combined"], 0.95, places=6)
        self.assertEqual(res["fallback_dominates_max"], 1.0)


if __name__ == "__main__":
    unittest.main()
