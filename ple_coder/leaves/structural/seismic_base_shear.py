"""Deterministic ASCE 7 Equivalent Lateral Force (ELF) Seismic Base Shear & Diaphragm Force Leaf (Theorem 57)."""

from __future__ import annotations

from typing import Any

from ple_coder.tree.schema import ContractError


def run(args: dict[str, Any]) -> dict[str, Any]:
    sds = float(args["sds"])
    sd1 = float(args["sd1"])
    r_factor = float(args["r_factor"])
    importance_ie = float(args.get("importance_ie", 1.0))
    period_t_sec = float(args["period_t_sec"])
    tl_sec = float(args.get("tl_sec", 8.0))
    story_weights_kips = [float(w) for w in args["story_weights_kips"]]
    story_heights_ft = [float(h) for h in args["story_heights_ft"]]

    if sds <= 0.0 or sd1 <= 0.0 or r_factor <= 0.0 or importance_ie <= 0.0 or period_t_sec <= 0.0:
        raise ContractError("sds, sd1, r_factor, importance_ie, and period_t_sec must be > 0")
    if not story_weights_kips or len(story_weights_kips) != len(story_heights_ft):
        raise ContractError("story_weights_kips and story_heights_ft must be non-empty equal-length lists")
    if any(w <= 0.0 for w in story_weights_kips) or any(h <= 0.0 for h in story_heights_ft):
        raise ContractError("All story weights and heights must be > 0")

    cs_raw = sds / (r_factor / importance_ie)
    if period_t_sec <= tl_sec:
        cs_max = sd1 / (period_t_sec * (r_factor / importance_ie))
    else:
        cs_max = (sd1 * tl_sec) / ((period_t_sec ** 2) * (r_factor / importance_ie))
    cs_min = max(0.044 * sds * importance_ie, 0.01)
    cs = max(cs_min, min(cs_raw, cs_max))

    total_weight_kips = sum(story_weights_kips)
    base_shear_kips = cs * total_weight_kips

    # ASCE 7-22 Section 12.8.3 exponent k
    if period_t_sec <= 0.5:
        k_exp = 1.0
    elif period_t_sec >= 2.5:
        k_exp = 2.0
    else:
        k_exp = 1.0 + 0.5 * (period_t_sec - 0.5)

    whk = [w * (h ** k_exp) for w, h in zip(story_weights_kips, story_heights_ft)]
    sum_whk = sum(whk)
    cvx = [val / sum_whk for val in whk]
    story_forces_kips = [c * base_shear_kips for c in cvx]

    # Story diaphragm forces F_px (ASCE 7 Section 12.10.1.1) ordered bottom-to-top
    n = len(story_weights_kips)
    diaphragm_forces_kips: list[float] = []
    for i in range(n):
        sum_f_above = sum(story_forces_kips[i:])
        sum_w_above = sum(story_weights_kips[i:])
        w_px = story_weights_kips[i]
        fpx_raw = (sum_f_above / sum_w_above) * w_px
        fpx_min = 0.2 * sds * importance_ie * w_px
        fpx_max = 0.4 * sds * importance_ie * w_px
        diaphragm_forces_kips.append(max(fpx_min, min(fpx_raw, fpx_max)))

    equilibrium_error_kips = abs(sum(story_forces_kips) - base_shear_kips)
    return {
        "cs": cs,
        "cs_min": cs_min,
        "cs_max": cs_max,
        "k_exponent": k_exp,
        "total_weight_kips": total_weight_kips,
        "base_shear_kips": base_shear_kips,
        "cvx": cvx,
        "story_forces_kips": story_forces_kips,
        "diaphragm_forces_kips": diaphragm_forces_kips,
        "equilibrium_error_kips": equilibrium_error_kips,
    }
