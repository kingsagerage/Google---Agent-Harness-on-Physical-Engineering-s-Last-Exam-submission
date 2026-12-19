"""Deterministic Fervo-Style Horizontal EGS Doublet Thermal-Hydraulic & Flexible Dispatch Leaf (Theorem 106).

Models a multi-stage stimulated horizontal Enhanced Geothermal System (EGS) doublet:
  - Sensible thermal extraction: Q_th = m_dot * c_p * (T_prod - T_inj)
  - Gringarten analytical fracture heat-transfer drawdown over lifetime tau_years:
      T_out(tau) = T_rock - (T_rock - T_inj) * erfc(lambda_r * A_f / (2 * m_dot * c_p * sqrt(alpha_r * tau)))
  - Binary Organic Rankine Cycle (ORC) conversion bounded strictly below Carnot efficiency
  - Wellbore Darcy-Weisbach frictional head loss + stimulated fracture impedance parasitic pumping
  - Flexible dispatch net electric ramp envelope [P_min_mw, P_max_mw] for 24/7 CFE data-center loads
"""

from __future__ import annotations

import math
from typing import Any

from ple_coder.tree.schema import ContractError


def _swamee_jain_f(re: float, rel_rough: float) -> float:
    if re <= 0.0:
        return 0.0
    if re < 2300.0:
        return 64.0 / max(re, 1e-6)
    term = rel_rough / 3.7 + 5.74 / (re ** 0.9)
    return 0.25 / (math.log10(max(term, 1e-12)) ** 2)


