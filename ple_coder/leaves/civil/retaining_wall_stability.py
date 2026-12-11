"""Deterministic Cantilever Retaining Wall / Shoring Rankine Stability & Bearing Checker (Theorem 68)."""

from __future__ import annotations

import math
from typing import Any

from ple_coder.tree.schema import ContractError


def run(args: dict[str, Any]) -> dict[str, Any]:
    wall_height_ft = float(args["wall_height_ft"])
    base_width_ft = float(args["base_width_ft"])
    backfill_unit_weight_pcf = float(args["backfill_unit_weight_pcf"])
    friction_angle_deg = float(args["friction_angle_deg"])
    total_vertical_weight_plf = float(args["total_vertical_weight_plf"])
    resisting_moment_ft_lb_per_ft = float(args["resisting_moment_ft_lb_per_ft"])
    allowable_bearing_psf = float(args["allowable_bearing_psf"])
    surcharge_psf = float(args.get("surcharge_psf", 0.0))
    base_friction_coeff = float(args.get("base_friction_coeff", 0.45))
    min_fs_sliding = float(args.get("min_fs_sliding", 1.5))
    min_fs_overturning = float(args.get("min_fs_overturning", 2.0))

    if wall_height_ft <= 0.0 or base_width_ft <= 0.0 or backfill_unit_weight_pcf <= 0.0:
        raise ContractError("wall_height_ft, base_width_ft, and backfill_unit_weight_pcf must be > 0")
    if not (5.0 <= friction_angle_deg <= 50.0) or total_vertical_weight_plf <= 0.0 or allowable_bearing_psf <= 0.0:
        raise ContractError("friction_angle_deg in [5, 50], total_vertical_weight_plf > 0, allowable_bearing_psf > 0 required")

    phi_rad = math.radians(friction_angle_deg)
    ka = math.tan(math.pi / 4.0 - 0.5 * phi_rad) ** 2
    kp = math.tan(math.pi / 4.0 + 0.5 * phi_rad) ** 2

    pa_soil_plf = 0.5 * ka * backfill_unit_weight_pcf * (wall_height_ft ** 2)
    pa_surcharge_plf = ka * surcharge_psf * wall_height_ft
    pa_total_plf = pa_soil_plf + pa_surcharge_plf

    overturning_moment = pa_soil_plf * (wall_height_ft / 3.0) + pa_surcharge_plf * (wall_height_ft / 2.0)
    resisting_sliding = base_friction_coeff * total_vertical_weight_plf

    fs_sliding = resisting_sliding / pa_total_plf if pa_total_plf > 0.0 else math.inf
    fs_overturning = resisting_moment_ft_lb_per_ft / overturning_moment if overturning_moment > 0.0 else math.inf

    x_bar = (resisting_moment_ft_lb_per_ft - overturning_moment) / total_vertical_weight_plf
    eccentricity_ft = 0.5 * base_width_ft - x_bar
    middle_third_ok = abs(eccentricity_ft) <= (base_width_ft / 6.0)

    if middle_third_ok:
        q_max_psf = (total_vertical_weight_plf / base_width_ft) * (1.0 + 6.0 * abs(eccentricity_ft) / base_width_ft)
        q_min_psf = (total_vertical_weight_plf / base_width_ft) * (1.0 - 6.0 * abs(eccentricity_ft) / base_width_ft)
    else:
        eff_len = max(1e-6, 3.0 * (0.5 * base_width_ft - abs(eccentricity_ft)))
        q_max_psf = (2.0 * total_vertical_weight_plf) / eff_len
        q_min_psf = 0.0

    bearing_dcr = q_max_psf / allowable_bearing_psf
    sliding_passed = fs_sliding >= min_fs_sliding
    overturning_passed = fs_overturning >= min_fs_overturning
    bearing_passed = q_max_psf <= allowable_bearing_psf

    return {
        "ka": ka,
        "kp": kp,
        "active_thrust_plf": pa_total_plf,
        "overturning_moment_ft_lb_per_ft": overturning_moment,
        "fs_sliding": fs_sliding,
        "fs_overturning": fs_overturning,
        "eccentricity_ft": eccentricity_ft,
        "middle_third_ok": middle_third_ok,
        "q_max_psf": q_max_psf,
        "q_min_psf": q_min_psf,
        "bearing_dcr": bearing_dcr,
        "sliding_passed": sliding_passed,
        "overturning_passed": overturning_passed,
        "bearing_passed": bearing_passed,
        "all_checks_passed": sliding_passed and overturning_passed and middle_third_ok and bearing_passed,
    }
