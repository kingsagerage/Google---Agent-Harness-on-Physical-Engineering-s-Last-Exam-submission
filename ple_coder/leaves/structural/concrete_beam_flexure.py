"""Deterministic ACI 318 Singly-Reinforced Rectangular Concrete Beam Flexure & Shear Checker (Theorem 58)."""

from __future__ import annotations

import math
from typing import Any

from ple_coder.tree.schema import ContractError


def run(args: dict[str, Any]) -> dict[str, Any]:
    width_in = float(args["width_in"])
    eff_depth_in = float(args["eff_depth_in"])
    fc_psi = float(args["fc_psi"])
    fy_psi = float(args["fy_psi"])
    steel_area_in2 = float(args["steel_area_in2"])
    mu_kip_ft = float(args["mu_kip_ft"])
    vu_kips = float(args.get("vu_kips", 0.0))
    lambda_lw = float(args.get("lambda_lw", 1.0))

    if width_in <= 0.0 or eff_depth_in <= 0.0 or fc_psi <= 0.0 or fy_psi <= 0.0 or steel_area_in2 <= 0.0:
        raise ContractError("Geometry, material strengths, and steel_area_in2 must be > 0")
    if mu_kip_ft < 0.0 or vu_kips < 0.0 or not (0.75 <= lambda_lw <= 1.0):
        raise ContractError("mu_kip_ft >= 0, vu_kips >= 0, and lambda_lw in [0.75, 1.0] required")

    # ACI 318 beta1 factor
    if fc_psi <= 4000.0:
        beta1 = 0.85
    else:
        beta1 = max(0.65, 0.85 - 0.05 * ((fc_psi - 4000.0) / 1000.0))

    a_in = (steel_area_in2 * fy_psi) / (0.85 * fc_psi * width_in)
    c_in = a_in / beta1
    eps_t = 0.003 * (eff_depth_in - c_in) / c_in
    eps_ty = fy_psi / 29_000_000.0

    # ACI 318-19 Table 21.2.2 phi factor for flexure
    if eps_t >= eps_ty + 0.003:
        phi_flex = 0.90
        tension_controlled = True
    elif eps_t <= eps_ty:
        phi_flex = 0.65
        tension_controlled = False
    else:
        phi_flex = 0.65 + 0.25 * ((eps_t - eps_ty) / 0.003)
        tension_controlled = False

    mn_kip_ft = (steel_area_in2 * fy_psi * (eff_depth_in - 0.5 * a_in)) / 12_000.0
    phi_mn_kip_ft = phi_flex * mn_kip_ft

    # ACI 318 minimum flexural reinforcement As,min
    as_min_in2 = max(
        (3.0 * math.sqrt(fc_psi) / fy_psi) * width_in * eff_depth_in,
        (200.0 / fy_psi) * width_in * eff_depth_in,
    )

    # Concrete one-way shear capacity phi*Vc (kips)
    vc_kips = (2.0 * lambda_lw * math.sqrt(fc_psi) * width_in * eff_depth_in) / 1000.0
    phi_vc_kips = 0.75 * vc_kips

    flexure_dcr = mu_kip_ft / phi_mn_kip_ft if phi_mn_kip_ft > 0.0 else math.inf
    shear_vc_dcr = vu_kips / phi_vc_kips if phi_vc_kips > 0.0 else math.inf
    as_min_passed = steel_area_in2 >= as_min_in2
    flexure_passed = flexure_dcr <= 1.0
    shear_unreinforced_ok = vu_kips <= phi_vc_kips

    return {
        "beta1": beta1,
        "a_in": a_in,
        "c_in": c_in,
        "tensile_strain_eps_t": eps_t,
        "tension_controlled": tension_controlled,
        "phi_flexure": phi_flex,
        "mn_kip_ft": mn_kip_ft,
        "phi_mn_kip_ft": phi_mn_kip_ft,
        "as_min_in2": as_min_in2,
        "as_min_passed": as_min_passed,
        "flexure_dcr": flexure_dcr,
        "phi_vc_kips": phi_vc_kips,
        "shear_vc_dcr": shear_vc_dcr,
        "flexure_passed": flexure_passed,
        "shear_unreinforced_ok": shear_unreinforced_ok,
        "all_checks_passed": flexure_passed and as_min_passed and tension_controlled,
    }
