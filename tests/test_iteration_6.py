"""Unit and empirical regression tests verifying Iteration 6 Theorems 18, 19, and 20."""

from __future__ import annotations

import unittest

from experiments.iteration_6_validation import (
    run_experiment_6a_non_monotone_aisc_catalog,
    run_experiment_6b_disambiguation_and_zero_pollution,
    run_experiment_6c_escalation_portfolio,
)


class TestIteration6EconomicDescentAndDisambiguation(unittest.TestCase):
    def test_theorem18_non_monotone_aisc_short_circuit_beats_binary_search_p19(self) -> None:
        res = run_experiment_6a_non_monotone_aisc_catalog()
        # Real AISC non-monotonicity: short-circuit hits exact W21x62 (1.000), binary search misses!
        self.assertEqual(res["short_circuit_choice"], "W21x62")
        self.assertEqual(res["leaf_optimal_label"], "W21x62")
        self.assertEqual(res["short_circuit_utility"], 1.0)
        self.assertLess(res["binary_search_utility"], 1.0)

    def test_theorem19_top3_disambiguation_and_zero_pollution_p20(self) -> None:
        res = run_experiment_6b_disambiguation_and_zero_pollution()
        self.assertEqual(res["top3_disambiguation_recall"], 1.0)
        self.assertEqual(res["bogus_leaf_name_pollution_count"], 0.0)
        self.assertEqual(res["root_lesson_count"], 1.0)
        self.assertGreater(res["step_overhead_reduction_ratio"], 3.0)

    def test_theorem20_safety_gated_escalation_portfolio_p21(self) -> None:
        res = run_experiment_6c_escalation_portfolio(n_trials=15_000)
        self.assertAlmostEqual(res["empirical_safety_pass"], res["analytic_safety_pass"], delta=0.01)
        self.assertAlmostEqual(res["empirical_reward"], res["analytic_reward"], delta=0.01)
        self.assertGreater(res["empirical_safety_pass"], 0.98)
        self.assertGreater(res["cost_savings_vs_strong_pct"], 70.0)


if __name__ == "__main__":
    unittest.main()
