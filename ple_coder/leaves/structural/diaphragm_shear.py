"""Deterministic SDI/AISI Roof Diaphragm Shear, Chord Force & Deflection Checker (Theorem 34).

Computes exact factored unit diaphragm shear, chord tension/compression force, flexural and
shear-web diaphragm deflection, and combined unity DCR for rectangular steel-deck diaphragms.
"""

from __future__ import annotations

from typing import Any

from ple_coder.tree.schema import ContractError


def run(args: dict[str, Any]) -> dict[str, Any]:
    span_ft = float(args["span_ft"])
    depth_ft = float(args["depth_ft"])
    uniform_load_plf = float(args["uniform_load_plf"])
    nominal_shear_plf = float(args["nominal_shear_plf"])
    phi_shear = float(args.get("phi_shear", 0.70))
    chord_area_in2 = float(args.get("chord_area_in2", 4.0))
    chord_allowable_kips = float(args.get("chord_allowable_kips", 100.0))
    g_prime_kip_per_in = float(args.get("g_prime_kip_per_in", 25.0))
    e_ksi = float(args.get("youngs_modulus_ksi", 29000.0))
    allowable_drift_in = float(args.get("allowable_drift_in", 1.5))

    if span_ft <= 0.0 or depth_ft <= 0.0 or uniform_load_plf < 0.0:
        raise ContractError("span_ft and depth_ft must be > 0 and uniform_load_plf >= 0")
    if nominal_shear_plf <= 0.0 or not (0.1 <= phi_shear <= 1.0):
        raise ContractError("nominal_shear_plf must be > 0 and phi_shear in [0.1, 1.0]")
    if chord_area_in2 <= 0.0 or chord_allowable_kips <= 0.0 or g_prime_kip_per_in <= 0.0 or e_ksi <= 0.0 or allowable_drift_in <= 0.0:
        raise ContractError("Stiffness, area, and allowable capacities must be strictly positive")

    # End reaction (lbs) & maximum unit shear (plf)
    v_max_lb = 0.5 * uniform_load_plf * span_ft
    q_max_plf = v_max_lb / depth_ft
    design_shear_capacity_plf = phi_shear * nominal_shear_plf
    shear_dcr = q_max_plf / design_shear_capacity_plf

    # Maximum midspan moment (ft-lb) -> chord force (kips)
    m_max_ft_lb = uniform_load_plf * (span_ft ** 2) / 8.0
    chord_force_kips = (m_max_ft_lb / depth_ft) / 1000.0
    chord_dcr = chord_force_kips / chord_allowable_kips

    # Coupled SDI DDM04 midspan diaphragm deflection (flexural + web shear)
    depth_in = 12.0 * depth_ft
    span_in = 12.0 * span_ft
    w_kip_per_in = uniform_load_plf / 12000.0
    i_eff_in4 = 0.5 * chord_area_in2 * (depth_in ** 2)
    delta_flex_in = (5.0 * w_kip_per_in * (span_in ** 4)) / (384.0 * e_ksi * i_eff_in4)
    delta_web_in = ((uniform_load_plf / 1000.0) * (span_ft ** 2)) / (8.0 * g_prime_kip_per_in * depth_ft)
    delta_total_in = delta_flex_in + delta_web_in
    drift_dcr = delta_total_in / allowable_drift_in

    max_dcr = max(shear_dcr, chord_dcr, drift_dcr)
    return {
        "end_reaction_kips": v_max_lb / 1000.0,
        "max_unit_shear_plf": q_max_plf,
        "design_shear_capacity_plf": design_shear_capacity_plf,
        "shear_dcr": shear_dcr,
        "chord_force_kips": chord_force_kips,
        "chord_dcr": chord_dcr,
        "delta_flex_in": delta_flex_in,
        "delta_web_in": delta_web_in,
        "delta_total_in": delta_total_in,
        "drift_dcr": drift_dcr,
        "max_dcr": max_dcr,
        "all_checks_passed": bool(max_dcr <= 1.0),
    }
