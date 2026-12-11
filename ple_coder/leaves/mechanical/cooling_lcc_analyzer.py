"""Deterministic Heat-Rejection & Equipment Life-Cycle Cost (NPV/LCC) Analyzer (Theorem 37)."""

from __future__ import annotations

from typing import Any

from ple_coder.tree.schema import ContractError


def run(args: dict[str, Any]) -> dict[str, Any]:
    capital_cost_usd = float(args["capital_cost_usd"])
    annual_electric_kwh = float(args["annual_electric_kwh"])
    electric_rate_usd_per_kwh = float(args["electric_rate_usd_per_kwh"])
    annual_water_kgal = float(args.get("annual_water_kgal", 0.0))
    water_rate_usd_per_kgal = float(args.get("water_rate_usd_per_kgal", 0.0))
    annual_maintenance_usd = float(args.get("annual_maintenance_usd", 0.0))
    discount_rate = float(args.get("discount_rate", 0.05))
    escalation_rate = float(args.get("escalation_rate", 0.02))
    horizon_years = int(args.get("horizon_years", 20))
    salvage_value_usd = float(args.get("salvage_value_usd", 0.0))

    if capital_cost_usd < 0.0 or annual_electric_kwh < 0.0 or electric_rate_usd_per_kwh < 0.0:
        raise ContractError("Costs and energy usage must be non-negative")
    if discount_rate <= 0.0 or horizon_years < 1:
        raise ContractError("discount_rate must be > 0 and horizon_years >= 1")

    annual_elec_usd = annual_electric_kwh * electric_rate_usd_per_kwh
    annual_water_usd = annual_water_kgal * water_rate_usd_per_kgal
    annual_opex_usd = annual_elec_usd + annual_water_usd + annual_maintenance_usd

    if abs(discount_rate - escalation_rate) < 1e-12:
        upw = horizon_years / (1.0 + discount_rate)
    else:
        ratio = (1.0 + escalation_rate) / (1.0 + discount_rate)
        upw = (1.0 - (ratio ** horizon_years)) / (discount_rate - escalation_rate)

    pv_opex_usd = annual_opex_usd * upw
    pv_salvage_usd = salvage_value_usd / ((1.0 + discount_rate) ** horizon_years)
    npv_lcc_usd = capital_cost_usd + pv_opex_usd - pv_salvage_usd
    crf = (discount_rate * ((1.0 + discount_rate) ** horizon_years)) / (((1.0 + discount_rate) ** horizon_years) - 1.0)
    eac_usd_per_yr = npv_lcc_usd * crf

    return {
        "annual_electric_cost_usd": annual_elec_usd,
        "annual_water_cost_usd": annual_water_usd,
        "annual_total_opex_usd": annual_opex_usd,
        "upw_factor": upw,
        "pv_opex_usd": pv_opex_usd,
        "pv_salvage_usd": pv_salvage_usd,
        "npv_lcc_usd": npv_lcc_usd,
        "equivalent_annual_cost_usd": eac_usd_per_yr,
    }
