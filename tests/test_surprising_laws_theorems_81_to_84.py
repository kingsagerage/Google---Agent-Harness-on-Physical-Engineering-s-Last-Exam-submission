"""Unit tests for Theorems 81–84 (Mathematical Laws of Physical-Engineering Agents)."""

from __future__ import annotations

import math
import unittest

from ple_coder.sleep.theory_metrics import (
    cross_channel_provenance_complexity,
    multiplicative_feasibility_collapse,
    renewal_horizon_synthesis_cliff,
    turn0_context_dilution_tax,
)


class TestSurprisingLawsTheorems81To84(unittest.TestCase):
    def test_theorem_81_exponential_feasibility_collapse_and_dominance(self) -> None:
        res = multiplicative_feasibility_collapse(
            k_hard=23, eps_check=0.15, citation_grounding=1.0, econ_opt=0.9555
        )
        self.assertLessEqual(res["p_feasible"], res["exp_upper_bound"] + 1e-12)
        self.assertAlmostEqual(res["p_feasible"], 0.85 ** 23, places=6)
        # Verification must dominate marginal O' optimization by >40x on K=23 checks
        self.assertGreater(res["verification_vs_opt_ratio"], 40.0)
        # Artifact integrity failure zeroes everything
        broken = multiplicative_feasibility_collapse(
            k_hard=23, eps_check=0.0, citation_grounding=1.0, econ_opt=1.0, artifact_integrity=False
        )
        self.assertEqual(broken["expected_score"], 0.0)
        self.assertEqual(broken["dS_dO"], 0.0)

    def test_theorem_82_turn0_context_dilution_and_token_tax(self) -> None:
        res = turn0_context_dilution_tax(
            n_task_tokens=2000,
            l_hist=50,
            l_flat=3800,
            turns=160,
            logit_margin=4.0,
            q_queries=3,
            compaction_window=8,
            l_query=350,
        )
        self.assertGreater(res["snr_degradation_factor"], 2.5)
        self.assertAlmostEqual(res["cumulative_token_tax"], 600_000.0, places=1)
        self.assertEqual(res["progressive_dominates"], 1.0)
        self.assertGreater(res["progressive_efficiency_ratio"], 70.0)

    def test_theorem_83_renewal_horizon_synthesis_cliff_sharpening(self) -> None:
        # Sub-critical budgets (10, 30, 60) have near-zero expected score; super-critical (160) saturates
        low = renewal_horizon_synthesis_cliff(budget=60.0, mu_crit=105.0, sigma_crit=18.0, s_star=0.661)
        mid = renewal_horizon_synthesis_cliff(budget=105.0, mu_crit=105.0, sigma_crit=18.0, s_star=0.661)
        high = renewal_horizon_synthesis_cliff(budget=160.0, mu_crit=105.0, sigma_crit=18.0, s_star=0.661)
        self.assertLess(low["completion_prob"], 0.01)
        self.assertAlmostEqual(mid["completion_prob"], 0.5, places=6)
        self.assertGreater(high["completion_prob"], 0.995)
        self.assertGreater(high["expected_score"], 0.65)
        # Transition width scales as 1/sqrt(m)
        w_small_m = renewal_horizon_synthesis_cliff(100.0, mu_crit=40.0, sigma_crit=math.sqrt(4.0) * 5.0)["rel_width_10_90"]
        w_large_m = renewal_horizon_synthesis_cliff(100.0, mu_crit=160.0, sigma_crit=math.sqrt(16.0) * 5.0)["rel_width_10_90"]
        self.assertAlmostEqual(w_small_m / w_large_m, 2.0, places=6)

    def test_theorem_84_cross_channel_provenance_complexity(self) -> None:
        res = cross_channel_provenance_complexity(
            num_files=2400, hop_depth=3, avg_entity_degree=6.0, turn_budget=160
        )
        self.assertGreater(res["speedup_factor"], 1e8)
        self.assertGreater(res["override_miss_prob_lb"], 0.93)


if __name__ == "__main__":
    unittest.main()
