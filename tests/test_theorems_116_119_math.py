"""Rigorous Mathematical & Monte Carlo Tests for Theorems 116-119 (Cyber-Physical Duality)."""

from __future__ import annotations

import math
import random
import unittest

import numpy as np

from ple_coder.sleep.theory_metrics import (
    lyapunov_drift_plus_penalty_bounds,
    rate_distortion_voi_stopping_metrics,
    spectral_datacenter_coupled_pue_wue,
    stochastic_cbf_ville_safety_bound,
)


class TestTheorems116To119Math(unittest.TestCase):
    def test_theorem_116_lyapunov_o_1_over_v_and_o_v_tradeoff(self) -> None:
        r_small_v = lyapunov_drift_plus_penalty_bounds(v_param=10.0)
        r_large_v = lyapunov_drift_plus_penalty_bounds(v_param=100.0)
        # Exact 10x reduction in O(1/V) penalty gap when V grows 10x
        self.assertAlmostEqual(
            r_small_v["penalty_suboptimality_ub"] / r_large_v["penalty_suboptimality_ub"],
            10.0,
            places=8,
        )
        # Queue bound increases linearly in V while remaining strictly finite under Slater eps > 0
        self.assertGreater(r_large_v["time_avg_queue_ub"], r_small_v["time_avg_queue_ub"])
        self.assertGreater(r_small_v["drift_constant_b0"], 0.0)

    def test_theorem_117_ville_supermartingale_vs_monte_carlo(self) -> None:
        h0, mu, sigma, horizon = 2.5, 0.30, 0.90, 120
        res = stochastic_cbf_ville_safety_bound(h0_margin=h0, mu_cbf_drift=mu, noise_sigma=sigma, horizon_t=horizon)
        # Active CBF drift exponentially outperforms zero-drift diffusion over long horizons
        self.assertLess(res["time_uniform_breach_ub"], 0.20)
        self.assertGreater(res["zero_drift_horizon_breach_ub"], 0.90)
        self.assertGreater(res["risk_reduction_ratio"], 5.0)

        # 5,000-trial Gaussian random-walk verification: empirical exit rate MUST stay <= Ville bound!
        rng = random.Random(2026)
        trials = 5000
        breaches = 0
        for _ in range(trials):
            h = h0
            for _t in range(horizon):
                h += mu + rng.gauss(0.0, sigma)
                if h < 0.0:
                    breaches += 1
                    break
        emp_rate = breaches / float(trials)
        self.assertLessEqual(emp_rate, res["time_uniform_breach_ub"] + 0.01)

    def test_theorem_118_neumann_matrix_inversion_and_cold_utes_dominance(self) -> None:
        it_mw = 50.0
        a_in, a_out, cop_dry, d_evap, d_geo, g_aux, f_evap, coc = 0.045, 0.025, 3.6, 1.6, 1.4, 0.045, 0.50, 4.5
        res = spectral_datacenter_coupled_pue_wue(
            it_load_mw=it_mw,
            alpha_in=a_in,
            alpha_out=a_out,
            cop_dry=cop_dry,
            delta_cop_evap=d_evap,
            delta_cop_geo_utes=d_geo,
            gamma_aux=g_aux,
            f_evap=f_evap,
            coc=coc,
        )
        # Verify closed-form PUE* matches exact 4x4 linear system (I - A) x = b for x=[P_fac, Q_hall, P_cool, Q_rej]
        cop = cop_dry + f_evap * d_evap
        A = np.array(
            [
                [a_in + a_out, 0.0, 1.0, g_aux],
                [a_in, 0.0, 0.0, 0.0],
                [0.0, 1.0 / cop, 0.0, 0.0],
                [0.0, 1.0, 1.0, 0.0],
            ],
            dtype=float,
        )
        b = np.array([it_mw, it_mw, 0.0, 0.0], dtype=float)
        x_exact = np.linalg.solve(np.eye(4) - A, b)
        self.assertAlmostEqual(res["pue_coupled_exact"], x_exact[0] / it_mw, places=10)
        # Verify strictly positive cascading underestimation
        self.assertGreater(res["cascade_pue_underestimation"], 0.02)
        self.assertGreater(res["unbudgeted_facility_mw"], 1.0)
        # Verify exact finite-difference Jacobian dPUE*/dCOP
        eps = 1e-6
        res_p = spectral_datacenter_coupled_pue_wue(
            it_load_mw=it_mw, alpha_in=a_in, alpha_out=a_out, cop_dry=cop_dry + eps,
            delta_cop_evap=d_evap, delta_cop_geo_utes=d_geo, gamma_aux=g_aux, f_evap=f_evap, coc=coc,
        )
        fd_dpue = (res_p["pue_coupled_exact"] - res["pue_coupled_exact"]) / eps
        self.assertAlmostEqual(res["dpue_dcop_sensitivity"], fd_dpue, places=5)
        # Verify Cold-UTES strictly Pareto-dominates dry-only (lower PUE at WUE=0) and saves 100% water vs hybrid
        self.assertLess(res["pue_geo_cold_utes"], res["pue_dry_only"])
        self.assertEqual(res["wue_geo_cold_utes"], 0.0)
        self.assertGreater(res["geo_utes_water_saved_l_per_kwh"], 0.5)

    def test_theorem_119_waterfilling_rate_distortion_and_leaf_voi(self) -> None:
        eigs = (12.0, 8.0, 5.0, 3.0, 0.15, 0.10, 0.05, 0.02)
        res = rate_distortion_voi_stopping_metrics(eigenvalues=eigs, target_distortion=1.0)
        # Check exact water-filling condition: sum(min(lam_i, theta)) == D
        theta = res["waterfill_level_theta"]
        self.assertAlmostEqual(sum(min(l, theta) for l in eigs), 1.0, places=5)
        # Sufficient-statistic water-filling strictly beats uniform truncation at identical bit-rate!
        self.assertGreater(res["distortion_reduction_ratio"], 2.0)
        # Deterministic leaf strictly dominates freehand LLM arithmetic
        self.assertEqual(res["leaf_strictly_dominates"], 1.0)
        self.assertGreater(res["deterministic_leaf_net_voi"], 0.25)


if __name__ == "__main__":
    unittest.main()
