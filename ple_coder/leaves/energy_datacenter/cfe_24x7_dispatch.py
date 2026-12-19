"""Deterministic 24/7 Carbon-Free Energy (CFE) Flexible Geothermal + Renewable Data-Center Dispatch Leaf (Theorem 106).

Solves exact hourly power conservation for a data-center campus combining variable renewables
(solar/wind profile), Fervo-style flexible geothermal EGS [egs_min_mw, egs_max_mw], and BESS storage,
reporting hourly CFE match %, curtailment, blended LCOE ($/MWh), CO2 intensity, and N+1 transformer MVA.
"""

from __future__ import annotations

import math
from typing import Any

from ple_coder.tree.schema import ContractError


def run(args: dict[str, Any]) -> dict[str, Any]:
    load_profile_mw = [float(x) for x in args["load_profile_mw"]]
    renewable_profile_mw = [float(x) for x in args["renewable_profile_mw"]]
    egs_min_mw = float(args.get("egs_min_mw", 0.0))
    egs_max_mw = float(args.get("egs_max_mw", 0.0))
    bess_energy_mwh = float(args.get("bess_energy_mwh", 0.0))
    bess_power_mw = float(args.get("bess_power_mw", 0.0))
    bess_rt_eff = float(args.get("bess_roundtrip_eff", 0.88))
    bess_init_soc_frac = float(args.get("bess_init_soc_frac", 0.50))
    renewable_lcoe = float(args.get("renewable_lcoe_usd_mwh", 38.0))
    egs_lcoe = float(args.get("egs_lcoe_usd_mwh", 68.0))
    grid_price = float(args.get("grid_price_usd_mwh", 95.0))
    grid_co2_kg_mwh = float(args.get("grid_co2_kg_per_mwh", 380.0))
    power_factor = float(args.get("power_factor", 0.92))
    xfmr_unit_mva = float(args.get("transformer_unit_mva", 50.0))
    target_cfe_frac = float(args.get("target_cfe_frac", 0.90))

    if not load_profile_mw or len(load_profile_mw) != len(renewable_profile_mw):
        raise ContractError("load_profile_mw and renewable_profile_mw must be non-empty lists of equal length")
    if any(x <= 0.0 for x in load_profile_mw) or any(x < 0.0 for x in renewable_profile_mw):
        raise ContractError("load_profile_mw must be > 0 and renewable_profile_mw >= 0")
    if egs_min_mw < 0.0 or egs_max_mw < egs_min_mw:
        raise ContractError("Require 0 <= egs_min_mw <= egs_max_mw")
    if not (0.5 <= power_factor <= 1.0) or xfmr_unit_mva <= 0.0:
        raise ContractError("Invalid power_factor or transformer_unit_mva")

    chg_eff = math.sqrt(max(0.1, min(1.0, bess_rt_eff)))
    dis_eff = chg_eff
    soc_mwh = bess_energy_mwh * max(0.0, min(1.0, bess_init_soc_frac))

    total_load_mwh = 0.0
    total_clean_served_mwh = 0.0
    total_ren_used_mwh = 0.0
    total_egs_mwh = 0.0
    total_grid_mwh = 0.0
    total_curt_mwh = 0.0
    max_balance_residual_mw = 0.0

    for load_mw, ren_mw in zip(load_profile_mw, renewable_profile_mw):
        total_load_mwh += load_mw
        # 1. Dispatch variable renewables first; flexible EGS ramps within [egs_min_mw, egs_max_mw]
        needed_after_ren = max(0.0, load_mw - ren_mw)
        egs_mw = min(egs_max_mw, max(egs_min_mw, needed_after_ren))
        clean_gen_mw = ren_mw + egs_mw

        bess_dis_mw = 0.0
        bess_chg_mw = 0.0
        grid_mw = 0.0
        curt_mw = 0.0

        if clean_gen_mw >= load_mw:
            surplus_mw = clean_gen_mw - load_mw
            max_chg_cap = (bess_energy_mwh - soc_mwh) / chg_eff if bess_energy_mwh > 0.0 else 0.0
            bess_chg_mw = min(surplus_mw, bess_power_mw, max(0.0, max_chg_cap))
            soc_mwh += bess_chg_mw * chg_eff
            curt_mw = max(0.0, surplus_mw - bess_chg_mw)
            clean_served = load_mw
        else:
            deficit_mw = load_mw - clean_gen_mw
            max_dis_cap = soc_mwh * dis_eff if bess_energy_mwh > 0.0 else 0.0
            bess_dis_mw = min(deficit_mw, bess_power_mw, max(0.0, max_dis_cap))
            soc_mwh -= bess_dis_mw / dis_eff if bess_dis_mw > 0.0 else 0.0
            grid_mw = max(0.0, deficit_mw - bess_dis_mw)
            clean_served = load_mw - grid_mw

        # Exact hourly conservation check: ren + egs + bess_dis + grid - bess_chg - curt == load
        residual = abs((ren_mw + egs_mw + bess_dis_mw + grid_mw - bess_chg_mw - curt_mw) - load_mw)
        max_balance_residual_mw = max(max_balance_residual_mw, residual)

        total_clean_served_mwh += clean_served
        total_ren_used_mwh += ren_mw
        total_egs_mwh += egs_mw
        total_grid_mwh += grid_mw
        total_curt_mwh += curt_mw

    cfe_24x7_frac = total_clean_served_mwh / max(1e-9, total_load_mwh)
    total_cost_usd = (
        total_ren_used_mwh * renewable_lcoe
        + total_egs_mwh * egs_lcoe
        + total_grid_mwh * grid_price
    )
    blended_lcoe = total_cost_usd / max(1e-9, total_load_mwh)
    total_co2_tonnes = (total_grid_mwh * grid_co2_kg_mwh) / 1000.0

    peak_load_mw = max(load_profile_mw)
    peak_apparent_mva = peak_load_mw / power_factor
    n_xfmr_n_plus_1 = math.ceil(peak_apparent_mva / xfmr_unit_mva) + 1
    cfe_ok = cfe_24x7_frac >= target_cfe_frac
    conserved_ok = max_balance_residual_mw < 1e-6

    return {
        "hours_simulated": len(load_profile_mw),
        "total_load_mwh": round(total_load_mwh, 3),
        "total_clean_served_mwh": round(total_clean_served_mwh, 3),
        "total_egs_mwh": round(total_egs_mwh, 3),
        "total_grid_mwh": round(total_grid_mwh, 3),
        "total_curtailment_mwh": round(total_curt_mwh, 3),
        "cfe_24x7_fraction": round(cfe_24x7_frac, 5),
        "blended_lcoe_usd_per_mwh": round(blended_lcoe, 2),
        "residual_co2_tonnes": round(total_co2_tonnes, 3),
        "peak_apparent_mva": round(peak_apparent_mva, 3),
        "n_plus_1_transformers_required": int(n_xfmr_n_plus_1),
        "max_hourly_balance_residual_mw": max_balance_residual_mw,
        "cfe_target_met": cfe_ok,
        "energy_conserved": conserved_ok,
        "all_checks_passed": bool(cfe_ok and conserved_ok),
    }
