"""Compiled 3-step deterministic macro-leaf (Theorem 8 demonstration):

    shared.unit_converter (length_ft -> length_m)
      -> domains.electrical.voltage_drop (NEC compliance calculation)
      -> verify.safety_gate_checker (hard safety-gate S_x indicator)

All internal handoffs execute deterministically in Python with zero LLM glue errors.
"""

from __future__ import annotations

from typing import Any

from ple_coder.tree.composition import CompositeMacroLeaf, MacroLeafStep


def build_imperial_electrical_check_macro() -> CompositeMacroLeaf:
    """Return a 3-step CompositeMacroLeaf converting Imperial run length and checking NEC drop."""
    steps = [
        MacroLeafStep(
            leaf_id="shared.unit_converter",
            output_key="length_si",
            arg_builder=lambda entry, _: {
                "value": entry["one_way_length_ft"],
                "from_unit": "ft",
                "to_unit": "m",
            },
        ),
        MacroLeafStep(
            leaf_id="domains.electrical.voltage_drop",
            output_key="vdrop",
            arg_builder=lambda entry, prev: {
                "current_a": entry["current_a"],
                "one_way_length_m": prev["length_si"]["converted_value"],
                "conductor_area_mm2": entry["conductor_area_mm2"],
                "system_voltage_v": entry["system_voltage_v"],
                "phases": entry["phases"],
                "material": entry.get("material", "copper"),
                "power_factor": entry.get("power_factor", 1.0),
                "max_drop_pct": entry.get("max_drop_pct", 3.0),
            },
        ),
        MacroLeafStep(
            leaf_id="verify.safety_gate_checker",
            output_key="gate",
            arg_builder=lambda entry, prev: {
                "checks": [
                    {
                        "name": "nec_voltage_drop_pct",
                        "actual": prev["vdrop"]["voltage_drop_pct"],
                        "limit": prev["vdrop"]["max_drop_pct"],
                        "operator": "<=",
                        "unit": "%",
                    }
                ]
            },
        ),
    ]

    def _format_final(_entry: dict[str, Any], out: dict[str, dict[str, Any]]) -> dict[str, Any]:
        return {
            "one_way_length_m": out["length_si"]["converted_value"],
            "voltage_drop_v": out["vdrop"]["voltage_drop_v"],
            "voltage_drop_pct": out["vdrop"]["voltage_drop_pct"],
            "safety_gate_passed": out["gate"]["safety_gate_passed"],
            "safety_gate_indicator": out["gate"]["safety_gate_indicator"],
            "margin_pct": out["vdrop"]["margin_pct"],
        }

    return CompositeMacroLeaf(
        macro_id="macros.imperial_electrical_check",
        steps=steps,
        final_formatter=_format_final,
    )
