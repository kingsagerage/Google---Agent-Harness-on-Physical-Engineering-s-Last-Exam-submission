"""Unit and empirical regression tests verifying Iteration 4 Theorems 13 & 14, leaves, and DevSuiteRunner."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from experiments.iteration_4_validation import (
    run_experiment_4a_modality_compression_and_leverage,
    run_experiment_4b_entropy_tree_alignment,
    run_experiment_4c_four_discipline_dev_suite,
)
from ple_coder.harness.llm_client import GeminiLLMClient, parse_action_json
from ple_coder.tree.registry import SkillTreeRegistry

TREE_PATH = Path(__file__).resolve().parent.parent / "ple_coder" / "leaves" / "tree.json"


class TestIteration4ModalitiesAndFourDisciplines(unittest.TestCase):
    def test_tree_covers_all_four_disciplines_within_b_max(self) -> None:
        reg = SkillTreeRegistry.from_file(TREE_PATH)
        self.assertGreaterEqual(len(reg.tree.leaves()), 10)
        self.assertLessEqual(reg.tree.max_branching_factor(), 5)
        self.assertTrue(
            {"domains.mechanical", "domains.electrical", "domains.civil", "domains.structural"}.issubset(
                set(reg.tree.get("domains").children)
            )
        )

    def test_theorem13_modality_compression_and_leverage_p13(self) -> None:
        res = run_experiment_4a_modality_compression_and_leverage(n_trials=12_000)
        self.assertGreater(res["csv_compression_ratio"], 5.0)
        self.assertGreater(res["dxf_compression_ratio"], 5.0)
        self.assertEqual(res["dxf_clash_detected"], 1.0)
        self.assertGreaterEqual(res["spec_constraints_extracted"], 4.0)
        self.assertAlmostEqual(
            res["empirical_extraction_leverage"], res["analytic_extraction_leverage"], delta=0.06
        )

    def test_theorem14_entropy_tree_alignment_p14(self) -> None:
        res = run_experiment_4b_entropy_tree_alignment()
        self.assertGreaterEqual(
            res["actual_tree_expected_tokens"], res["shannon_kraft_lower_bound_tokens"]
        )
        self.assertLess(res["gap_above_shannon_in_hops"], 1.5)
        self.assertGreater(res["savings_vs_inverted_pct"], 25.0)

    def test_mechanical_civil_and_csv_contract_guards(self) -> None:
        reg = SkillTreeRegistry.from_file(TREE_PATH)

        # Mechanical HVAC duct check
        mech = reg.run_leaf(
            "domains.mechanical.duct_pressure_drop",
            {
                "shape": "circular",
                "flow_m3_s": 0.5,
                "length_m": 20.0,
                "diameter_m": 0.35,
            },
        )
        self.assertTrue(mech.ok)
        self.assertTrue(mech.output["all_checks_passed"])

        # Civil Manning pipe flow check
        civil = reg.run_leaf(
            "domains.civil.manning_pipe_flow",
            {
                "diameter_m": 0.45,
                "slope": 0.005,
                "manning_n": 0.013,
                "design_flow_m3_s": 0.15,
            },
        )
        self.assertTrue(civil.ok)
        self.assertTrue(civil.output["all_checks_passed"])

        # CSV auditor strict ContractError on non-numeric cell
        with tempfile.TemporaryDirectory() as tmp:
            bad_csv = Path(tmp) / "bad.csv"
            bad_csv.write_text("id,amps\n1,12.5\n2,TBD\n", encoding="utf-8")
            bad = reg.run_leaf(
                "shared.csv_schedule_auditor",
                {"file_path": str(bad_csv), "numeric_columns": ["amps"], "strict": True},
            )
            self.assertFalse(bad.ok)
            self.assertTrue(bad.contract_error)

    def test_gemini_client_request_builder_and_fence_parser(self) -> None:
        act = parse_action_json('```json\n{"thought": "inspect", "action": "tree_inspect", "args": {"node_id": "root"}}\n```')
        self.assertEqual(act.action, "tree_inspect")
        self.assertEqual(act.args["node_id"], "root")

        client = GeminiLLMClient(api_key="dummy-key", model="google-cloud/gemini-2.5-pro")
        self.assertEqual(client.model, "gemini-2.5-pro")
        body = client._build_request_body(
            [{"role": "system", "content": "sys"}, {"role": "user", "content": "hi"}]
        )
        self.assertIn("systemInstruction", body)
        self.assertEqual(body["contents"][0]["role"], "user")

    def test_four_discipline_dev_suite_runner_p15(self) -> None:
        res = run_experiment_4c_four_discipline_dev_suite()
        self.assertEqual(res["tasks_total"], 4)
        self.assertEqual(res["safety_pass_rate"], 1.0)
        self.assertGreaterEqual(res["mean_reward"], 0.85)
        self.assertEqual(
            set(res["by_discipline"].keys()),  # type: ignore[union-attr]
            {"civil", "electrical", "mechanical", "structural"},
        )
        self.assertGreaterEqual(res["sleep_updated_nodes"], 8)


if __name__ == "__main__":
    unittest.main()
