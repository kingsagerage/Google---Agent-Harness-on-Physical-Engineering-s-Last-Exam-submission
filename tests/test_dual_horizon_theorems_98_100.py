"""Unit tests for Theorems 98-100: Stratified Anti-Satisficing Coverage, Prefix-Factored Dossiers & Dual-Horizon Sandwich."""
from __future__ import annotations

import unittest

from ple_coder.sleep.theory_metrics import (
    dual_horizon_sandwich_optimality,
    prefix_factored_dossier_compression,
    stratified_coverage_anti_satisficing_bound,
)


class TestTheorems98To100(unittest.TestCase):
    def test_theorem98_stratified_coverage_and_budget_safety(self) -> None:
        m = stratified_coverage_anti_satisficing_bound(
            total_strata_d=7,
            critical_strata_k=4,
            premature_d=3,
            theta_cov=0.65,
            remaining_steps=60,
            reserve_steps=20,
        )
        # At d=3 < k=4, unstratified P_all is strictly 0.0; lifting to d_min=5 yields 1/7 > 0!
        self.assertEqual(m["gate_fires"], 1.0)
        self.assertEqual(int(m["d_min_target"]), 5)
        self.assertEqual(m["p_all_before"], 0.0)
        self.assertAlmostEqual(m["p_all_after"], 1.0 / 7.0, places=6)
        self.assertEqual(m["added_timeout_risk"], 0.0)

        # When inside reserve horizon (remaining <= reserve), gate MUST NOT fire!
        m_late = stratified_coverage_anti_satisficing_bound(
            total_strata_d=7,
            critical_strata_k=4,
            premature_d=3,
            theta_cov=0.65,
            remaining_steps=15,
            reserve_steps=20,
        )
        self.assertEqual(m_late["gate_fires"], 0.0)

    def test_theorem99_prefix_factored_dossier_compression(self) -> None:
        c = prefix_factored_dossier_compression(
            num_files_m=56,
            num_dirs_d=8,
            avg_dir_len=34.0,
            avg_name_len=30.0,
            json_key_overhead=26.0,
            horizon_t=80,
        )
        self.assertGreater(c["compression_ratio"], 2.0)
        self.assertGreater(c["char_reduction_pct"], 50.0)
        self.assertGreater(c["cumulative_tokens_saved"], 50_000.0)

    def test_theorem100_dual_horizon_sandwich_strict_dominance(self) -> None:
        d = dual_horizon_sandwich_optimality(
            q_early=0.35,
            q_late=0.30,
            s_low_cov=0.08,
            s_high_cov=0.42,
            s_bats_recovery=0.35,
            s_mid=0.48,
        )
        self.assertEqual(d["strict_dominance"], 1.0)
        self.assertGreater(d["expected_score_dual_sandwich"], d["expected_score_bats_only"])
        self.assertGreater(d["expected_score_dual_sandwich"], d["expected_score_cov_only"])
        self.assertGreater(d["expected_score_dual_sandwich"], d["expected_score_blind"])
        self.assertGreater(d["gain_over_best_single_sided"], 0.10)


if __name__ == "__main__":
    unittest.main()
