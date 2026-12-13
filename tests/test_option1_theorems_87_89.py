"""Unit tests for Theorems 87-89 & Corollaries 81-C-83-C (Option 1 Math Hardening)."""

from __future__ import annotations

import math
import unittest

from ple_coder.sleep.theory_metrics import (
    budget_aware_reserve_horizon_control,
    correlated_feasibility_collapse_beta_binomial,
    multihop_snippet_closure_bound,
    skill_shadowing_tree_vs_flat,
    subgaussian_turn0_context_dilution,
    wald_inverse_gaussian_cliff_cdf,
)


class TestOption1Theorems87To89(unittest.TestCase):
    def test_theorem_87_bats_eliminates_subcritical_cliff_with_zero_cache_invalidation(self) -> None:
        res60 = budget_aware_reserve_horizon_control(
            budget=60,
            mu_write=8.0,
            var_write=4.0,
            scale_write=0.5,
            alpha=0.05,
            mu_crit_blind=73.5,
            sigma_crit_blind=3.0,
            mu_gather=65.5,
            s_star=0.661,
        )
        # Budget-blind baseline collapses to ~0 at B=60
        self.assertLess(res60["blind_expected_score"], 0.005)
        # BATS reserve triggers before timeout and yields strictly positive lift
        self.assertGreater(res60["reserve_steps"], 8.0)
        self.assertLess(res60["t_star_switch"], 60.0)
        self.assertGreater(res60["bats_expected_score_lb"], 0.45)
        self.assertGreater(res60["cliff_lift_lb"], 0.45)
        self.assertEqual(res60["prefix_cache_invalidation_tokens"], 0.0)
        self.assertLessEqual(res60["timeout_risk_ub"], 0.05)

    def test_theorem_88_multihop_snippet_expansion_and_spec_clause_gain(self) -> None:
        res = multihop_snippet_closure_bound(
            hop_depth=2,
            doc_chars=600,
            old_snip_chars=140,
            expanded_snip_chars=500,
            p_entity=1.0,
            w_spec=22.0 / 108.0,
            p_cite=0.80,
            rho_spec=0.75,
        )
        self.assertAlmostEqual(res["rho_chain_old_snip"], (140.0 / 600.0) ** 2, places=6)
        self.assertAlmostEqual(res["rho_chain_expanded"], (500.0 / 600.0) ** 2, places=6)
        self.assertGreater(res["survival_gain_factor"], 12.5)
        self.assertGreater(res["spec_clause_rubric_lift_lb"], 0.12)
        self.assertEqual(res["extra_turn0_tokens"], 0.0)

    def test_theorem_89_skill_shadowing_tree_dominates_flat_for_30_leaves(self) -> None:
        res = skill_shadowing_tree_vs_flat(
            n_skills=30,
            depth=3,
            branching_factor=5,
            delta_skill=2.5,
            delta_sleep=0.8,
        )
        self.assertEqual(res["dominance_threshold_n"], 13.0)
        self.assertEqual(res["tree_strictly_dominates"], 1.0)
        self.assertGreater(res["p_shadow_flat"], 0.65)
        self.assertLess(res["p_shadow_tree_no_sleep"], res["p_shadow_flat"])
        self.assertLess(res["p_shadow_tree_with_sleep"], res["p_shadow_tree_no_sleep"])
        self.assertLessEqual(res["p_shadow_tree_with_sleep"], res["p_shadow_tree_union_ub"] + 1e-12)
        self.assertGreater(res["shadowing_reduction_ratio"], 2.0)

    def test_corollary_81c_correlated_beta_binomial_fkg_sandwich_and_dominance(self) -> None:
        for rho in (0.0, 0.05, 0.20, 0.50):
            res = correlated_feasibility_collapse_beta_binomial(
                num_checks=23,
                epsilon=0.15,
                rho=rho,
                citation_grounding=1.0,
                optimality_o_prime=0.90,
            )
            self.assertEqual(res["fkg_sandwich_holds"], 1.0)
            self.assertGreater(res["verification_vs_opt_ratio"], 1.5)
        r20 = correlated_feasibility_collapse_beta_binomial(num_checks=23, epsilon=0.15, rho=0.20)
        self.assertGreater(r20["verification_vs_opt_ratio"], 7.0)
        self.assertLess(r20["p_feasible_correlated"], 0.30)

    def test_corollary_82c_subgaussian_variance_amplifies_turn0_dilution(self) -> None:
        r0 = subgaussian_turn0_context_dilution(n_relevant=1200, l_hist=50, l_flat=3800, logit_margin=5.0, distractor_sigma=0.0)
        r1 = subgaussian_turn0_context_dilution(n_relevant=1200, l_hist=50, l_flat=3800, logit_margin=5.0, distractor_sigma=1.5)
        self.assertEqual(r1["variance_amplifies_dilution"], 1.0)
        self.assertGreater(r1["snr_degradation_subgaussian"], r0["snr_degradation_subgaussian"])
        self.assertGreater(r1["snr_degradation_subgaussian"], 3.0)

    def test_corollary_83c_wald_inverse_gaussian_positive_support_and_monotonicity(self) -> None:
        c0 = wald_inverse_gaussian_cliff_cdf(0.0, mu_crit=73.5, lam=15000.0, s_star=0.661)
        c60 = wald_inverse_gaussian_cliff_cdf(60.0, mu_crit=73.5, lam=15000.0, s_star=0.661)
        c73 = wald_inverse_gaussian_cliff_cdf(73.5, mu_crit=73.5, lam=15000.0, s_star=0.661)
        c160 = wald_inverse_gaussian_cliff_cdf(160.0, mu_crit=73.5, lam=15000.0, s_star=0.661)
        self.assertEqual(c0["completion_prob"], 0.0)
        self.assertLess(c60["completion_prob"], 0.05)
        self.assertGreater(c73["completion_prob"], 0.45)
        self.assertLess(c73["completion_prob"], 0.60)
        self.assertGreater(c160["completion_prob"], 0.999)
        self.assertTrue(c0["expected_score"] < c60["expected_score"] < c73["expected_score"] < c160["expected_score"])


if __name__ == "__main__":
    unittest.main()
