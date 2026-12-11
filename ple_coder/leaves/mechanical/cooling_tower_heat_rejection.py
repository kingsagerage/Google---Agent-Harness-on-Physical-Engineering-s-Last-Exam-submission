"""Deterministic Condenser-Water Cooling Tower Heat Rejection & Make-Up Water Balance Leaf (Theorem 59)."""

from __future__ import annotations

from typing import Any

from ple_coder.tree.schema import ContractError


def run(args: dict[str, Any]) -> dict[str, Any]:
    flow_gpm = float(args["flow_gpm"])
    entering_water_f = float(args["entering_water_f"])
    leaving_water_f = float(args["leaving_water_f"])
    ambient_wet_bulb_f = float(args["ambient_wet_bulb_f"])
    cycles_of_concentration = float(args.get("cycles_of_concentration", 4.0))
    drift_fraction = float(args.get("drift_fraction", 0.00005))
    evap_coeff = float(args.get("evap_coeff", 0.0008))
    min_approach_f = float(args.get("min_approach_f", 5.0))
    operating_hours_per_yr = float(args.get("operating_hours_per_yr", 4000.0))

    if flow_gpm <= 0.0 or cycles_of_concentration <= 1.0 or drift_fraction < 0.0:
        raise ContractError("flow_gpm > 0, cycles_of_concentration > 1, and drift_fraction >= 0 required")
    if entering_water_f <= leaving_water_f:
        raise ContractError("entering_water_f must exceed leaving_water_f for cooling heat rejection")

    range_f = entering_water_f - leaving_water_f
    approach_f = leaving_water_f - ambient_wet_bulb_f
    heat_rejection_btuh = 500.0 * flow_gpm * range_f
    heat_rejection_tons = heat_rejection_btuh / 12_000.0
    heat_rejection_kw = heat_rejection_btuh / 3412.142

    evaporation_gpm = evap_coeff * flow_gpm * range_f
    drift_gpm = drift_fraction * flow_gpm
    blowdown_gpm = max(0.0, evaporation_gpm / (cycles_of_concentration - 1.0) - drift_gpm)
    makeup_gpm = evaporation_gpm + blowdown_gpm + drift_gpm
    annual_makeup_kgal = (makeup_gpm * 60.0 * operating_hours_per_yr) / 1000.0

    approach_feasible = approach_f >= min_approach_f
    mass_balance_residual_gpm = abs(makeup_gpm - (evaporation_gpm + blowdown_gpm + drift_gpm))

    return {
        "range_f": range_f,
        "approach_f": approach_f,
        "heat_rejection_btuh": heat_rejection_btuh,
        "heat_rejection_tons": heat_rejection_tons,
        "heat_rejection_kw": heat_rejection_kw,
        "evaporation_gpm": evaporation_gpm,
        "drift_gpm": drift_gpm,
        "blowdown_gpm": blowdown_gpm,
        "makeup_gpm": makeup_gpm,
        "annual_makeup_kgal": annual_makeup_kgal,
        "mass_balance_residual_gpm": mass_balance_residual_gpm,
        "approach_feasible": approach_feasible,
        "all_checks_passed": approach_feasible and approach_f > 0.0,
    }
