"""Deterministic conductor voltage-drop leaf (NEC Informational Note 210.19 / 215.2).

Computes single-phase or three-phase voltage drop using conductor DC/AC resistance per
length and checks against standard NEC branch (3%) or combined feeder+branch (5%) limits.
"""

from __future__ import annotations

import math
from typing import Any

from ple_coder.tree.schema import ContractError

# Approximate resistivity rho at 75 C in ohm * mm^2 / m (copper & aluminum).
_RESISTIVITY_OHM_MM2_PER_M: dict[str, float] = {
    "copper": 0.0214,
    "aluminum": 0.0352,
}


def run(args: dict[str, Any]) -> dict[str, Any]:
    current_a = float(args["current_a"])
    length_m = float(args["one_way_length_m"])
    area_mm2 = float(args["conductor_area_mm2"])
    system_voltage_v = float(args["system_voltage_v"])
    phases = int(args["phases"])
    material = str(args.get("material", "copper")).lower()
    power_factor = float(args.get("power_factor", 1.0))
    max_drop_pct = float(args.get("max_drop_pct", 3.0))

    if phases not in (1, 3):
        raise ContractError(f"phases must be 1 or 3, got {phases}")
    if material not in _RESISTIVITY_OHM_MM2_PER_M:
        raise ContractError(f"material must be 'copper' or 'aluminum', got {material!r}")
    if area_mm2 <= 0 or system_voltage_v <= 0 or length_m < 0 or current_a < 0:
        raise ContractError("Physical quantities must be strictly positive (length/current >= 0)")
    if not (0.0 < power_factor <= 1.0):
        raise ContractError(f"power_factor must be in (0, 1], got {power_factor}")

    rho = _RESISTIVITY_OHM_MM2_PER_M[material]
    r_one_way = rho * length_m / area_mm2
    phase_factor = 2.0 if phases == 1 else math.sqrt(3.0)
    voltage_drop_v = phase_factor * current_a * r_one_way * power_factor
    voltage_drop_pct = 100.0 * voltage_drop_v / system_voltage_v
    compliant = voltage_drop_pct <= max_drop_pct

    return {
        "voltage_drop_v": voltage_drop_v,
        "voltage_drop_pct": voltage_drop_pct,
        "max_drop_pct": max_drop_pct,
        "compliant": compliant,
        "margin_pct": max_drop_pct - voltage_drop_pct,
        "one_way_resistance_ohm": r_one_way,
        "material": material,
        "phases": phases,
    }
