"""Empirical & numerical verification of Iteration 0 Theorems 1, 2, and 3."""

from __future__ import annotations

import math
import random
import unittest

from ple_coder.sleep.theory_metrics import (
    branching_efficiency_factor,
    certified_generalization_score,
    evaluate_paired_mutation,
    flat_context_tokens,
    is_leaf_non_harmful,
    max_per_hop_error_for_dominance,
    mdl_generalization_penalty,
    safety_gate_leverage_ratio,
    tree_context_tokens_upper_bound,
)


class TestTheorem1ContextScaling(unittest.TestCase):
    def test_integer_optimal_branching_factor_is_three(self) -> None:
        scores = {b: branching_efficiency_factor(b) for b in range(2, 15)}
        best_b = min(scores, key=scores.__getitem__)
        self.assertEqual(best_b, 3)
        self.assertAlmostEqual(branching_efficiency_factor(math.e), math.e, places=10)

    def test_sublinear_tree_beats_flat_at_scale(self) -> None:
        c_leaf = 120
        for n_leaves in (45, 135, 405):
            c_flat = flat_context_tokens(n_leaves, c_leaf)
            c_tree = tree_context_tokens_upper_bound(n_leaves, b=3, k_targets=1, c_leaf=c_leaf)
            self.assertLess(c_tree, c_flat)

    def test_per_hop_dominance_error_threshold(self) -> None:
        # If flat drops from 0.90 to 0.65 due to context bloat and depth=3:
        eps_max = max_per_hop_error_for_dominance(p_succ_flat=0.65, p_succ_tree=0.90, depth=3)
        self.assertGreater(eps_max, 0.10)
        # Verify boundary identity: (1 - eps_max)^D * p_tree == p_flat
        self.assertAlmostEqual(((1.0 - eps_max) ** 3) * 0.90, 0.65, places=10)


class TestTheorem2SafetyGateLeverage(unittest.TestCase):
    def test_exact_exponential_leverage_matches_monte_carlo(self) -> None:
        # Prediction P2 parameters: M=6 checks, K=4 offloaded, delta=0.15, q=0.9, delta_leaf=0.02
        m_total, k_leaves = 6, 4
        delta_llm, delta_leaf, q_route = 0.15, 0.02, 0.90

        analytic_ratio = safety_gate_leverage_ratio(
            k_leaves=k_leaves, q_route=q_route, delta_llm=delta_llm, delta_leaf=delta_leaf
        )
        # Exact analytic ratio: ((1 - (0.9*0.02 + 0.1*0.15)) / 0.85)^4 = (0.967 / 0.85)^4 ~= 1.6751
        self.assertAlmostEqual(analytic_ratio, (0.967 / 0.85) ** 4, places=10)
        self.assertGreater(analytic_ratio, 1.67)

        rng = random.Random(42)
        trials = 40_000
        base_pass = 0
        tree_pass = 0
        for _ in range(trials):
            if all(rng.random() >= delta_llm for _ in range(m_total)):
                base_pass += 1
            ok = True
            for j in range(m_total):
                if j < k_leaves and rng.random() < q_route:
                    err = delta_leaf
                else:
                    err = delta_llm
                if rng.random() < err:
                    ok = False
                    break
            if ok:
                tree_pass += 1

        empirical_ratio = tree_pass / base_pass
        self.assertAlmostEqual(empirical_ratio, analytic_ratio, delta=0.04)

    def test_harm_threshold_catches_misrouted_skill(self) -> None:
        # Zero misrouting (strict contract guard) -> always non-harmful when delta_leaf < delta_llm
        self.assertTrue(is_leaf_non_harmful(q_route=0.5, delta_llm=0.15, delta_leaf=0.02, eta_misroute=0.0))
        # High misrouting rate with severe error (delta_mis=0.95) -> harmful!
        self.assertFalse(
            is_leaf_non_harmful(
                q_route=0.3, delta_llm=0.15, delta_leaf=0.02, eta_misroute=0.2, delta_mis=0.95
            )
        )


class TestTheorem3MDLGeneralization(unittest.TestCase):
    def test_penalty_scales_with_dl_and_sample_size(self) -> None:
        p_small = mdl_generalization_penalty(dl_bits=500.0, n_tasks=29)
        p_large = mdl_generalization_penalty(dl_bits=1500.0, n_tasks=29)
        p_more_data = mdl_generalization_penalty(dl_bits=1500.0, n_tasks=100)
        self.assertGreater(p_large, p_small)
        self.assertLess(p_more_data, p_large)

    def test_compression_abstraction_accepted_even_with_equal_reward(self) -> None:
        rewards = [0.8, 0.7, 0.9, 0.6, 0.85]
        # Abstraction reduces DL from 4000 bits -> 2500 bits while preserving exact reward.
        decision = evaluate_paired_mutation(
            rewards_current=rewards,
            rewards_candidate=rewards,
            dl_current_bits=4000.0,
            dl_candidate_bits=2500.0,
            complexity_scale=1e-3,
        )
        self.assertTrue(decision.accepted)
        self.assertGreater(decision.delta_generalization_score, 0.0)

    def test_bloated_zero_gain_leaf_rejected(self) -> None:
        rewards = [0.8, 0.7, 0.9, 0.6, 0.85]
        decision = evaluate_paired_mutation(
            rewards_current=rewards,
            rewards_candidate=rewards,
            dl_current_bits=2500.0,
            dl_candidate_bits=4000.0,
            complexity_scale=1e-3,
        )
        self.assertFalse(decision.accepted)

    def test_catastrophic_single_task_regression_rejected_despite_mean_gain(self) -> None:
        curr = [0.80, 0.50, 0.50, 0.50, 0.50]
        # Task 0 crashes safety gate (0.80 -> 0.00), even though tasks 1-4 jump hugely.
        cand = [0.00, 0.95, 0.95, 0.95, 0.95]
        decision = evaluate_paired_mutation(
            rewards_current=curr,
            rewards_candidate=cand,
            dl_current_bits=2000.0,
            dl_candidate_bits=2100.0,
            max_single_task_regression=0.05,
        )
        self.assertFalse(decision.accepted)
        self.assertIn("regression", decision.reason.lower())
        self.assertGreater(
            certified_generalization_score(0.9, 100.0, 29),
            certified_generalization_score(0.5, 100.0, 29),
        )


if __name__ == "__main__":
    unittest.main()
