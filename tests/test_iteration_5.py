"""Unit and empirical regression tests verifying Iteration 5 Theorems 15, 16, and 17."""

from __future__ import annotations

import unittest

from experiments.iteration_5_validation import (
    run_experiment_5a_guardrail_decay,
    run_experiment_5b_closed_loop_convergence,
    run_experiment_5c_budgeted_distillation,
)


class TestIteration5GuardrailsAndConvergence(unittest.TestCase):
    def test_theorem15_guardrail_decay_and_harm_gate_p16(self) -> None:
        res = run_experiment_5a_guardrail_decay(n_trials=200)
        self.assertLess(res["harmful_guardrail_net_benefit"], 0.0)
        self.assertGreater(res["clean_guardrail_net_benefit"], 0.0)

        rows = res["rows"]
        for row in rows:  # type: ignore[union-attr]
            self.assertAlmostEqual(row["empirical_fail"], row["exact_thm15_fail"], delta=0.015)
            self.assertLessEqual(row["exact_thm15_fail"], row["dist_free_upper_bound"] + 1e-12)
        # Residual failure decays substantially from baseline 0.65 down near irreducible (1-0.85)*0.65 = 0.0975
        self.assertLess(rows[-1]["empirical_fail"], 0.13)  # type: ignore[index]

    def test_theorem16_monotone_mdl_convergence_and_dl_ceiling_p17(self) -> None:
        res = run_experiment_5b_closed_loop_convergence()
        self.assertTrue(res["converged"])
        self.assertEqual(res["cycles_detected"], 0)
        self.assertGreaterEqual(res["accepted_steps"], 3)
        self.assertLessEqual(res["accepted_steps"], res["theorem16_max_steps"])
        self.assertGreater(res["final_g"], res["initial_g"])
        self.assertLessEqual(res["max_observed_dl"], res["theorem16_dl_ceiling"])
        self.assertTrue(res["bloat_lessons_rejected"])

    def test_theorem17_budgeted_lesson_packing_and_pass_lift_p18(self) -> None:
        res = run_experiment_5c_budgeted_distillation()
        self.assertGreaterEqual(
            res["knapsack_min_approx_ratio"], res["theorem17_guaranteed_ratio"]
        )
        self.assertGreaterEqual(res["distilled_lessons_injected"], 4.0)
        self.assertLessEqual(res["max_node_lesson_tokens"], 60.0)
        self.assertAlmostEqual(res["round0_safety_pass_rate"], 1.0 / 3.0, places=4)
        self.assertGreaterEqual(res["round1_safety_pass_rate"], 0.90)


if __name__ == "__main__":
    unittest.main()
