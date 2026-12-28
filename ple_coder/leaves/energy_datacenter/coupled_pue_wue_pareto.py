"""Deterministic Coupled Electrical-Thermal-Water Data-Center Equilibrium & Cold-UTES Pareto Leaf (Theorem 118).

Solves the exact Neumann-series fixed point (I - A)^{-1} b of the coupled data-center feedback loop:
  interior UPS/PDU loss -> hall thermal load -> chiller + aux power -> electrical loss feedback
computing:
  - Spectral radius rho_dc < 1 (Perron-Frobenius stability certificate)
  - Exact coupled PUE* vs. naive decoupled PUE (quantifying unbudgeted MW and MVA)
  - Exact Jacobian sensitivities dPUE*/dCOP and dWUE/dCoC
  - Analytical PUE-WUE Pareto frontier across evaporative fraction f_evap in [0, 1]
  - KKT shadow-price optimal split f_evap*(lambda_water)
  - Closed-loop Geothermal Cold-UTES Pareto-dominating operating point (zero WUE + lower PUE)
"""

from __future__ import annotations

import math
from typing import Any

from ple_coder.tree.schema import ContractError


def run(args: dict[str, Any]) -> dict[str, Any]:
    it_load_mw = float(args["it_load_mw"])
    alpha_in = float(args.get("interior_loss_frac", 0.045))
    alpha_out = float(args.get("exterior_loss_frac", 0.025))
    cop_dry = float(args.get("cop_dry", 3.6))
    delta_cop_evap = float(args.get("delta_cop_evap", 1.6))
    delta_cop_geo_utes = float(args.get("delta_cop_geo_utes", 1.4))
    gamma_aux = float(args.get("aux_power_per_mw_rej", 0.045))
    f_evap = float(args.get("evap_fraction", 0.50))
    coc = float(args.get("cycles_of_concentration", 4.5))
    water_shadow_price = float(args.get("water_shadow_price", 0.12))
    power_factor = float(args.get("power_factor", 0.92))
    max_pue = float(args.get("target_max_pue", 1.45))
    max_wue = float(args.get("target_max_wue_l_per_kwh", 1.80))

    if it_load_mw <= 0.0 or cop_dry <= 0.2 or coc <= 1.0:
        raise ContractError("Require it_load_mw > 0, cop_dry > 0.2, cycles_of_concentration > 1.0")
    if not (0.0 <= f_evap <= 1.0) or not (0.5 <= power_factor <= 1.0):
        raise ContractError("Require evap_fraction in [0, 1] and power_factor in [0.5, 1.0]")
    if alpha_in < 0.0 or alpha_out < 0.0 or gamma_aux < 0.0 or delta_cop_evap < 0.0 or delta_cop_geo_utes < 0.0:
        raise ContractError("Loss, auxiliary, and COP increment parameters must be >= 0")

    def _eval(cop_val: float, fev: float) -> dict[str, float]:
        phi = (1.0 / cop_val) + gamma_aux * (1.0 + 1.0 / cop_val)
        rho_dc = alpha_out + alpha_in * (1.0 + phi)
        if rho_dc >= 1.0:
            raise ContractError(f"Thermal-electrical feedback unstable: spectral radius rho_dc={rho_dc:.4f} >= 1")
        pue_star = (1.0 + phi) / (1.0 - rho_dc)
        pue_naive = 1.0 + alpha_out + alpha_in + phi
        p_fac = pue_star * it_load_mw
        q_hall = it_load_mw + alpha_in * p_fac
        p_cool = q_hall / cop_val
        q_rej = q_hall + p_cool
        p_aux = gamma_aux * q_rej
        # Exact conservation check: P_fac == P_IT + (alpha_in + alpha_out)*P_fac + P_cool + P_aux
        bal_res = abs(p_fac - (it_load_mw + (alpha_in + alpha_out) * p_fac + p_cool + p_aux))
        wue = (3.6 / 2.26) * (coc / (coc - 1.0)) * fev * (q_rej / it_load_mw)
        dpue_dcop = -((1.0 + gamma_aux) * (1.0 - alpha_out)) / ((cop_val ** 2) * ((1.0 - rho_dc) ** 2))
        dwue_dcoc = -wue / (coc * (coc - 1.0))
        return {
            "cop": cop_val,
            "f_evap": fev,
            "rho_dc": rho_dc,
            "pue_star": pue_star,
            "pue_naive": pue_naive,
            "p_fac_mw": p_fac,
            "q_hall_mw": q_hall,
            "p_cool_mw": p_cool,
            "q_rej_mw": q_rej,
            "p_aux_mw": p_aux,
            "wue": wue,
            "dpue_dcop": dpue_dcop,
            "dwue_dcoc": dwue_dcoc,
            "bal_res_mw": bal_res,
        }

    design = _eval(cop_dry + f_evap * delta_cop_evap, f_evap)
    dry_only = _eval(cop_dry, 0.0)
    geo_utes = _eval(cop_dry + delta_cop_geo_utes, 0.0)

    # Sweep Pareto frontier & find KKT shadow-price optimal evaporative split f_evap*
    pareto_pts: list[dict[str, float]] = []
    best_obj = 1e18
    best_pt = design
    for k in range(21):
        fk = k / 20.0
        pt = _eval(cop_dry + fk * delta_cop_evap, fk)
        obj = pt["pue_star"] + water_shadow_price * pt["wue"]
        if obj < best_obj:
            best_obj = obj
            best_pt = pt
        if k in (0, 5, 10, 15, 20):
            pareto_pts.append(
                {
                    "f_evap": round(fk, 2),
                    "pue_coupled": round(pt["pue_star"], 4),
                    "wue_l_per_kwh": round(pt["wue"], 4),
                    "facility_mw": round(pt["p_fac_mw"], 3),
                }
            )

    cascade_pue_err = design["pue_star"] - design["pue_naive"]
    unbudgeted_mw = cascade_pue_err * it_load_mw
    unbudgeted_mva = unbudgeted_mw / power_factor
    stable_ok = design["rho_dc"] < 1.0
    conserved_ok = design["bal_res_mw"] < 1e-6
    pue_ok = design["pue_star"] <= max_pue
    wue_ok = design["wue"] <= max_wue
    geo_dominates_dry = geo_utes["pue_star"] <= dry_only["pue_star"] and geo_utes["wue"] == 0.0

    return {
        "spectral_radius_rho_dc": round(design["rho_dc"], 5),
        "pue_coupled_exact": round(design["pue_star"], 5),
        "pue_naive_decoupled": round(design["pue_naive"], 5),
        "cascade_pue_underestimation": round(cascade_pue_err, 5),
        "unbudgeted_facility_mw": round(unbudgeted_mw, 4),
        "unbudgeted_transformer_mva": round(unbudgeted_mva, 4),
        "total_facility_mw": round(design["p_fac_mw"], 4),
        "hall_thermal_load_mw": round(design["q_hall_mw"], 4),
        "total_heat_rejection_mw": round(design["q_rej_mw"], 4),
        "wue_l_per_kwh": round(design["wue"], 4),
        "dpue_dcop_sensitivity": round(design["dpue_dcop"], 5),
        "dwue_dcoc_sensitivity": round(design["dwue_dcoc"], 5),
        "kkt_optimal_evap_fraction": round(best_pt["f_evap"], 2),
        "kkt_optimal_pue": round(best_pt["pue_star"], 4),
        "kkt_optimal_wue": round(best_pt["wue"], 4),
        "geo_cold_utes_pue": round(geo_utes["pue_star"], 4),
        "geo_cold_utes_wue": round(geo_utes["wue"], 4),
        "geo_utes_pue_gain_vs_dry": round(dry_only["pue_star"] - geo_utes["pue_star"], 4),
        "geo_utes_water_saved_l_per_kwh": round(design["wue"] - geo_utes["wue"], 4),
        "pareto_frontier_sample": pareto_pts,
        "max_conservation_residual_mw": design["bal_res_mw"],
        "spectral_stable": stable_ok,
        "energy_conserved": conserved_ok,
        "geo_dominates_dry": geo_dominates_dry,
        "pue_feasible": pue_ok,
        "wue_feasible": wue_ok,
        "all_checks_passed": bool(stable_ok and conserved_ok and pue_ok and wue_ok),
    }
