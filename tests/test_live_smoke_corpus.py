"""End-to-end regression test for the 30-task, 6-domain real-standards engineering smoke test."""

from __future__ import annotations

import unittest

from experiments.live_smoke_test import run_simulated_two_round_smoke_test


class TestRealStandardsSmokeCorpus(unittest.TestCase):
    def test_30_task_6_domain_wake_sleep_wake_smoke_test(self) -> None:
        res = run_simulated_two_round_smoke_test()
        self.assertEqual(res["tasks_total"], 30)
        # Round 0 exhibits realistic cold-start failures across the 4 PLE disciplines
        self.assertLess(res["round0_safety_pass_rate"], 0.85)
        # Sleep distills guardrails AND mines both OOD crystallized leaves (Terzaghi & Thermal)
        self.assertGreaterEqual(res["sleep_guardrails_injected"], 4)
        self.assertGreaterEqual(len(res["sleep_ood_abstractions_mined"]), 2)
        self.assertGreaterEqual(len(res["sleep_top_chains"]), 1)
        # Round 1 with evolved tree achieves 100% safety-gate pass across all 30 tasks & higher G_30!
        self.assertEqual(res["round1_safety_pass_rate"], 1.0)
        self.assertGreater(res["round1_mean_reward"], res["round0_mean_reward"] + 0.20)
        self.assertGreater(res["round1_g_score"], res["round0_g_score"] + 0.20)


if __name__ == "__main__":
    unittest.main()
