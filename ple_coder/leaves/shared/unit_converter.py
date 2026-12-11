"""Deterministic physical unit conversion leaf with strict dimensional safety checks.

Raises ContractError on unknown units or cross-dimension conversions (e.g., length -> force)
per Theorem 2's non-harmfulness contract guard.
"""

from __future__ import annotations

from typing import Any

from ple_coder.tree.schema import ContractError

# Linear conversion factors to canonical SI base unit per physical dimension.
_DIMENSIONS: dict[str, dict[str, float]] = {
    "length": {
        "m": 1.0,
        "mm": 1e-3,
        "cm": 1e-2,
        "km": 1e3,
        "in": 0.0254,
        "ft": 0.3048,
        "yd": 0.9144,
    },
    "area": {
        "m2": 1.0,
        "mm2": 1e-6,
        "cm2": 1e-4,
        "in2": 0.00064516,
        "ft2": 0.09290304,
    },
    "force": {
        "N": 1.0,
        "kN": 1e3,
        "lbf": 4.4482216152605,
        "kip": 4448.2216152605,
    },
    "pressure": {
        "Pa": 1.0,
        "kPa": 1e3,
        "MPa": 1e6,
        "GPa": 1e9,
        "psi": 6894.757293168,
        "ksi": 6894757.293168,
        "psf": 47.88025898033584,
        "bar": 1e5,
    },
    "power": {
        "W": 1.0,
        "kW": 1e3,
        "MW": 1e6,
        "hp": 745.6998715822702,
        "BTU/h": 0.2930710701722222,
        "ton_ref": 3516.852842066667,
    },
    "flow_rate": {
        "m3/s": 1.0,
        "L/s": 1e-3,
        "cfm": 0.0004719474432,
        "gpm": 6.30901964e-5,
    },
}

_UNIT_TO_DIM: dict[str, str] = {
    unit: dim for dim, table in _DIMENSIONS.items() for unit in table
}
_TEMP_UNITS = {"C", "F", "K"}


def _convert_temperature(value: float, from_unit: str, to_unit: str) -> float:
    if from_unit == "C":
        kelvin = value + 273.15
    elif from_unit == "F":
        kelvin = (value - 32.0) * 5.0 / 9.0 + 273.15
    elif from_unit == "K":
        kelvin = value
    else:
        raise ContractError(f"Unsupported temperature unit {from_unit!r}")

    if kelvin < 0.0:
        raise ContractError(f"Physically impossible temperature below 0 K: {kelvin:.4f} K")

    if to_unit == "C":
        return kelvin - 273.15
    if to_unit == "F":
        return (kelvin - 273.15) * 9.0 / 5.0 + 32.0
    return kelvin


def run(args: dict[str, Any]) -> dict[str, Any]:
    value = float(args["value"])
    from_unit = str(args["from_unit"])
    to_unit = str(args["to_unit"])

    if from_unit in _TEMP_UNITS or to_unit in _TEMP_UNITS:
        if from_unit not in _TEMP_UNITS or to_unit not in _TEMP_UNITS:
            raise ContractError(
                f"Dimensional mismatch: cannot convert temperature unit {from_unit!r} to {to_unit!r}"
            )
        converted = _convert_temperature(value, from_unit, to_unit)
        return {
            "dimension": "temperature",
            "input_value": value,
            "from_unit": from_unit,
            "to_unit": to_unit,
            "converted_value": converted,
        }

    dim_from = _UNIT_TO_DIM.get(from_unit)
    dim_to = _UNIT_TO_DIM.get(to_unit)
    if dim_from is None:
        raise ContractError(f"Unknown source unit: {from_unit!r}")
    if dim_to is None:
        raise ContractError(f"Unknown target unit: {to_unit!r}")
    if dim_from != dim_to:
        raise ContractError(
            f"Dimensional mismatch: {from_unit!r} ({dim_from}) cannot convert to {to_unit!r} ({dim_to})"
        )

    si_value = value * _DIMENSIONS[dim_from][from_unit]
    converted = si_value / _DIMENSIONS[dim_to][to_unit]
    return {
        "dimension": dim_from,
        "input_value": value,
        "from_unit": from_unit,
        "to_unit": to_unit,
        "converted_value": converted,
        "si_value": si_value,
    }
