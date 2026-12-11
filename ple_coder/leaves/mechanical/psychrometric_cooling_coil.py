"""Deterministic Moist-Air Psychrometrics & Cooling-Coil Load / Condensate Leaf (Theorem 67)."""

from __future__ import annotations

import math
from typing import Any

from ple_coder.tree.schema import ContractError


def _sat_vapor_pressure_psi(temp_f: float) -> float:
    """Magnus-Tetens saturation vapor pressure in psia from dry-bulb temperature in F."""
    temp_c = (temp_f - 32.0) * 5.0 / 9.0
    p_kpa = 0.61078 * math.exp((17.2694 * temp_c) / (temp_c + 237.3))
    return p_kpa * 0.1450377377


def _air_state(temp_f: float, rh_pct: float, patm_psi: float) -> tuple[float, float]:
    p_ws = _sat_vapor_pressure_psi(temp_f)
    p_w = max(0.0, min(patm_psi * 0.99, (rh_pct / 100.0) * p_ws))
    w = 0.62198 * p_w / (patm_psi - p_w)
    h = 0.240 * temp_f + w * (1061.0 + 0.444 * temp_f)
    return w, h


def run(args: dict[str, Any]) -> dict[str, Any]:
    airflow_cfm = float(args["airflow_cfm"])
    entering_db_f = float(args["entering_db_f"])
    entering_rh_pct = float(args["entering_rh_pct"])
    leaving_db_f = float(args["leaving_db_f"])
    leaving_rh_pct = float(args.get("leaving_rh_pct", 90.0))
    atm_pressure_psi = float(args.get("atm_pressure_psi", 14.696))

    if airflow_cfm <= 0.0 or atm_pressure_psi <= 1.0:
        raise ContractError("airflow_cfm > 0 and atm_pressure_psi > 1.0 required")
    if not (0.0 <= entering_rh_pct <= 100.0) or not (0.0 <= leaving_rh_pct <= 100.0):
        raise ContractError("Relative humidity percentages must lie in [0, 100]")
    if leaving_db_f > entering_db_f:
        raise ContractError("leaving_db_f must be <= entering_db_f for cooling coil")

    w_in, h_in = _air_state(entering_db_f, entering_rh_pct, atm_pressure_psi)
    w_out, h_out = _air_state(leaving_db_f, leaving_rh_pct, atm_pressure_psi)
    # Cooling coil cannot add moisture: clamp w_out <= w_in
    if w_out > w_in:
        w_out = w_in
        h_out = 0.240 * leaving_db_f + w_out * (1061.0 + 0.444 * leaving_db_f)

    q_sensible_btuh = 1.08 * airflow_cfm * (entering_db_f - leaving_db_f)
    q_total_btuh = max(q_sensible_btuh, 4.5 * airflow_cfm * max(0.0, h_in - h_out))
    q_latent_btuh = max(0.0, q_total_btuh - q_sensible_btuh)
    total_tons = q_total_btuh / 12_000.0
    shr = (q_sensible_btuh / q_total_btuh) if q_total_btuh > 0.0 else 1.0
    # Condensate: lb_water/hr = 4.5 * cfm * (w_in - w_out); 1 GPM water = 500 lb/hr
    condensate_lb_hr = 4.5 * airflow_cfm * max(0.0, w_in - w_out)
    condensate_gpm = condensate_lb_hr / 500.0

    return {
        "entering_humidity_ratio": w_in,
        "leaving_humidity_ratio": w_out,
        "entering_enthalpy_btu_lb": h_in,
        "leaving_enthalpy_btu_lb": h_out,
        "sensible_load_btuh": q_sensible_btuh,
        "latent_load_btuh": q_latent_btuh,
        "total_load_btuh": q_total_btuh,
        "total_cooling_tons": total_tons,
        "sensible_heat_ratio": shr,
        "condensate_gpm": condensate_gpm,
    }
