"""Deterministic 3-Phase Transformer Sizing, Losses, Efficiency & Voltage Regulation Leaf (Theorem 69)."""

from __future__ import annotations

import math
from typing import Any

from ple_coder.tree.schema import ContractError


def run(args: dict[str, Any]) -> dict[str, Any]:
    load_kva = float(args["load_kva"])
    rated_kva = float(args["rated_kva"])
    power_factor = float(args.get("power_factor", 0.90))
    no_load_loss_kw = float(args["no_load_loss_kw"])
    full_load_copper_loss_kw = float(args["full_load_copper_loss_kw"])
    pct_r = float(args.get("pct_r", 1.0))
    pct_x = float(args.get("pct_x", 5.5))
    max_loading_dcr = float(args.get("max_loading_dcr", 0.85))
    max_voltage_reg_pct = float(args.get("max_voltage_reg_pct", 5.0))
    annual_hours = float(args.get("annual_hours", 8760.0))

    if load_kva < 0.0 or rated_kva <= 0.0 or not (0.1 <= power_factor <= 1.0):
        raise ContractError("load_kva >= 0, rated_kva > 0, and power_factor in [0.1, 1.0] required")
    if no_load_loss_kw < 0.0 or full_load_copper_loss_kw < 0.0 or pct_r < 0.0 or pct_x < 0.0:
        raise ContractError("Losses and percent impedances must be >= 0")

    loading_dcr = load_kva / rated_kva
    output_kw = load_kva * power_factor
    copper_loss_kw = full_load_copper_loss_kw * (loading_dcr ** 2)
    total_loss_kw = no_load_loss_kw + copper_loss_kw
    efficiency_pct = (100.0 * output_kw / (output_kw + total_loss_kw)) if (output_kw + total_loss_kw) > 0.0 else 0.0
    annual_loss_kwh = total_loss_kw * annual_hours

    sin_theta = math.sqrt(max(0.0, 1.0 - power_factor ** 2))
    voltage_reg_pct = loading_dcr * (pct_r * power_factor + pct_x * sin_theta)

    loading_passed = loading_dcr <= max_loading_dcr
    vreg_passed = voltage_reg_pct <= max_voltage_reg_pct

    return {
        "loading_dcr": loading_dcr,
        "output_kw": output_kw,
        "copper_loss_kw": copper_loss_kw,
        "total_loss_kw": total_loss_kw,
        "efficiency_pct": efficiency_pct,
        "annual_loss_kwh": annual_loss_kwh,
        "voltage_regulation_pct": voltage_reg_pct,
        "loading_passed": loading_passed,
        "voltage_reg_passed": vreg_passed,
        "all_checks_passed": loading_passed and vreg_passed,
    }
