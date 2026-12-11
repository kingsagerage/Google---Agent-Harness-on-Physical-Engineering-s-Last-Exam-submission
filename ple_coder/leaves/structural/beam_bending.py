"""Deterministic simply-supported uniform-load beam bending & deflection safety leaf.

All inputs strictly in consistent SI units:
- span_m (m)
- uniform_load_n_per_m (N/m)
- section_modulus_m3 (m^3)
- moment_of_inertia_m4 (m^4)
- youngs_modulus_pa (Pa)
- allowable_stress_pa (Pa)
- deflection_limit_ratio (dimensionless denominator, e.g., 360 for L/360)
"""

from __future__ import annotations

from typing import Any

from ple_coder.tree.schema import ContractError


def run(args: dict[str, Any]) -> dict[str, Any]:
    span = float(args["span_m"])
    w = float(args["uniform_load_n_per_m"])
    s_mod = float(args["section_modulus_m3"])
    inertia = float(args["moment_of_inertia_m4"])
    e_mod = float(args["youngs_modulus_pa"])
    allowable_stress = float(args["allowable_stress_pa"])
    defl_ratio = float(args.get("deflection_limit_ratio", 360.0))

    if min(span, s_mod, inertia, e_mod, allowable_stress, defl_ratio) <= 0.0 or w < 0.0:
        raise ContractError("Beam geometric/material properties must be > 0 and load >= 0")

    max_moment_nm = w * (span ** 2) / 8.0
    max_shear_n = w * span / 2.0
    max_bending_stress_pa = max_moment_nm / s_mod
    max_deflection_m = (5.0 * w * (span ** 4)) / (384.0 * e_mod * inertia)
    allowable_deflection_m = span / defl_ratio

    stress_utilization = max_bending_stress_pa / allowable_stress
    deflection_utilization = max_deflection_m / allowable_deflection_m
    stress_ok = max_bending_stress_pa <= allowable_stress
    deflection_ok = max_deflection_m <= allowable_deflection_m

    return {
        "max_moment_nm": max_moment_nm,
        "max_shear_n": max_shear_n,
        "max_bending_stress_pa": max_bending_stress_pa,
        "allowable_stress_pa": allowable_stress,
        "stress_utilization": stress_utilization,
        "stress_compliant": stress_ok,
        "max_deflection_m": max_deflection_m,
        "allowable_deflection_m": allowable_deflection_m,
        "deflection_utilization": deflection_utilization,
        "deflection_compliant": deflection_ok,
        "all_checks_passed": stress_ok and deflection_ok,
    }
