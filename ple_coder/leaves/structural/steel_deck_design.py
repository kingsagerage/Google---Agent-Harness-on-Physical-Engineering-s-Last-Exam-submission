"""Deterministic Steel Roof Deck Gravity, Uplift & Diaphragm Shear Checker (SDI/AISI).

Evaluates steel roof deck panel compliance across gravity bending, live-load deflection,
wind uplift, diaphragm unit shear, and installed zone cost.
"""

from __future__ import annotations

from typing import Any

from ple_coder.tree.schema import ContractError


def run(args: dict[str, Any]) -> dict[str, Any]:
    joist_spacing_ft = float(args["joist_spacing_ft"])
    gravity_load_psf = float(args["gravity_load_psf"])
    live_load_psf = float(args.get("live_load_psf", 20.0))
    uplift_load_psf = float(args.get("uplift_load_psf", 0.0))
    diaphragm_shear_plf = float(args.get("diaphragm_shear_plf", 0.0))
    moment_capacity_ft_lb_per_ft = float(args["moment_capacity_ft_lb_per_ft"])
    moment_of_inertia_in4_per_ft = float(args["moment_of_inertia_in4_per_ft"])
    design_shear_capacity_plf = float(args["design_shear_capacity_plf"])
    uplift_capacity_psf = float(args.get("uplift_capacity_psf", 60.0))
    span_condition = str(args.get("span_condition", "triple")).lower()
    deflection_limit_ratio = float(args.get("deflection_limit_ratio", 240.0))
    zone_area_sf = float(args.get("zone_area_sf", 1000.0))
    unit_cost_usd_per_sf = float(args.get("unit_cost_usd_per_sf", 3.50))

    if joist_spacing_ft <= 0.0 or moment_capacity_ft_lb_per_ft <= 0.0 or moment_of_inertia_in4_per_ft <= 0.0 or design_shear_capacity_plf <= 0.0:
        raise ContractError("Span, moment capacity, inertia, and shear capacity must be strictly positive")
    if span_condition not in ("single", "double", "triple"):
        raise ContractError(f"span_condition must be single|double|triple, got {span_condition!r}")

    # Standard SDI continuous-span moment & deflection coefficients
    m_denom = {"single": 8.0, "double": 8.0, "triple": 10.0}[span_condition]
    defl_coeff = {"single": 5.0 / 384.0, "double": 1.0 / 185.0, "triple": 1.0 / 145.0}[span_condition]

    m_demand = gravity_load_psf * (joist_spacing_ft ** 2) / m_denom
    bending_dcr = m_demand / moment_capacity_ft_lb_per_ft

    e_psi = 29_500_000.0
    l_in = 12.0 * joist_spacing_ft
    w_lb_per_in = live_load_psf / 12.0
    defl_in = defl_coeff * w_lb_per_in * (l_in ** 4) / (e_psi * moment_of_inertia_in4_per_ft)
    defl_limit_in = l_in / deflection_limit_ratio
    deflection_dcr = defl_in / defl_limit_in

    shear_dcr = diaphragm_shear_plf / design_shear_capacity_plf
    uplift_dcr = uplift_load_psf / max(1e-6, uplift_capacity_psf) if uplift_load_psf > 0.0 else 0.0
    max_dcr = max(bending_dcr, deflection_dcr, shear_dcr, uplift_dcr)

    return {
        "moment_demand_ft_lb_per_ft": m_demand,
        "bending_dcr": bending_dcr,
        "live_deflection_in": defl_in,
        "allowable_deflection_in": defl_limit_in,
        "deflection_dcr": deflection_dcr,
        "shear_dcr": shear_dcr,
        "uplift_dcr": uplift_dcr,
        "max_dcr": max_dcr,
        "zone_installed_cost_usd": zone_area_sf * unit_cost_usd_per_sf,
        "all_checks_passed": bool(max_dcr <= 1.0),
    }
