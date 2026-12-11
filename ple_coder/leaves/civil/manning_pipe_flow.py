"""Deterministic Civil stormwater/drainage circular pipe sizing leaf (Manning's equation, SI).

Computes full-flow capacity Q_cap = (1/n) * A * R_h^(2/3) * S^(1/2), velocity, utilization,
and checks hydraulic capacity plus self-cleansing (V >= V_min) and scouring (V <= V_max) limits.
"""

from __future__ import annotations

import math
from typing import Any

from ple_coder.tree.schema import ContractError


def run(args: dict[str, Any]) -> dict[str, Any]:
    diameter_m = float(args["diameter_m"])
    slope = float(args["slope"])
    manning_n = float(args["manning_n"])
    design_flow = float(args["design_flow_m3_s"])
    min_velocity = float(args.get("min_velocity_m_s", 0.6))
    max_velocity = float(args.get("max_velocity_m_s", 4.5))

    if min(diameter_m, slope, manning_n) <= 0.0 or design_flow < 0.0:
        raise ContractError("diameter_m, slope, and manning_n must be > 0; design_flow >= 0")
    if min_velocity < 0.0 or max_velocity <= min_velocity:
        raise ContractError("Require 0 <= min_velocity_m_s < max_velocity_m_s")

    area_m2 = math.pi * (diameter_m ** 2) / 4.0
    hydraulic_radius_m = diameter_m / 4.0
    full_capacity_m3_s = (1.0 / manning_n) * area_m2 * (hydraulic_radius_m ** (2.0 / 3.0)) * (slope ** 0.5)
    full_velocity_m_s = full_capacity_m3_s / area_m2
    design_velocity_m_s = design_flow / area_m2
    capacity_utilization = design_flow / full_capacity_m3_s

    capacity_ok = design_flow <= full_capacity_m3_s
    cleansing_ok = full_velocity_m_s >= min_velocity
    scour_ok = full_velocity_m_s <= max_velocity

    return {
        "area_m2": area_m2,
        "hydraulic_radius_m": hydraulic_radius_m,
        "full_capacity_m3_s": full_capacity_m3_s,
        "full_velocity_m_s": full_velocity_m_s,
        "design_velocity_m_s": design_velocity_m_s,
        "capacity_utilization": capacity_utilization,
        "capacity_compliant": capacity_ok,
        "self_cleansing_compliant": cleansing_ok,
        "scour_compliant": scour_ok,
        "all_checks_passed": capacity_ok and cleansing_ok and scour_ok,
    }
