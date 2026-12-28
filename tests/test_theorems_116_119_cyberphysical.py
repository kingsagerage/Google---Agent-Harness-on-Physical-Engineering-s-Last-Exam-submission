"""Integration & Cyber-Physical Control Tests for Theorems 116-119 (AI Harness + Data Center Duality)."""

from __future__ import annotations

import unittest
from pathlib import Path

from ple_coder.harness.flexible_dispatch import TrajectoryTelemetryMonitor, select_reasoning_effort
from ple_coder.harness.lyapunov_controller import (
    LyapunovEffortController,
    StochasticBarrierCertificate,
    compute_voi_stop_signal,
)
from ple_coder.tree.registry import SkillTreeRegistry

TREE_PATH = Path(__file__).resolve().parents[1] / "ple_coder" / "leaves" / "tree.json"


class TestCyberPhysicalDualityTheorems116To119(unittest.TestCase):
    def test_balanced_35_leaf_tree_preserves_b_max_5(self) -> None:
        reg = SkillTreeRegistry.from_file(TREE_PATH)
        leaves = reg.tree.leaves()
        self.assertEqual(len(leaves), 35)
        self.assertLessEqual(reg.tree.max_branching_factor(), 5)
        ed = reg.tree.get("domains.energy_datacenter")
        self.assertEqual(len(ed.children), 5)

    def test_lyapunov_effort_controller_shadow_price_and_backlog_surge(self) -> None:
        ctrl = LyapunovEffortController(v_param=12.0, gamma=25.0, target_turn_usd=0.02)
        # Routine discovery turn -> low reasoning
        e_read = ctrl.select_effort(step_idx=5, budget_phase="explore", action_context="read_file", last_ok=True)
        self.assertEqual(e_read, "low")
        # Overspending raises budget deficit Z_t and shadow price lambda_t > 0
        for _ in range(6):
            ctrl.update(effort_used="high", turn_usd=0.08, arrivals_a=0.0, cleared_mu=0.5)
        self.assertGreater(ctrl.shadow_price(), 0.5)
        # Under heavy budget pressure with 0 obligation backlog, controller sheds high -> medium/low
        e_tight = ctrl.select_effort(step_idx=12, budget_phase="explore", action_context="run_command", last_ok=True)
        self.assertIn(e_tight, ("low", "medium"))
        # When an audit/verification backlog surge arrives (Q_t spikes), controller MUST surge to 'high'!
        for _ in range(4):
            ctrl.update(effort_used="medium", turn_usd=0.02, arrivals_a=2.5, cleared_mu=0.2)
        e_surge = ctrl.select_effort(step_idx=17, budget_phase="explore", action_context="run_command", last_ok=True)
        self.assertEqual(e_surge, "high")

        # Wired end-to-end through TrajectoryTelemetryMonitor + select_reasoning_effort
        mon = TrajectoryTelemetryMonitor(model="gemini-4-argon", timeout_sec=3600.0)
        mon.record_usage({"input_tokens": 20000, "cache_read_tokens": 15000, "output_tokens": 3000})
        mon.record_step_outcome("finish", "output/submission.zip", ok=False, effort_used="medium", finish_blocked=True)
        e_rep = select_reasoning_effort(
            step_idx=20,
            budget_phase="explore",
            last_action="finish",
            last_ok=False,
            last_finish_blocked=True,
            lyapunov_controller=mon.lyapunov,
        )
        self.assertEqual(e_rep, "high")
        suf = mon.compact_suffix(e_rep)
        self.assertIn("lam", suf)
        self.assertIn("q_backlog", suf)
        self.assertGreater(suf["q_backlog"], 0.0)

    def test_stochastic_barrier_certificate_and_voi_stopping(self) -> None:
        cbf = StochasticBarrierCertificate()
        safe = cbf.evaluate_margin(
            turns_remaining=55, max_steps=90, reserve_turns=14,
            wall_remaining_sec=12000, timeout_sec=21600, wall_reserve_sec=900,
            register_precision=0.85,
        )
        self.assertEqual(safe["safe_invariant"], 1.0)
        self.assertLess(safe["ville_breach_ub"], 0.5)

        unsafe = cbf.evaluate_margin(
            turns_remaining=10, max_steps=90, reserve_turns=14,
            wall_remaining_sec=500, timeout_sec=21600, wall_reserve_sec=900,
            register_precision=0.55,
        )
        self.assertEqual(unsafe["safe_invariant"], 0.0)
        self.assertEqual(unsafe["ville_breach_ub"], 1.0)

        voi_go = compute_voi_stop_signal(
            expected_h_gain=0.35, expected_cred_gain=0.10, o_prime_est=0.85,
            action_cost_usd=0.03, shadow_lambda=1.5,
        )
        self.assertEqual(voi_go["continue_optimal"], 1.0)

        voi_stop = compute_voi_stop_signal(
            expected_h_gain=0.01, expected_cred_gain=0.0, o_prime_est=0.50,
            action_cost_usd=0.08, shadow_lambda=3.0,
        )
        self.assertEqual(voi_stop["continue_optimal"], 0.0)

    def test_leaf_coupled_pue_wue_pareto_execution(self) -> None:
        reg = SkillTreeRegistry.from_file(TREE_PATH)
        res = reg.run_leaf(
            "domains.energy_datacenter.coupled_pue_wue_pareto",
            {
                "it_load_mw": 50.0,
                "interior_loss_frac": 0.045,
                "exterior_loss_frac": 0.025,
                "cop_dry": 3.6,
                "delta_cop_evap": 1.6,
                "delta_cop_geo_utes": 1.4,
                "aux_power_per_mw_rej": 0.045,
                "evap_fraction": 0.50,
                "cycles_of_concentration": 4.5,
                "water_shadow_price": 0.12,
            },
        )
        self.assertTrue(res.ok, res.error)
        out = res.output
        self.assertTrue(out["all_checks_passed"])
        self.assertTrue(out["spectral_stable"])
        self.assertTrue(out["energy_conserved"])
        self.assertTrue(out["geo_dominates_dry"])
        self.assertGreater(out["cascade_pue_underestimation"], 0.02)
        self.assertGreater(out["unbudgeted_facility_mw"], 1.5)
        self.assertEqual(out["geo_cold_utes_wue"], 0.0)
        self.assertLess(out["geo_cold_utes_pue"], out["pue_coupled_exact"] + 0.05)
        self.assertEqual(len(out["pareto_frontier_sample"]), 5)

    def test_leaf_lyapunov_dc_dispatch_24h_microgrid_with_cbf_invariance(self) -> None:
        reg = SkillTreeRegistry.from_file(TREE_PATH)
        # 24-hour hyperscale AI data-center load + midday solar + hot desert afternoon + peak tariff
        it_load = [42, 41, 40, 40, 41, 43, 46, 50, 54, 58, 60, 62, 63, 64, 65, 64, 62, 58, 55, 52, 49, 47, 45, 43]
        solar = [0, 0, 0, 0, 0, 2, 10, 22, 34, 44, 50, 54, 55, 52, 46, 36, 24, 12, 3, 0, 0, 0, 0, 0]
        prices = [55, 52, 50, 48, 50, 58, 72, 85, 95, 90, 88, 92, 110, 145, 180, 195, 210, 185, 140, 115, 95, 80, 68, 60]
        amb_c = [21, 20, 19, 19, 20, 22, 25, 29, 33, 36, 39, 41, 43, 44, 45, 44, 42, 39, 35, 32, 29, 27, 25, 23]

        res = reg.run_leaf(
            "domains.energy_datacenter.lyapunov_dc_dispatch",
            {
                "it_load_profile_mw": it_load,
                "renewable_profile_mw": solar,
                "grid_price_usd_mwh": prices,
                "ambient_temp_c": amb_c,
                "egs_min_mw": 12.0,
                "egs_max_mw": 40.0,
                "bess_energy_mwh": 100.0,
                "cold_utes_energy_mwh_th": 200.0,
                "t_ashrae_max_c": 27.0,
                "lyapunov_v": 18.0,
            },
        )
        self.assertTrue(res.ok, res.error)
        out = res.output
        self.assertTrue(out["all_checks_passed"])
        self.assertTrue(out["ashrae_cbf_invariant_held"])
        self.assertTrue(out["energy_conserved"])
        self.assertLessEqual(out["max_hall_temp_c"], 27.0)
        self.assertGreaterEqual(out["min_cbf_thermal_margin_c"], 0.0)
        self.assertGreater(out["cfe_24x7_fraction"], 0.70)
        self.assertGreater(out["total_cold_utes_thermal_mwh"], 50.0)
        self.assertLess(out["ville_thermal_breach_ub"], 1e-4)


if __name__ == "__main__":
    unittest.main()
