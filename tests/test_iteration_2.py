"""Unit and empirical regression tests verifying Iteration 2 Theorems 7, 8, and 9."""

from __future__ import annotations

import unittest
from pathlib import Path

from experiments.iteration_2_validation import (
    run_experiment_2a_ps_hucb_contextual,
    run_experiment_2b_macro_composition,
    run_experiment_2c_prereq_closure,
)
from ple_coder.tree.composition import resolve_prerequisite_closure
from ple_coder.tree.registry import SkillTreeRegistry
from ple_coder.tree.schema import SkillNode, SkillTree

TREE_PATH = Path(__file__).resolve().parent.parent / "ple_coder" / "leaves" / "tree.json"


class TestIteration2TheoremsAndExperiments(unittest.TestCase):
    def test_theorem7_ps_hucb_jumpstart_and_adversarial_recovery_p7(self) -> None:
        res = run_experiment_2a_ps_hucb_contextual(horizon=4000, n_seeds=3)
        # Calibrated prior delivers near-zero regret vs. cold-start H-UCB
        self.assertGreater(res["calibrated_speedup_vs_cold"], 10.0)
        # Adversarial prior causes linear regret for greedy LLM, while clamped PS-HUCB recovers
        # within < 1.35x of cold-start H-UCB and > 3x lower regret than greedy prior
        self.assertGreater(res["adversarial_recovery_ratio"], 3.0)
        self.assertLess(res["adversarial_ps_hucb_regret"], 1.35 * res["cold_hucb_regret"])
        self.assertLess(res["adversarial_ps_hucb_regret"], res["theorem7_upper_bound"])

    def test_theorem8_macro_composition_and_chain_mining_p8(self) -> None:
        res = run_experiment_2b_macro_composition(n_trials=15_000)
        rows = res["chain_rows"]
        for row in rows:  # type: ignore[union-attr]
            self.assertAlmostEqual(row["empirical_ratio"], row["analytic_ratio"], delta=0.05)
        self.assertTrue(res["frequent_chain_compiled"])
        self.assertFalse(res["rare_chain_compiled"])
        self.assertTrue(res["real_macro_ok"])
        self.assertTrue(res["real_macro_gate_passed"])
        self.assertTrue(res["real_macro_bad_contract_error"])
        self.assertEqual(
            res["mined_top_chain"],
            ("shared.unit_converter", "domains.electrical.voltage_drop", "verify.safety_gate_checker"),
        )

    def test_theorem9_prereq_closure_savings_and_cycle_detection_p9(self) -> None:
        rows = run_experiment_2c_prereq_closure(depth=4, b=3, eps_hop=0.04, n_trials=15_000)
        for row in rows:
            self.assertEqual(row["observed_token_savings"], row["analytic_token_savings"])
            self.assertAlmostEqual(row["empirical_routing_gain"], row["analytic_routing_gain"], delta=0.08)

        # Seeded registry auto-mounts prerequisite closure on leaf inspection
        reg = SkillTreeRegistry.from_file(TREE_PATH)
        view, _ = reg.inspect_node("domains.electrical.voltage_drop")
        self.assertEqual(view["prerequisite_closure"], ["shared.unit_converter"])
        self.assertEqual(len(view["mounted_prerequisites"]), 1)

        # Cycle detection raises ValueError
        cyclic = SkillTree(
            root_id="root",
            nodes={
                "root": SkillNode("root", "branch", "R", "R", None, children=["a", "b"]),
                "a": SkillNode("a", "leaf", "A", "A", "root", callable_path="x:y", prerequisites=["b"]),
                "b": SkillNode("b", "leaf", "B", "B", "root", callable_path="x:y", prerequisites=["a"]),
            },
        )
        with self.assertRaises(ValueError):
            resolve_prerequisite_closure(cyclic, "a")


if __name__ == "__main__":
    unittest.main()
