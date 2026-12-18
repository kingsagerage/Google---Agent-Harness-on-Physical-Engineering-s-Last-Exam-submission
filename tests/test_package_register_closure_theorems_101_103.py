import unittest

from ple_coder.sleep.theory_metrics import (
    package_parse_closure_bound,
    register_forfeit_asymmetry_bound,
    three_gate_multiplicative_closure_dominance,
)


class TestPackageRegisterClosureTheorems101To103(unittest.TestCase):
    def test_theorem_101_register_forfeit_asymmetry_and_quarantine(self) -> None:
        res = register_forfeit_asymmetry_bound(
            p_phys=0.321,
            q_before=0.148,
            q_after=0.85,
            mean_clauses_per_family=1.5,
            total_hard_reqs=27,
        )
        self.assertGreater(res["credit_forfeit_fraction_before"], 0.90)
        self.assertLess(res["credit_forfeit_fraction_after"], 0.25)
        self.assertGreater(res["zero_physics_change_multiplier"], 13.0)
        self.assertGreater(res["p_cred_after"], res["p_cred_before"])
        self.assertGreater(res["h_unlock_prob_after"], res["h_unlock_prob_before"])

        # Superseded authority contamination zeroes out credited compliance
        contam = register_forfeit_asymmetry_bound(
            p_phys=0.50,
            q_before=0.90,
            q_after=0.90,
            superseded_contaminated_before=True,
            superseded_contaminated_after=False,
        )
        self.assertEqual(contam["p_cred_before"], 0.0)
        self.assertGreater(contam["p_cred_after"], 0.35)

    def test_theorem_102_package_parse_closure_bound(self) -> None:
        res = package_parse_closure_bound(
            num_artifacts_m=4,
            per_artifact_defect_delta=0.096,
            audit_fn_rate_eta=0.02,
            repair_prob_rho=0.85,
            repair_rounds_r=2,
            cond_score_given_valid=0.40,
        )
        self.assertAlmostEqual(res["p_valid_naive"], (1.0 - 0.096) ** 4, places=6)
        self.assertGreater(res["p_valid_audited"], 0.98)
        self.assertGreater(res["validity_gain"], 0.30)
        self.assertGreater(res["expected_score_lift"], 0.12)
        self.assertEqual(res["clean_package_llm_cost"], 0.0)

    def test_theorem_103_three_gate_multiplicative_dominance(self) -> None:
        res = three_gate_multiplicative_closure_dominance()
        self.assertEqual(res["strict_7axis_pareto_dominance"], 1.0)
        self.assertEqual(res["added_timeout_risk"], 0.0)
        self.assertGreater(res["expected_score_three_gate"], res["expected_score_gate1_only"])
        self.assertGreater(res["expected_score_three_gate"], res["expected_score_gate2_only"])
        self.assertGreater(res["expected_score_three_gate"], res["expected_score_gate3_only"])
        self.assertGreater(res["expected_score_three_gate"], res["expected_score_blind"])


if __name__ == "__main__":
    unittest.main()
