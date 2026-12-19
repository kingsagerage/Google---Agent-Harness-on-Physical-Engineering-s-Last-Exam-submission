"""Deterministic Hyperscale Data-Center Cooling, PUE/WUE & N+1 Redundancy Calculator (Theorem 106).

Computes coupled electrical-thermal-water balances for air-cooled, liquid-cooled (DLC/CDU),
or hybrid geothermal/evaporative data-center heat-rejection plants under ASHRAE TC 9.9 bounds.
"""

from __future__ import annotations

import math
from typing import Any

from ple_coder.tree.schema import ContractError


def run(args: dict[str, Any]) -> dict[str, Any]:
    it_load_mw = float(args["it_load_mw"])
    power_chain_loss_frac = float(args.get("power_chain_loss_frac", 0.06))
    cooling_cop = float(args.get("cooling_cop", 4.5))
    misc_facility_mw = float(args.get("misc_facility_mw", 0.02 * it_load_mw))
    evap_heat_rejection_frac = float(args.get("evap_heat_rejection_frac", 0.70))
    cycles_of_concentration = float(args.get("cycles_of_concentration", 4.5))
    supply_temp_c = float(args.get("supply_temp_c", 22.0))
    ashrae_min_c = float(args.get("ashrae_min_c", 18.0))
    ashrae_max_c = float(args.get("ashrae_max_c", 27.0))
    unit_capacity_mw_th = float(args.get("unit_capacity_mw_th", 2.5))
    units_installed = int(args.get("units_installed", 0))
    target_max_pue = float(args.get("target_max_pue", 1.35))
    target_max_wue_l_per_kwh = float(args.get("target_max_wue_l_per_kwh", 1.80))

    if it_load_mw <= 0.0 or cooling_cop <= 0.1 or unit_capacity_mw_th <= 0.0:
        raise ContractError("it_load_mw > 0, cooling_cop > 0.1, and unit_capacity_mw_th > 0 required")
    if not (0.0 <= power_chain_loss_frac < 0.5) or not (0.0 <= evap_heat_rejection_frac <= 1.0):
        raise ContractError("power_chain_loss_frac must be in [0, 0.5) and evap_heat_rejection_frac in [0, 1]")
    if cycles_of_concentration <= 1.0:
        raise ContractError("cycles_of_concentration must exceed 1.0")

    power_loss_mw = it_load_mw * power_chain_loss_frac
    heat_load_mw_th = it_load_mw + power_loss_mw
    cooling_electric_mw = heat_load_mw_th / cooling_cop
    total_facility_mw = it_load_mw + power_loss_mw + cooling_electric_mw + misc_facility_mw
    pue = total_facility_mw / it_load_mw

    # Total heat rejected to condenser/dry/geothermal sink includes compressor/pump electrical work
    total_heat_rejection_mw_th = heat_load_mw_th + cooling_electric_mw

    # Evaporative water balance (latent heat h_fg = 2.26 MJ/kg -> 1 kg = 1 L water)
    evap_mw_th = total_heat_rejection_mw_th * evap_heat_rejection_frac
    evap_l_per_s = evap_mw_th / 2.26
    blowdown_l_per_s = evap_l_per_s / (cycles_of_concentration - 1.0)
    makeup_l_per_s = evap_l_per_s + blowdown_l_per_s
    # WUE (L / kWh of IT energy): (L/s * 3600 s/hr) / (it_load_mw * 1000 kW)
    wue_l_per_kwh = (makeup_l_per_s * 3600.0) / (it_load_mw * 1000.0)
    annual_water_m3 = makeup_l_per_s * 8760.0 * 3.6

    # N+1 cooling redundancy sizing
    n_active_req = math.ceil(total_heat_rejection_mw_th / unit_capacity_mw_th)
    n_plus_1_req = n_active_req + 1
    actual_units = units_installed if units_installed > 0 else n_plus_1_req
    firm_capacity_mw_th = max(0, actual_units - 1) * unit_capacity_mw_th
    n_plus_1_ok = firm_capacity_mw_th >= total_heat_rejection_mw_th - 1e-9

    ashrae_ok = ashrae_min_c <= supply_temp_c <= ashrae_max_c
    pue_ok = pue <= target_max_pue
    wue_ok = wue_l_per_kwh <= target_max_wue_l_per_kwh

    return {
        "it_load_mw": round(it_load_mw, 4),
        "power_loss_mw": round(power_loss_mw, 4),
        "cooling_electric_mw": round(cooling_electric_mw, 4),
        "total_facility_mw": round(total_facility_mw, 4),
        "total_heat_rejection_mw_th": round(total_heat_rejection_mw_th, 4),
        "pue": round(pue, 4),
        "wue_l_per_kwh": round(wue_l_per_kwh, 4),
        "evaporation_l_per_s": round(evap_l_per_s, 4),
        "blowdown_l_per_s": round(blowdown_l_per_s, 4),
        "makeup_water_l_per_s": round(makeup_l_per_s, 4),
        "annual_makeup_water_m3": round(annual_water_m3, 1),
        "n_plus_1_units_required": int(n_plus_1_req),
        "units_evaluated": int(actual_units),
        "firm_cooling_capacity_mw_th": round(firm_capacity_mw_th, 4),
        "n_plus_1_feasible": n_plus_1_ok,
        "ashrae_tc99_feasible": ashrae_ok,
        "pue_feasible": pue_ok,
        "wue_feasible": wue_ok,
        "all_checks_passed": bool(n_plus_1_ok and ashrae_ok and pue_ok and wue_ok),
    }
