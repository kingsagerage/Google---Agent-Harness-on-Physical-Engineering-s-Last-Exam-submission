import unittest

from ple_coder.sleep.theory_metrics import (
    das_dts_stall_and_wallclock_safety_bound,
    egs_branch_extension_invariance,
    flexible_reasoning_dispatch_pareto_bound,
)


class TestFervoDispatchEgsTheorems104To106(unittest.TestCase):
    def test_theorem_104_flexible_dispatch_cost_and_kv_synergy(self) -> None:
        res = flexible_reasoning_dispatch_pareto_bound()
        self.assertGreater(res["output_token_reduction_frac"], 0.55)
        self.assertGreater(res["total_cost_reduction_frac"], 0.40)
        self.assertLess(res["episode_cost_flex_usd"], res["episode_cost_const_high_usd"])
        # Strict synergy: KV caching amplifies fractional cost reduction from Flexible Dispatch
        self.assertGreater(res["kv_cache_synergy_gain"], 0.10)

    def test_theorem_105_das_dts_stall_cap_and_wallclock_guard(self) -> None:
        res = das_dts_stall_and_wallclock_safety_bound(
            max_steps=90,
            timeout_sec=21600.0,
            mean_step_sec_heavy=320.0,
        )
        self.assertEqual(res["wall_guard_prevents_timeout"], 1.0)
        self.assertGreater(res["stall_cost_reduction_factor"], 5.0)
        self.assertEqual(res["wall_reserve_sec"], 900.0)

    def test_theorem_106_bounded_branching_invariance(self) -> None:
        res = egs_branch_extension_invariance()
        self.assertEqual(res["preserves_b_max_5"], 1.0)
        self.assertEqual(res["b_max_after"], 5.0)
        self.assertEqual(res["total_leaves_after"], 33.0)


if __name__ == "__main__":
    unittest.main()