def run(args: dict[str, Any]) -> dict[str, Any]:
    mass_flow_kg_s = float(args["mass_flow_kg_s"])
    rock_temp_c = float(args["rock_temp_c"])
    injection_temp_c = float(args["injection_temp_c"])
    ambient_sink_temp_c = float(args.get("ambient_sink_temp_c", 20.0))
    cp_j_kg_k = float(args.get("cp_j_kg_k", 4186.0))
    rho_kg_m3 = float(args.get("rho_kg_m3", 920.0))
    mu_pa_s = float(args.get("mu_pa_s", 0.00018))
    well_length_m = float(args.get("well_length_m", 4500.0))  # measured depth (vertical + horizontal lateral)
    casing_id_m = float(args.get("casing_id_m", 0.20))
    roughness_m = float(args.get("roughness_m", 0.00015))
    reservoir_impedance_mpa_per_kg_s = float(args.get("reservoir_impedance_mpa_per_kg_s", 0.06))
    pump_efficiency = float(args.get("pump_efficiency", 0.78))
    carnot_utilization_factor = float(args.get("carnot_utilization_factor", 0.42))
    fracture_area_m2 = float(args.get("fracture_area_m2", 1_500_000.0))
    rock_conductivity_w_m_k = float(args.get("rock_conductivity_w_m_k", 2.8))
    rock_diffusivity_m2_s = float(args.get("rock_diffusivity_m2_s", 1.1e-6))
    project_years = float(args.get("project_years", 20.0))
    min_dispatch_flow_frac = float(args.get("min_dispatch_flow_frac", 0.45))
    max_dispatch_flow_frac = float(args.get("max_dispatch_flow_frac", 1.25))
    max_drawdown_c = float(args.get("max_drawdown_c", 25.0))

    if mass_flow_kg_s <= 0.0 or casing_id_m <= 0.0 or well_length_m <= 0.0 or fracture_area_m2 <= 0.0:
        raise ContractError("mass_flow_kg_s, casing_id_m, well_length_m, and fracture_area_m2 must be > 0")
    if rock_temp_c <= injection_temp_c or injection_temp_c <= ambient_sink_temp_c:
        raise ContractError("Require rock_temp_c > injection_temp_c > ambient_sink_temp_c")
    if not (0.1 <= pump_efficiency <= 1.0) or not (0.05 <= carnot_utilization_factor < 1.0):
        raise ContractError("Invalid pump_efficiency or carnot_utilization_factor")

    def _eval_operating_point(m_dot: float, t_prod_c: float) -> dict[str, float]:
        q_th_mw = (m_dot * cp_j_kg_k * (t_prod_c - injection_temp_c)) / 1e6
        t_prod_k = t_prod_c + 273.15
        t_sink_k = ambient_sink_temp_c + 273.15
        eta_carnot = 1.0 - (t_sink_k / t_prod_k)
        eta_orc = carnot_utilization_factor * eta_carnot
        gross_mw = q_th_mw * eta_orc

        # Two wells (injection + production) frictional drop + stimulated fracture impedance
        area_pipe = math.pi * (casing_id_m ** 2) / 4.0
        vol_flow_m3_s = m_dot / rho_kg_m3
        vel_m_s = vol_flow_m3_s / area_pipe
        re_num = (rho_kg_m3 * vel_m_s * casing_id_m) / max(mu_pa_s, 1e-9)
        f_darcy = _swamee_jain_f(re_num, roughness_m / casing_id_m)
        dp_wellbore_pa = 2.0 * f_darcy * (well_length_m / casing_id_m) * 0.5 * rho_kg_m3 * (vel_m_s ** 2)
        dp_reservoir_pa = reservoir_impedance_mpa_per_kg_s * m_dot * 1e6
        dp_total_pa = dp_wellbore_pa + dp_reservoir_pa
        pump_mw = (vol_flow_m3_s * dp_total_pa) / (pump_efficiency * 1e6)
        net_mw = gross_mw - pump_mw
        return {
            "q_th_mw": q_th_mw,
            "eta_carnot": eta_carnot,
            "eta_orc": eta_orc,
            "gross_mw": gross_mw,
            "pump_mw": pump_mw,
            "net_mw": net_mw,
            "dp_total_mpa": dp_total_pa / 1e6,
            "vel_m_s": vel_m_s,
        }

    # Initial design point (t = 0)
    init = _eval_operating_point(mass_flow_kg_s, rock_temp_c)

    # Gringarten analytical fracture thermal drawdown at t = project_years
    tau_sec = max(1.0, project_years * 365.25 * 86400.0)
    z_arg = (rock_conductivity_w_m_k * fracture_area_m2) / (
        2.0 * mass_flow_kg_s * cp_j_kg_k * math.sqrt(rock_diffusivity_m2_s * tau_sec)
    )
    t_end_c = rock_temp_c - (rock_temp_c - injection_temp_c) * math.erfc(z_arg)
    drawdown_c = rock_temp_c - t_end_c
    eol = _eval_operating_point(mass_flow_kg_s, t_end_c)

    # Flexible dispatch envelope (Fervo surface valve throttling [min_frac, max_frac])
    flex_min = _eval_operating_point(mass_flow_kg_s * min_dispatch_flow_frac, rock_temp_c)
    flex_max = _eval_operating_point(mass_flow_kg_s * max_dispatch_flow_frac, rock_temp_c)

    drawdown_ok = drawdown_c <= max_drawdown_c
    net_positive = init["net_mw"] > 0.0 and eol["net_mw"] > 0.0
    carnot_valid = init["eta_orc"] < init["eta_carnot"] and eol["eta_orc"] < eol["eta_carnot"]
    thermo_bounded = injection_temp_c <= t_end_c <= rock_temp_c

    return {
        "initial_thermal_mw": round(init["q_th_mw"], 4),
        "initial_gross_electric_mw": round(init["gross_mw"], 4),
        "initial_pump_parasitic_mw": round(init["pump_mw"], 4),
        "initial_net_electric_mw": round(init["net_mw"], 4),
        "eta_carnot": round(init["eta_carnot"], 5),
        "eta_orc": round(init["eta_orc"], 5),
        "total_pressure_drop_mpa": round(init["dp_total_mpa"], 4),
        "wellbore_velocity_m_s": round(init["vel_m_s"], 4),
        "eol_production_temp_c": round(t_end_c, 3),
        "thermal_drawdown_c": round(drawdown_c, 3),
        "eol_net_electric_mw": round(eol["net_mw"], 4),
        "flexible_dispatch_min_mw": round(flex_min["net_mw"], 4),
        "flexible_dispatch_max_mw": round(flex_max["net_mw"], 4),
        "dispatch_ramp_ratio": round(flex_max["net_mw"] / max(1e-6, flex_min["net_mw"]), 3),
        "drawdown_feasible": drawdown_ok,
        "carnot_bound_valid": carnot_valid,
        "thermo_bounded": thermo_bounded,
        "all_checks_passed": bool(drawdown_ok and net_positive and carnot_valid and thermo_bounded),
    }
