"""Unit and empirical regression tests verifying Iteration 1 Theorems 4, 5, and 6."""

from __future__ import annotations

import unittest

from experiments.iteration_1_validation import (
    run_experiment_1a_hucb_scaling,
    run_experiment_1b_coherence_and_paired_variance,
    run_experiment_1c_parametric_abstraction_generalization,
)
from ple_coder.sleep.sleep_engine import SleepEngine
from ple_coder.sleep.theory_metrics import (
    abstraction_dl_savings,
    adaptive_paired_lcb,
    branch_variance_reduction,
    empirical_bernstein_crossover_n,
    empirical_bernstein_paired_lcb,
    flat_ucb_regret_upper_bound,
    hucb_regret_upper_bound,
    min_reuse_threshold_m_star,
    required_dl_savings_for_lossy_abstraction,
)
from ple_coder.tree.registry import SkillTreeRegistry
from ple_coder.tree.schema import SkillNode


class TestIteration1TheoremsAndExperiments(unittest.TestCase):
    def test_theorem4_analytic_bounds_and_empirical_scaling_p4(self) -> None:
        # Analytic bound: H-UCB grows O(D(b-1)) while Flat grows O(b^D - 1)
        b_hucb = hucb_regret_upper_bound(horizon=1500, depth=5, branching_factor=3, delta_sep=0.15)
        b_flat = flat_ucb_regret_upper_bound(horizon=1500, n_leaves=243, delta_sep=0.15)
        self.assertLess(b_hucb * 10.0, b_flat)

        # Empirical validation P4 across N in {9, 27, 81, 243} at non-saturated horizon T=3000
        rows = run_experiment_1a_hucb_scaling(depths=(2, 3, 4, 5), b=3, horizon=3000, n_seeds=3)
        row_243 = rows[-1]
        self.assertEqual(int(row_243["n_leaves"]), 243)
        self.assertGreater(row_243["regret_speedup"], 4.0)
        self.assertGreater(row_243["token_reduction"], 10.0)
        # Verify empirical regret strictly respects Theorem 4's finite-time upper bound
        self.assertLess(row_243["hucb_regret"], row_243["theorem4_upper_bound"])

    def test_theorem5_coherence_split_and_paired_variance_p5(self) -> None:
        # Exact Law of Total Variance identity check
        a = [0.8, 0.9, 0.85, 0.85]
        b = [0.1, 0.2, 0.15, 0.15]
        dv = branch_variance_reduction(a, b)
        # w_A = 0.5, w_B = 0.5, mu_A = 0.85, mu_B = 0.15 => 0.25 * 0.49 = 0.1225
        self.assertAlmostEqual(dv, 0.1225, places=10)

        # Corollary 5.3 exact crossover check: n_0*(0.05) == 52
        self.assertEqual(empirical_bernstein_crossover_n(0.05), 52)

        # Empirical validation P5
        res = run_experiment_1b_coherence_and_paired_variance(n_tasks=29, n_trials=150)
        self.assertGreater(res["coherence_delta_var"], 0.04)
        self.assertLess(res["regret_split"], res["regret_unsplit"])
        self.assertGreater(res["mean_rho_eff"], 0.70)
        self.assertGreater(res["empirical_variance_reduction_factor"], 3.0)
        self.assertEqual(res["hoeffding_tighter_at_n29_rate"], 1.0)
        self.assertGreaterEqual(res["eb_coverage_at_n100"], 0.95)
        self.assertGreater(res["eb_tighter_than_hoeffding_at_n100_rate"], 0.95)

    def test_theorem6_m_star_and_parametric_abstraction_p6(self) -> None:
        m_star = min_reuse_threshold_m_star(
            routine_bits=400.0, call_bits=50.0, alpha_overhead=1.25, contract_bits=120.0
        )
        # (1.25*400 + 120) / (400 - 50) = 620 / 350 = 1.7714... => m >= 2 saves bits!
        self.assertAlmostEqual(m_star, 620.0 / 350.0, places=8)
        self.assertGreater(abstraction_dl_savings([400.0, 400.0], 620.0, 50.0), 0.0)
        self.assertLess(abstraction_dl_savings([400.0], 620.0, 50.0), 0.0)

        # Theorem 6.2 lossy threshold sanity
        req_dl = required_dl_savings_for_lossy_abstraction(
            psi_current=0.20, eps_abs=0.02, n_tasks=29, complexity_scale=1e-3
        )
        self.assertGreater(req_dl, 0.0)

        # Empirical validation P6: Parameterized AST unifies all 4 families while literal AST finds 0!
        res = run_experiment_1c_parametric_abstraction_generalization()
        self.assertEqual(int(res["literal_candidates_found"]), 0)
        self.assertEqual(int(res["parameterized_candidates_found"]), 4)
        self.assertEqual(int(res["promoted_passing_m_star"]), 4)
        self.assertGreater(res["total_delta_dl_bits_saved"], 0.0)
        self.assertGreater(
            res["mdl_sleep_held_out_reward"], res["greedy_memorization_held_out_reward"]
        )
        self.assertGreater(res["mdl_sleep_held_out_reward"], res["baseline_held_out_reward"])

    def test_sleep_engine_empirical_bernstein_gate(self) -> None:
        from pathlib import Path

        tree_path = Path(__file__).resolve().parent.parent / "ple_coder" / "leaves" / "tree.json"
        reg = SkillTreeRegistry.from_file(tree_path)
        engine = SleepEngine(complexity_scale=1e-5)

        new_leaf = SkillNode(
            node_id="domains.electrical.strict_gate_leaf",
            kind="leaf",
            title="Strict Gate Leaf",
            summary="Candidate leaf tested against Bernstein LCB.",
            parent_id="domains.electrical",
            callable_path="ple_coder.leaves.electrical.voltage_drop:run",
        )
        cand = engine.propose_add_leaf(reg.tree, "domains.electrical", new_leaf)

        # Tiny noisy gain (+0.02 on n=6) fails adaptive LCB > 0 even if mean gain > 0
        curr_r = [0.50, 0.55, 0.60, 0.45, 0.52, 0.58]
        cand_r_weak = [0.52, 0.57, 0.62, 0.47, 0.54, 0.60]
        _, dec_weak = engine.commit_or_reject_mutation(
            reg.tree, cand, curr_r, cand_r_weak, require_bernstein_lcb_above=0.0
        )
        self.assertFalse(dec_weak.accepted)
        self.assertIn("paired LCB", dec_weak.reason)

        # Below crossover (n=29): adaptive_paired_lcb picks Hoeffding; strong gain (+0.50) passes
        lcb_29, method_29 = adaptive_paired_lcb([0.50] * 29, alpha=0.05)
        self.assertEqual(method_29, "hoeffding")
        self.assertGreater(lcb_29, 0.0)

        # Above crossover (n=60 >= 52): adaptive_paired_lcb picks Empirical-Bernstein; +0.35 passes
        lcb_60, method_60 = adaptive_paired_lcb([0.35] * 60, alpha=0.05)
        self.assertEqual(method_60, "empirical_bernstein")
        self.assertGreater(lcb_60, 0.0)
        self.assertGreater(empirical_bernstein_paired_lcb([0.35] * 60, alpha=0.05), 0.0)

        curr_60 = [0.40 + 0.01 * (i % 10) for i in range(60)]
        cand_60 = [x + 0.35 for x in curr_60]
        _, dec_strong = engine.commit_or_reject_mutation(
            reg.tree, cand, curr_60, cand_60, require_bernstein_lcb_above=0.0
        )
        self.assertTrue(dec_strong.accepted)


if __name__ == "__main__":
    unittest.main()
