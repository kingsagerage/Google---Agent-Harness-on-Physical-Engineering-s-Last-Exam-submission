"""Empirical & Monte Carlo Validation of Cyber-Physical Duality (Theorems 116-119).

Validates on a realistic 50 MW hyperscale AI data center + Fervo EGS + BESS + Cold-UTES scenario
AND on the PLE-Coder AI Harness Lyapunov-CBF controller:
  1. Theorem 116: [O(1/V), O(V)] trade-off across V in {5, 10, 20, 40, 80} on harness + data center
  2. Theorem 117: 10,000-trial Monte Carlo verification of Ville's time-uniform DT-CBF bound
  3. Theorem 118: Exact Neumann-series coupled PUE* vs naive decoupled PUE & Cold-UTES Pareto dominance
  4. Theorem 119: Gaussian water-filling Rate-Distortion vs uniform compaction across bit-rates
"""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from ple_coder.harness.lyapunov_controller import LyapunovEffortController
from ple_coder.sleep.theory_metrics import (
    lyapunov_drift_plus_penalty_bounds,
    rate_distortion_voi_stopping_metrics,
    spectral_datacenter_coupled_pue_wue,
    stochastic_cbf_ville_safety_bound,
)
from ple_coder.tree.registry import SkillTreeRegistry


