"""Deterministic Spread-Footing Elastic + 1D Clay Consolidation Settlement Calculator (Theorem 38)."""

from __future__ import annotations

import math
from typing import Any

from ple_coder.tree.schema import ContractError


def run(args: dict[str, Any]) -> dict[str, Any]:
    footing_width_m = float(args["footing_width_m"])
    net_bearing_kpa = float(args["net_bearing_kpa"])
    clay_thickness_m = float(args["clay_thickness_m"])
    initial_void_ratio = float(args["initial_void_ratio"])
    compression_index_cc = float(args["compression_index_cc"])
    recompression_index_cr = float(args.get("recompression_index_cr", compression_index_cc * 0.2))
    initial_eff_stress_kpa = float(args["initial_eff_stress_kpa"])
    preconsolidation_kpa = float(args.get("preconsolidation_kpa", initial_eff_stress_kpa))
    stress_increment_kpa = float(args["stress_increment_kpa"])
    elastic_modulus_kpa = float(args.get("elastic_modulus_kpa", 15000.0))
    poisson_ratio = float(args.get("poisson_ratio", 0.35))
    shape_factor_is = float(args.get("shape_factor_is", 0.88))
    allowable_settlement_mm = float(args.get("allowable_settlement_mm", 25.4))

    if footing_width_m <= 0.0 or clay_thickness_m <= 0.0 or initial_eff_stress_kpa <= 0.0 or elastic_modulus_kpa <= 0.0:
        raise ContractError("Geometry, initial effective stress, and modulus must be strictly positive")
    if net_bearing_kpa < 0.0 or stress_increment_kpa < 0.0 or initial_void_ratio <= 0.0 or allowable_settlement_mm <= 0.0:
        raise ContractError("Pressures must be >= 0 and void ratio / allowable settlement > 0")
    if preconsolidation_kpa < initial_eff_stress_kpa:
        preconsolidation_kpa = initial_eff_stress_kpa

    # Immediate elastic settlement (m)
    s_elastic_m = (net_bearing_kpa * footing_width_m * (1.0 - poisson_ratio ** 2) * shape_factor_is) / elastic_modulus_kpa

    # 1D primary consolidation settlement (m) handling NC and OC clay regimes
    sigma_final = initial_eff_stress_kpa + stress_increment_kpa
    if stress_increment_kpa <= 0.0:
        s_consol_m = 0.0
    elif sigma_final <= preconsolidation_kpa:
        s_consol_m = (recompression_index_cr * clay_thickness_m / (1.0 + initial_void_ratio)) * math.log10(
            sigma_final / initial_eff_stress_kpa
        )
    else:
        s_oc = (recompression_index_cr * clay_thickness_m / (1.0 + initial_void_ratio)) * math.log10(
            preconsolidation_kpa / initial_eff_stress_kpa
        )
        s_nc = (compression_index_cc * clay_thickness_m / (1.0 + initial_void_ratio)) * math.log10(
            sigma_final / preconsolidation_kpa
        )
        s_consol_m = s_oc + s_nc

    s_total_mm = (s_elastic_m + s_consol_m) * 1000.0
    settlement_dcr = s_total_mm / allowable_settlement_mm

    return {
        "elastic_settlement_mm": s_elastic_m * 1000.0,
        "consolidation_settlement_mm": s_consol_m * 1000.0,
        "total_settlement_mm": s_total_mm,
        "allowable_settlement_mm": allowable_settlement_mm,
        "settlement_dcr": settlement_dcr,
        "overconsolidation_ratio": preconsolidation_kpa / initial_eff_stress_kpa,
        "all_checks_passed": bool(s_total_mm <= allowable_settlement_mm),
    }
