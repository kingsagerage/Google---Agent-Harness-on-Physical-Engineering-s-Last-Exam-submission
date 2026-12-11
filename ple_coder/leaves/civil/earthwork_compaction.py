"""Deterministic Proctor Earthwork Relative Compaction & Moisture Window Checker (Theorem 50)."""

from __future__ import annotations

from typing import Any

from ple_coder.tree.schema import ContractError


def run(args: dict[str, Any]) -> dict[str, Any]:
    field_dry_density = float(args["field_dry_density"])
    max_dry_density = float(args["max_dry_density"])
    field_moisture_pct = float(args["field_moisture_pct"])
    optimum_moisture_pct = float(args["optimum_moisture_pct"])
    min_relative_compaction_pct = float(args.get("min_relative_compaction_pct", 95.0))
    moisture_tol_minus_pct = float(args.get("moisture_tol_minus_pct", 2.0))
    moisture_tol_plus_pct = float(args.get("moisture_tol_plus_pct", 2.0))

    if field_dry_density <= 0.0 or max_dry_density <= 0.0:
        raise ContractError("field_dry_density and max_dry_density must be > 0")
    if field_moisture_pct < 0.0 or optimum_moisture_pct < 0.0:
        raise ContractError("moisture percentages must be >= 0")
    if moisture_tol_minus_pct < 0.0 or moisture_tol_plus_pct < 0.0:
        raise ContractError("moisture tolerances must be >= 0")

    relative_compaction_pct = 100.0 * (field_dry_density / max_dry_density)
    compaction_margin_pct = relative_compaction_pct - min_relative_compaction_pct
    moisture_min_pct = optimum_moisture_pct - moisture_tol_minus_pct
    moisture_max_pct = optimum_moisture_pct + moisture_tol_plus_pct
    moisture_delta_pct = field_moisture_pct - optimum_moisture_pct

    compaction_passed = relative_compaction_pct >= min_relative_compaction_pct
    moisture_passed = moisture_min_pct <= field_moisture_pct <= moisture_max_pct
    wet_density = field_dry_density * (1.0 + field_moisture_pct / 100.0)

    return {
        "relative_compaction_pct": relative_compaction_pct,
        "compaction_margin_pct": compaction_margin_pct,
        "wet_density": wet_density,
        "moisture_delta_pct": moisture_delta_pct,
        "moisture_window_pct": [moisture_min_pct, moisture_max_pct],
        "compaction_passed": compaction_passed,
        "moisture_passed": moisture_passed,
        "all_checks_passed": compaction_passed and moisture_passed,
    }
