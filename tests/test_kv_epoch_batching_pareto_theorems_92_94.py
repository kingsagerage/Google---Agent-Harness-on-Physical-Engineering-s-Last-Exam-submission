"""Unit tests for Theorems 92-94: Optimal KV-Cache Compaction Epoch, Batching Cliff-Shift & 5-Axis Pareto Dominance."""
from __future__ import annotations

import math
import unittest

from ple_coder.sleep.theory_metrics import (
    batching_cliff_and_reread_savings,
    evaluate_pareto_harness_dominance,
    optimal_kv_compaction_epoch,
)


class TestTheorems92To94(unittest.TestCase):
    def test_theorem92_exact_eoq_epoch_and_scale_invariance(self) -> None:
        m1 = optimal_kv_compaction_epoch(w_min=8, cache_discount_gamma=0.10, write_multiplier=1.0, delta_l=1500.0)
        m2 = optimal_kv_compaction_epoch(w_min=8, cache_discount_gamma=0.10, write_multiplier=1.0, delta_l=9000.0)
        # E* = sqrt(2 * 0.90 * 8 / 0.10) = 12.0 exactly and is scale-invariant in delta_l!
        self.assertAlmostEqual(m1["e_star_continuous"], 12.0, places=6)
        self.assertEqual(int(m1["e_star_int"]), 12)
        self.assertAlmostEqual(m1["e_star_continuous"], m2["e_star_continuous"], places=9)
        # Cost reduction >= 6x on epoch-dependent cost and episode cache hit jumps sharply!
        self.assertGreater(m1["epoch_cost_reduction_factor"], 6.0)
        self.assertGreater(m1["episode_cache_hit_optimal"], 0.85)
        self.assertLess(m1["episode_cache_hit_sliding"], 0.65)
        self.assertGreater(m1["uncached_reduction_pct"], 70.0)
        self.assertGreater(m1["episode_billed_savings_pct"], 50.0)
        # Simultaneously expands verbatim working memory from 8 -> 13.5 turns!
        self.assertAlmostEqual(m1["mean_verbatim_memory_optimal"], 13.5, places=6)

    def test_theorem92_explicit_cache_write_surcharge(self) -> None:
        # Anthropic 1.25x cache-write surcharge -> alpha_miss = 1.15 -> E* = sqrt(184) ~ 13.56 -> 14
        m = optimal_kv_compaction_epoch(w_min=8, cache_discount_gamma=0.10, write_multiplier=1.25)
        self.assertAlmostEqual(m["e_star_continuous"], math.sqrt(184.0), places=6)
        self.assertEqual(int(m["e_star_int"]), 14)

    def test_theorem93_batching_cliff_shift_and_reread_savings(self) -> None:
        b = batching_cliff_and_reread_savings(
            mu_gather=40.0,
            mu_synth=15.0,
            lambda_shape=220.0,
            budget_b=60.0,
            batch_factor_k=2.0,
            dup_reads_n=6,
            doc_tokens=4000.0,
            ptr_tokens=80.0,
        )
        self.assertAlmostEqual(b["cliff_shift_turns"], 20.0, places=6)
        self.assertGreater(b["completion_prob_batch"], b["completion_prob_seq"])
        self.assertGreater(b["expected_score_batch"], b["expected_score_seq"])
        self.assertAlmostEqual(b["reread_dedup_token_savings"], 6 * 3920.0, places=4)

    def test_theorem94_strict_5axis_pareto_dominance(self) -> None:
        p = evaluate_pareto_harness_dominance(
            w_min=8,
            cache_discount_gamma=0.10,
            mu_gather=40.0,
            mu_synth=15.0,
            budget_b=60.0,
            batch_factor_k=2.0,
        )
        self.assertEqual(p["strict_5axis_pareto_dominance"], 1.0)
        self.assertGreater(p["billed_cost_reduction_pct"], 65.0)
        self.assertGreater(p["latency_reduction_pct"], 35.0)
        self.assertLess(p["thrash_rate_opt"], p["thrash_rate_slide"])
        self.assertLess(p["timeout_risk_opt"], p["timeout_risk_slide"])
        self.assertGreaterEqual(p["score_opt"], p["score_slide"])


if __name__ == "__main__":
    unittest.main()
