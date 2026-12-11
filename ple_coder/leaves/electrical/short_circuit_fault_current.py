"""Deterministic 3-Phase Bolted Short-Circuit Fault Current & Breaker AIC Rating Checker (Theorem 60)."""

from __future__ import annotations

import math
from typing import Any

from ple_coder.tree.schema import ContractError


def run(args: dict[str, Any]) -> dict[str, Any]:
    secondary_voltage_v = float(args["secondary_voltage_v"])
    transformer_kva = float(args["transformer_kva"])
    transformer_pct_z = float(args["transformer_pct_z"])
    breaker_aic_ka = float(args["breaker_aic_ka"])
    utility_sc_mva = float(args.get("utility_sc_mva", 500.0))
    feeder_r_ohm = float(args.get("feeder_r_ohm", 0.0))
    feeder_x_ohm = float(args.get("feeder_x_ohm", 0.0))
    xfmr_x_over_r = float(args.get("xfmr_x_over_r", 6.0))

    if secondary_voltage_v <= 0.0 or transformer_kva <= 0.0 or transformer_pct_z <= 0.0 or breaker_aic_ka <= 0.0:
        raise ContractError("secondary_voltage_v, transformer_kva, transformer_pct_z, and breaker_aic_ka must be > 0")
    if utility_sc_mva <= 0.0 or feeder_r_ohm < 0.0 or feeder_x_ohm < 0.0 or xfmr_x_over_r <= 0.0:
        raise ContractError("utility_sc_mva > 0, xfmr_x_over_r > 0, and non-negative cable impedances required")

    v_kv = secondary_voltage_v / 1000.0
    # Transformer base impedance referred to secondary voltage (ohms)
    z_base_ohm = (v_kv ** 2) * 1000.0 / transformer_kva
    z_xfmr_ohm = (transformer_pct_z / 100.0) * z_base_ohm
    r_xfmr_ohm = z_xfmr_ohm / math.hypot(1.0, xfmr_x_over_r)
    x_xfmr_ohm = r_xfmr_ohm * xfmr_x_over_r

    # Utility source impedance referred to secondary voltage (assumed primarily inductive, X/R=15)
    z_util_ohm = (v_kv ** 2) / utility_sc_mva
    r_util_ohm = z_util_ohm / math.hypot(1.0, 15.0)
    x_util_ohm = r_util_ohm * 15.0

    r_total_ohm = r_util_ohm + r_xfmr_ohm + feeder_r_ohm
    x_total_ohm = x_util_ohm + x_xfmr_ohm + feeder_x_ohm
    z_total_ohm = math.hypot(r_total_ohm, x_total_ohm)

    i_fla_a = (transformer_kva * 1000.0) / (math.sqrt(3.0) * secondary_voltage_v)
    i_sc_sym_a = secondary_voltage_v / (math.sqrt(3.0) * z_total_ohm)
    i_sc_sym_ka = i_sc_sym_a / 1000.0
    aic_dcr = i_sc_sym_ka / breaker_aic_ka
    aic_passed = i_sc_sym_ka <= breaker_aic_ka

    return {
        "transformer_fla_a": i_fla_a,
        "z_xfmr_ohm": z_xfmr_ohm,
        "z_util_ohm": z_util_ohm,
        "r_total_ohm": r_total_ohm,
        "x_total_ohm": x_total_ohm,
        "z_total_ohm": z_total_ohm,
        "x_over_r_total": x_total_ohm / r_total_ohm if r_total_ohm > 0.0 else math.inf,
        "bolted_fault_current_ka": i_sc_sym_ka,
        "breaker_aic_ka": breaker_aic_ka,
        "aic_dcr": aic_dcr,
        "aic_passed": aic_passed,
        "all_checks_passed": aic_passed,
    }
