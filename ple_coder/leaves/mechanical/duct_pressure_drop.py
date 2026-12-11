"""Deterministic HVAC duct sizing & Darcy-Weisbach pressure-drop leaf (ASHRAE fundamentals).

Supports circular (`diameter_m`) and rectangular (`width_m`, `height_m` via Huebscher's
equivalent diameter) ducts in SI units, with Swamee-Jain friction factor and velocity/drop checks.
"""

from __future__ import annotations

import math
from typing import Any

from ple_coder.tree.schema import ContractError

# Standard air at ~20 C: density 1.204 kg/m^3, dynamic viscosity 1.825e-5 Pa*s
_AIR_DENSITY_KG_M3 = 1.204
_AIR_VISCOSITY_PA_S = 1.825e-5


def run(args: dict[str, Any]) -> dict[str, Any]:
    shape = str(args["shape"]).lower()
    flow_m3_s = float(args["flow_m3_s"])
    length_m = float(args["length_m"])
    roughness_m = float(args.get("roughness_m", 0.00015))  # Galvanized steel ~0.15 mm
    max_velocity = float(args.get("max_velocity_m_s", 8.0))
    max_drop_pa = float(args.get("max_pressure_drop_pa", 120.0))

    if flow_m3_s <= 0.0 or length_m < 0.0 or roughness_m < 0.0 or max_velocity <= 0.0 or max_drop_pa <= 0.0:
        raise ContractError("Physical duct flow/length/limits must be positive (length, roughness >= 0)")

    if shape == "circular":
        if "diameter_m" not in args:
            raise ContractError("Circular duct requires 'diameter_m'")
        d_h = float(args["diameter_m"])
        if d_h <= 0.0:
            raise ContractError(f"diameter_m must be > 0, got {d_h}")
        area_m2 = math.pi * (d_h ** 2) / 4.0
        d_equiv = d_h
    elif shape == "rectangular":
        if "width_m" not in args or "height_m" not in args:
            raise ContractError("Rectangular duct requires 'width_m' and 'height_m'")
        a = float(args["width_m"])
        b = float(args["height_m"])
        if a <= 0.0 or b <= 0.0:
            raise ContractError(f"width_m and height_m must be > 0, got ({a}, {b})")
        area_m2 = a * b
        d_h = (2.0 * a * b) / (a + b)
        # Huebscher's equivalent circular diameter
        d_equiv = 1.30 * ((a * b) ** 0.625) / ((a + b) ** 0.25)
    else:
        raise ContractError(f"shape must be 'circular' or 'rectangular', got {shape!r}")

    velocity = flow_m3_s / area_m2
    reynolds = (_AIR_DENSITY_KG_M3 * velocity * d_h) / _AIR_VISCOSITY_PA_S

    if reynolds < 2300.0:
        friction_f = 64.0 / max(1e-6, reynolds)
    else:
        # Swamee-Jain explicit Colebrook-White approximation
        term = (roughness_m / (3.7 * d_h)) + (5.74 / (reynolds ** 0.9))
        friction_f = 0.25 / (math.log10(term) ** 2)

    dyn_pressure_pa = 0.5 * _AIR_DENSITY_KG_M3 * (velocity ** 2)
    pressure_drop_pa = friction_f * (length_m / d_h) * dyn_pressure_pa

    vel_ok = velocity <= max_velocity
    drop_ok = pressure_drop_pa <= max_drop_pa
    return {
        "shape": shape,
        "area_m2": area_m2,
        "hydraulic_diameter_m": d_h,
        "equivalent_diameter_m": d_equiv,
        "velocity_m_s": velocity,
        "reynolds_number": reynolds,
        "friction_factor": friction_f,
        "pressure_drop_pa": pressure_drop_pa,
        "pressure_drop_pa_per_m": pressure_drop_pa / length_m if length_m > 0 else 0.0,
        "velocity_compliant": vel_ok,
        "pressure_drop_compliant": drop_ok,
        "all_checks_passed": vel_ok and drop_ok,
    }
