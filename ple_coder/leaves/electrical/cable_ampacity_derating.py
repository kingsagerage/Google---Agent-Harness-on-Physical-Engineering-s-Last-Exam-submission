"""Deterministic NEC 310.15 Cable Ampacity Derating & Voltage-Drop Checker (Theorem 36)."""

from __future__ import annotations

import math
from typing import Any

from ple_coder.leaves.electrical.voltage_drop import run as run_vdrop
from ple_coder.tree.schema import ContractError


def _nec_bundling_factor(n_ccc: int) -> float:
    if n_ccc <= 3:
        return 1.00
    if n_ccc <= 6:
        return 0.80
    if n_ccc <= 9:
        return 0.70
    if n_ccc <= 20:
        return 0.50
    if n_ccc <= 30:
        return 0.45
    if n_ccc <= 40:
        return 0.40
    return 0.35


def run(args: dict[str, Any]) -> dict[str, Any]:
    base_ampacity_a = float(args["base_ampacity_a"])
    load_current_a = float(args["load_current_a"])
    ambient_temp_c = float(args.get("ambient_temp_c", 30.0))
    insulation_rating_c = float(args.get("insulation_rating_c", 75.0))
    num_current_carrying = int(args.get("num_current_carrying", 3))
    continuous_load = bool(args.get("continuous_load", True))
    one_way_length_m = float(args["one_way_length_m"])
    conductor_area_mm2 = float(args["conductor_area_mm2"])
    system_voltage_v = float(args["system_voltage_v"])
    phases = int(args.get("phases", 3))
    material = str(args.get("material", "copper")).lower()
    max_drop_pct = float(args.get("max_drop_pct", 3.0))

    if base_ampacity_a <= 0.0 or load_current_a < 0.0 or num_current_carrying < 1:
        raise ContractError("base_ampacity_a > 0, load_current_a >= 0, num_current_carrying >= 1 required")
    if ambient_temp_c >= insulation_rating_c:
        raise ContractError(f"ambient_temp_c ({ambient_temp_c}) must be < insulation_rating_c ({insulation_rating_c})")

    f_temp = math.sqrt((insulation_rating_c - ambient_temp_c) / (insulation_rating_c - 30.0))
    f_bundle = _nec_bundling_factor(num_current_carrying)
    adjusted_ampacity_a = base_ampacity_a * f_temp * f_bundle
    required_ampacity_a = (1.25 if continuous_load else 1.0) * load_current_a
    ampacity_compliant = adjusted_ampacity_a >= required_ampacity_a

    vd = run_vdrop(
        {
            "current_a": load_current_a,
            "one_way_length_m": one_way_length_m,
            "conductor_area_mm2": conductor_area_mm2,
            "system_voltage_v": system_voltage_v,
            "phases": phases,
            "material": material,
            "max_drop_pct": max_drop_pct,
        }
    )

    return {
        "temp_correction_factor": f_temp,
        "bundling_adjustment_factor": f_bundle,
        "adjusted_ampacity_a": adjusted_ampacity_a,
        "required_ampacity_a": required_ampacity_a,
        "ampacity_dcr": required_ampacity_a / max(1e-9, adjusted_ampacity_a),
        "ampacity_compliant": ampacity_compliant,
        "voltage_drop_pct": vd["voltage_drop_pct"],
        "voltage_drop_compliant": vd["compliant"],
        "all_checks_passed": bool(ampacity_compliant and vd["compliant"]),
    }
