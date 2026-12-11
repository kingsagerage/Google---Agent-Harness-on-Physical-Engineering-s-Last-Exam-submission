"""Deterministic Broad-Crested Emergency Spillway Hydraulics & Freeboard Checker (Theorem 49)."""

from __future__ import annotations

import math
from typing import Any

from ple_coder.tree.schema import ContractError


def run(args: dict[str, Any]) -> dict[str, Any]:
    weir_length_m = float(args["weir_length_m"])
    design_head_m = float(args["design_head_m"])
    peak_inflow_m3_s = float(args["peak_inflow_m3_s"])
    crest_height_above_weir_m = float(args["crest_height_above_weir_m"])
    weir_coeff_si = float(args.get("weir_coeff_si", 1.70))
    min_freeboard_m = float(args.get("min_freeboard_m", 0.30))

    if weir_length_m <= 0.0 or design_head_m <= 0.0 or weir_coeff_si <= 0.0:
        raise ContractError("weir_length_m, design_head_m, and weir_coeff_si must be > 0")
    if peak_inflow_m3_s < 0.0 or crest_height_above_weir_m <= 0.0 or min_freeboard_m < 0.0:
        raise ContractError("peak_inflow_m3_s >= 0, crest_height_above_weir_m > 0, and min_freeboard_m >= 0 required")

    discharge_capacity_m3_s = weir_coeff_si * weir_length_m * (design_head_m ** 1.5)
    required_head_m = (peak_inflow_m3_s / (weir_coeff_si * weir_length_m)) ** (2.0 / 3.0) if peak_inflow_m3_s > 0.0 else 0.0
    actual_freeboard_m = crest_height_above_weir_m - required_head_m
    design_head_freeboard_m = crest_height_above_weir_m - design_head_m
    capacity_dcr = peak_inflow_m3_s / discharge_capacity_m3_s if discharge_capacity_m3_s > 0.0 else math.inf
    capacity_passed = discharge_capacity_m3_s >= peak_inflow_m3_s
    freeboard_passed = actual_freeboard_m >= min_freeboard_m and design_head_freeboard_m >= min_freeboard_m
    critical_depth_m = (2.0 / 3.0) * max(required_head_m, design_head_m)
    critical_velocity_m_s = math.sqrt(9.80665 * critical_depth_m) if critical_depth_m > 0.0 else 0.0

    return {
        "discharge_capacity_m3_s": discharge_capacity_m3_s,
        "required_head_m": required_head_m,
        "actual_freeboard_m": actual_freeboard_m,
        "design_head_freeboard_m": design_head_freeboard_m,
        "capacity_dcr": capacity_dcr,
        "critical_depth_m": critical_depth_m,
        "critical_velocity_m_s": critical_velocity_m_s,
        "capacity_passed": capacity_passed,
        "freeboard_passed": freeboard_passed,
        "all_checks_passed": capacity_passed and freeboard_passed,
    }
