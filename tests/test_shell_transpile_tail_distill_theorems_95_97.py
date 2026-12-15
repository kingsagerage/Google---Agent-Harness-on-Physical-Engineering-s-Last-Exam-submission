"""Unit tests for Theorems 95-97: Shell-Quote Transpilation, Heavy-Tail Pareto Distillation & 6-Axis Pareto Dominance."""
from __future__ import annotations

import unittest

from ple_coder.sleep.theory_metrics import (
    evaluate_6axis_pareto_dominance,
    pareto_observation_distillation_bound,
    shell_transpilation_retry_savings,
)


class TestTheorems95To97(unittest.TestCase):
    def test_theorem95_shell_transpilation_retry_and_cliff_savings(self) -> None:
        m = shell_transpilation_retry_savings(
            n_py_ops=20,
            p_quote=0.145,
            p_import_probe=0.035,
            mean_turn_tokens=22000.0,
            mean_turn_sec=7.5,
        )
        expected_w = 20.0 * (0.18 / 0.82)
        self.assertAlmostEqual(m["expected_wasted_turns_eliminated"], expected_w, places=6)
        self.assertGreater(m["expected_prompt_tokens_saved"], 90_000.0)
        self.assertGreater(m["expected_latency_sec_saved"], 30.0)
        self.assertGreater(m["completion_prob_after"], m["completion_prob_before"])
        self.assertGreater(m["expected_score_lift"], 0.0)

    def test_theorem96_pareto_tail_compression_and_traceback_recall(self) -> None:
        ob = pareto_observation_distillation_bound(
            x_min_bytes=3000.0,
            pareto_alpha=1.08,
            cap_bytes=16000.0,
            raw_max_bytes=92000.0,
            tail_fraction=0.35,
            traceback_bytes=1200.0,
        )
        self.assertLess(ob["mean_bytes_distilled"], ob["mean_bytes_raw_capped92k"])
        self.assertGreater(ob["mean_byte_reduction_pct"], 25.0)
        self.assertLess(ob["p95_bytes_distilled"], ob["p95_bytes_raw"])
        self.assertGreater(ob["p95_spike_reduction_pct"], 60.0)
        # Head-only slicing loses tail tracebacks whenever L > C; Head+Tail+Salience guarantees 1.0!
        self.assertAlmostEqual(ob["tail_traceback_recall_distilled"], 1.0, places=9)
        self.assertLess(ob["tail_traceback_recall_head_only"], 1.0)

    def test_theorem97_metadata_recall_and_6axis_pareto_dominance(self) -> None:
        p6 = evaluate_6axis_pareto_dominance(
            total_files_m=35,
            inspected_files_m=10,
            critical_meta_files_k=2,
            meta_weight_frac=0.306,
            p_reason=0.70,
        )
        # Unguided probability of hitting both critical metadata files in 10 of 35 reads is only 7.56%!
        self.assertLess(p6["unguided_meta_discovery_prob"], 0.08)
        self.assertGreater(p6["indexed_meta_discovery_prob"], 0.90)
        self.assertGreater(p6["expected_meta_score_gain"], 0.18)
        self.assertLess(p6["exec_fail_rate_opt"], p6["exec_fail_rate_base"])
        self.assertEqual(p6["strict_6axis_pareto_dominance"], 1.0)


if __name__ == "__main__":
    unittest.main()
