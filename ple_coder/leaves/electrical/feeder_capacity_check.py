"""Deterministic Feeder Hosting Capacity, Thermal Limit & IEEE 1547 Voltage-Rise Checker (Theorem 52)."""

from __future__ import annotations

import math
from typing import Any

from ple_coder.tree.schema import ContractError


def run(args: dict[str, Any]) -> dict[str, Any]:
    active_power_kw = float(args["active_power_kw"])
    system_voltage_kv = float(args["system_voltage_kv"])
    feeder_resistance_ohm = float(args["feeder_resistance_ohm"])
    feeder_reactance_ohm = float(args["feeder_reactance_ohm"])
    feeder_rated_ampacity_a = float(args["feeder_rated_ampacity_a"])
    reactive_power_kvar = float(args.get("reactive_power_kvar", 0.0))
    existing_load_kw = float(args.get("existing_load_kw", 0.0))
    max_voltage_rise_pct = float(args.get("max_voltage_rise_pct", 3.0))

    if system_voltage_kv <= 0.0 or feeder_rated_ampacity_a <= 0.0:
        raise ContractError("system_voltage_kv and feeder_rated_ampacity_a must be > 0")
    if feeder_resistance_ohm < 0.0 or feeder_reactance_ohm < 0.0 or max_voltage_rise_pct <= 0.0:
        raise ContractError("impedance values must be >= 0 and max_voltage_rise_pct > 0")

    net_active_kw = active_power_kw - existing_load_kw
    apparent_kva = math.hypot(net_active_kw, reactive_power_kvar)
    v_ll_v = system_voltage_kv * 1000.0
    net_current_a = (apparent_kva * 1000.0) / (math.sqrt(3.0) * v_ll_v)
    thermal_dcr = net_current_a / feeder_rated_ampacity_a

    # IEEE 1547 steady-state voltage rise: dV% = 100 * (P*R + Q*X) / V_LL^2
    # With P in kW, Q in kVAR, V_LL in kV -> (P*1e3*R + Q*1e3*X) / (V_kV*1e3)^2 = (P*R + Q*X) / (1000 * V_kV^2)
    voltage_rise_pct = 100.0 * ((net_active_kw * feeder_resistance_ohm + reactive_power_kvar * feeder_reactance_ohm) / (1000.0 * (system_voltage_kv ** 2)))
    voltage_dcr = abs(voltage_rise_pct) / max_voltage_rise_pct

    thermal_passed = net_current_a <= feeder_rated_ampacity_a
    voltage_passed = abs(voltage_rise_pct) <= max_voltage_rise_pct

    # Maximum active power hosting limit at current Q and existing load
    thermal_max_kva = (math.sqrt(3.0) * v_ll_v * feeder_rated_ampacity_a) / 1000.0
    if feeder_resistance_ohm > 0.0:
        v_budget_term = (max_voltage_rise_pct / 100.0) * 1000.0 * (system_voltage_kv ** 2) - reactive_power_kvar * feeder_reactance_ohm
        voltage_limited_net_kw = max(0.0, v_budget_term / feeder_resistance_ohm)
    else:
        voltage_limited_net_kw = thermal_max_kva
    hosting_capacity_kw = existing_load_kw + min(thermal_max_kva, voltage_limited_net_kw)

    return {
        "net_active_kw": net_active_kw,
        "apparent_kva": apparent_kva,
        "net_current_a": net_current_a,
        "thermal_dcr": thermal_dcr,
        "voltage_rise_pct": voltage_rise_pct,
        "voltage_dcr": voltage_dcr,
        "max_dcr": max(thermal_dcr, voltage_dcr),
        "estimated_hosting_capacity_kw": hosting_capacity_kw,
        "thermal_passed": thermal_passed,
        "voltage_passed": voltage_passed,
        "all_checks_passed": thermal_passed and voltage_passed,
    }
