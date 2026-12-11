"""Unit and empirical regression tests verifying Iteration 3 Theorems 10, 11, and 12."""

from __future__ import annotations

import math
import unittest

from experiments.iteration_3_validation import (
    run_experiment_3a_bayesian_bug_and_breakeven,
    run_experiment_3b_economic_beam_optimization,
    run_experiment_3c_wake_to_sleep_crystallization,
)
from ple_coder.harness.crystallizer import compile_safe_leaf_callable
from ple_coder.sleep.theory_metrics import (
    evaluate_crystallization_decision,
    expected_order_stat_utility_lower_bound,
)


class TestIteration3TheoremsAndCrystallizer(unittest.TestCase):
    def test_theorems10_and_11_breakeven_and_bayesian_bug_gate_p10_p11(self) -> None:
        res = run_experiment_3a_bayesian_bug_and_breakeven(n_trials=15_000)
        self.assertAlmostEqual(res["m_star_time"], 60.0 / 14.99, places=4)
        self.assertGreater(res["k_star_m1"], 2.5)
        self.assertEqual(res["k_star_m10"], 0.0)
        self.assertTrue(math.isinf(res["k_star_tautological"]))

        rows = res["rows"]
        for row in rows:  # type: ignore[union-attr]
            self.assertAlmostEqual(row["empirical_p_bug"], row["analytic_p_bug"], delta=0.015)

        # At M=1, k=0 and k=2 are strictly worse than ad-hoc (0.90), while k=4 beats ad-hoc!
        r_m1 = res["adhoc_reliability_m1"]
        self.assertLess(rows[0]["reliability_cryst"], r_m1)  # type: ignore[index]
        self.assertLess(rows[2]["reliability_cryst"], r_m1)  # type: ignore[index]
        self.assertGreater(rows[4]["reliability_cryst"], r_m1)  # type: ignore[index]

        # Decision gate rejects one-shot (M=2) and under-tested (k=0), approves sweep (M=50, k=4)
        d_oneshot = evaluate_crystallization_decision(expected_calls=2, k_tests=4)
        self.assertFalse(d_oneshot.should_crystallize)
        d_untested = evaluate_crystallization_decision(expected_calls=50, k_tests=0)
        self.assertFalse(d_untested.should_crystallize)
        d_good = evaluate_crystallization_decision(expected_calls=50, k_tests=4)
        self.assertTrue(d_good.should_crystallize)

    def test_theorem12_economic_beam_optimization_lift_p12(self) -> None:
        # Uniform order-stat check
        self.assertAlmostEqual(expected_order_stat_utility_lower_bound(9, dim_alpha=1.0), 0.9, places=10)

        res = run_experiment_3b_economic_beam_optimization(n_episodes=200)
        # Crystallized sweep finds higher economic utility than ad-hoc search
        self.assertGreater(res["cryst_mean_utility"], res["adhoc_mean_utility"])
        # Unverified crystallization (k=0) is hurt badly by correlated latent bugs vs. verified (k=4)
        self.assertGreater(res["verified_cryst_ple_score"], res["unverified_cryst_ple_score"] + 0.15)
        # Verified crystallization strictly beats Ad-Hoc Search in expected safety-gated PLE score!
        self.assertGreater(res["verified_cryst_ple_score"], res["adhoc_ple_score"] + 0.08)

    def test_wake_to_sleep_crystallizer_and_ast_sandbox(self) -> None:
        # Unsafe imports/builtins must be blocked by AST safety audit
        with self.assertRaises(ValueError):
            compile_safe_leaf_callable("import os\ndef run(args):\n    return {'x': os.getcwd()}\n")
        with self.assertRaises(ValueError):
            compile_safe_leaf_callable("def run(args):\n    return {'x': open('a').read()}\n")

        res = run_experiment_3c_wake_to_sleep_crystallization()
        self.assertTrue(res["buggy_draft_rejected"])
        self.assertTrue(res["verified_leaf_mounted_and_ran"])
        self.assertTrue(res["permanent_tree_isolated"])
        self.assertGreaterEqual(res["sleep_mined_crystallized_candidates"], 1)


if __name__ == "__main__":
    unittest.main()