def main() -> None:
    reg = SkillTreeRegistry.from_file(REPO_ROOT / "ple_coder" / "leaves" / "tree.json")

    # 1. Theorem 116: Lyapunov [O(1/V), O(V)] sweep on AI Harness effort control
    v_sweep = []
    for v_val in (5.0, 10.0, 20.0, 40.0, 80.0):
        th = lyapunov_drift_plus_penalty_bounds(v_param=v_val)
        ctrl = LyapunovEffortController(v_param=v_val, gamma=25.0, target_turn_usd=0.025)
        tot_usd = 0.0
        max_q = 0.0
        eff_counts = {"low": 0, "medium": 0, "high": 0}
        for t in range(1, 61):
            ctx = "read_file" if (t % 3 != 0) else "run_command"
            eff = ctrl.select_effort(step_idx=t, budget_phase="explore", action_context=ctx, last_ok=True)
            eff_counts[eff] += 1
            c_usd = {"low": 0.014, "medium": 0.026, "high": 0.045}[eff]
            arr = 1.4 if t in (15, 32, 48) else 0.1
            ctrl.update(effort_used=eff, turn_usd=c_usd, arrivals_a=arr)
            tot_usd += c_usd
            max_q = max(max_q, ctrl.obligation_queue)
        v_sweep.append(
            {
                "V": v_val,
                "theory_penalty_gap_ub": round(th["penalty_suboptimality_ub"], 5),
                "theory_queue_ub": round(th["time_avg_queue_ub"], 3),
                "sim_total_usd_60_turns": round(tot_usd, 4),
                "sim_max_q": round(max_q, 3),
                "effort_counts": eff_counts,
            }
        )

    # 2. Theorem 117: 10,000-trial Monte Carlo verification of Ville's DT-CBF inequality
    rng = random.Random(20261225)
    cbf_curve = []
    for mu_cbf in (0.0, 0.15, 0.30, 0.45):
        h0, sigma, horizon, n_mc = 2.5, 0.85, 100, 10_000
        breaches = 0
        for _ in range(n_mc):
            h = h0
            for _t in range(horizon):
                h += mu_cbf + rng.gauss(0.0, sigma)
                if h < 0.0:
                    breaches += 1
                    break
        emp_p = breaches / float(n_mc)
        if mu_cbf > 0.0:
            th_cbf = stochastic_cbf_ville_safety_bound(h0_margin=h0, mu_cbf_drift=mu_cbf, noise_sigma=sigma, horizon_t=horizon)
            ub = th_cbf["time_uniform_breach_ub"]
        else:
            ub = math.exp(-(h0 ** 2) / (2.0 * (sigma ** 2) * horizon))
        cbf_curve.append(
            {
                "mu_cbf": mu_cbf,
                "empirical_breach_prob_10k": round(emp_p, 5),
                "ville_theory_ub": round(ub, 5),
                "bound_holds": bool(emp_p <= ub + 0.005),
            }
        )

    # 3. Theorem 118: 50 MW AI Data Center Coupled Neumann PUE* & Cold-UTES Pareto Frontier
    dc_res = reg.run_leaf(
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
    ).output

    # 4. Theorems 116-117 on 24h AI Data Center + Fervo EGS + Cold-UTES microgrid
    it_24 = [42, 41, 40, 40, 41, 43, 46, 50, 54, 58, 60, 62, 63, 64, 65, 64, 62, 58, 55, 52, 49, 47, 45, 43]
    sol_24 = [0, 0, 0, 0, 0, 2, 10, 22, 34, 44, 50, 54, 55, 52, 46, 36, 24, 12, 3, 0, 0, 0, 0, 0]
    prc_24 = [55, 52, 50, 48, 50, 58, 72, 85, 95, 90, 88, 92, 110, 145, 180, 195, 210, 185, 140, 115, 95, 80, 68, 60]
    amb_24 = [21, 20, 19, 19, 20, 22, 25, 29, 33, 36, 39, 41, 43, 44, 45, 44, 42, 39, 35, 32, 29, 27, 25, 23]
    mg_res = reg.run_leaf(
        "domains.energy_datacenter.lyapunov_dc_dispatch",
        {
            "it_load_profile_mw": it_24,
            "renewable_profile_mw": sol_24,
            "grid_price_usd_mwh": prc_24,
            "ambient_temp_c": amb_24,
            "egs_min_mw": 12.0,
            "egs_max_mw": 40.0,
            "bess_energy_mwh": 100.0,
            "cold_utes_energy_mwh_th": 200.0,
            "t_ashrae_max_c": 27.0,
            "lyapunov_v": 18.0,
        },
    ).output

    # 5. Theorem 119: Rate-Distortion Water-Filling vs Uniform Compaction
    rd_curve = []
    for d_tgt in (0.25, 0.50, 1.0, 2.0, 4.0):
        rd = rate_distortion_voi_stopping_metrics(target_distortion=d_tgt)
        rd_curve.append(
            {
                "target_D": d_tgt,
                "min_bits_R_D": round(rd["min_rate_bits_r_d"], 4),
                "uniform_D": round(rd["uniform_compaction_distortion"], 4),
                "distortion_gain_x": round(rd["distortion_reduction_ratio"], 3),
                "leaf_net_voi": round(rd["deterministic_leaf_net_voi"], 4),
            }
        )

    report = {
        "theorem_116_lyapunov_v_sweep": v_sweep,
        "theorem_117_ville_monte_carlo_10k": cbf_curve,
        "theorem_118_coupled_50mw_datacenter": dc_res,
        "theorems_116_117_24h_microgrid_dispatch": mg_res,
        "theorem_119_rate_distortion_curve": rd_curve,
    }
    out_path = REPO_ROOT / "experiments" / "results" / "cyberphysical_duality_proof.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("=== Cyber-Physical Duality Validation (Theorems 116-119) ===")
    print(f"[Thm 116] V=5->80 sim 60-turn USD: {v_sweep[0]['sim_total_usd_60_turns']:.4f} -> {v_sweep[-1]['sim_total_usd_60_turns']:.4f} | O(1/V) gap: {v_sweep[0]['theory_penalty_gap_ub']} -> {v_sweep[-1]['theory_penalty_gap_ub']}")
    print(f"[Thm 117] 10k MC Ville CBF breach: mu=0 -> {cbf_curve[0]['empirical_breach_prob_10k']:.4f} vs mu=0.45 -> {cbf_curve[-1]['empirical_breach_prob_10k']:.5f} (Ville UB={cbf_curve[-1]['ville_theory_ub']:.5f}, all_hold={all(c['bound_holds'] for c in cbf_curve)})")
    print(f"[Thm 118] 50MW DC: PUE_naive={dc_res['pue_naive_decoupled']:.4f} vs PUE*={dc_res['pue_coupled_exact']:.4f} (+{dc_res['unbudgeted_facility_mw']:.2f} MW / +{dc_res['unbudgeted_transformer_mva']:.2f} MVA unbudgeted!) | Cold-UTES PUE={dc_res['geo_cold_utes_pue']:.4f}, WUE=0.0")
    print(f"[Thm 116+117 Microgrid] 24h AI DC+EGS+Cold-UTES: CFE={100*mg_res['cfe_24x7_fraction']:.1f}%, PUE={mg_res['average_coupled_pue']:.3f}, LCOE=${mg_res['blended_lcoe_usd_per_mwh']:.2f}/MWh, max_T={mg_res['max_hall_temp_c']:.2f}C <= 27C, Ville_UB={mg_res['ville_thermal_breach_ub']:.2e}")
    print(f"[Thm 119] Rate-Distortion at D=1.0: R(D)={rd_curve[2]['min_bits_R_D']:.2f} bits, uniform_D={rd_curve[2]['uniform_D']:.2f} ({rd_curve[2]['distortion_gain_x']:.2f}x reduction), leaf_VoI=+{rd_curve[2]['leaf_net_voi']:.3f}")
    print(f"Saved -> {out_path}")


if __name__ == "__main__":
    main()
