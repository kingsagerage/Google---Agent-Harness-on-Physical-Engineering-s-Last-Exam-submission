"""Deterministic safety-gate checker leaf implementing Definition 1.1's S_x(y) in {0, 1}."""

from __future__ import annotations

from typing import Any

from ple_coder.tree.schema import ContractError

_VALID_OPS = ("<=", "<", ">=", ">")


def run(args: dict[str, Any]) -> dict[str, Any]:
    checks = args["checks"]
    if not isinstance(checks, list) or len(checks) == 0:
        raise ContractError("'checks' must be a non-empty list of constraint objects")

    results: list[dict[str, Any]] = []
    failing: list[str] = []
    min_relative_margin: float | None = None

    for idx, item in enumerate(checks):
        if not isinstance(item, dict):
            raise ContractError(f"Check at index {idx} must be a dict")
        for req in ("name", "actual", "limit", "operator"):
            if req not in item:
                raise ContractError(f"Check at index {idx} missing required field {req!r}")

        name = str(item["name"])
        actual = float(item["actual"])
        limit = float(item["limit"])
        op = str(item["operator"])
        if op not in _VALID_OPS:
            raise ContractError(f"Check {name!r} has invalid operator {op!r}; expected one of {_VALID_OPS}")

        if op == "<=":
            passed = actual <= limit
            signed_margin = limit - actual
        elif op == "<":
            passed = actual < limit
            signed_margin = limit - actual
        elif op == ">=":
            passed = actual >= limit
            signed_margin = actual - limit
        else:
            passed = actual > limit
            signed_margin = actual - limit

        denom = abs(limit) if abs(limit) > 1e-12 else 1.0
        rel_margin = signed_margin / denom
        if min_relative_margin is None or rel_margin < min_relative_margin:
            min_relative_margin = rel_margin

        if not passed:
            failing.append(name)

        results.append(
            {
                "name": name,
                "actual": actual,
                "operator": op,
                "limit": limit,
                "unit": str(item.get("unit", "")),
                "passed": passed,
                "signed_margin": signed_margin,
                "relative_margin": rel_margin,
            }
        )

    all_passed = len(failing) == 0
    return {
        "safety_gate_passed": all_passed,
        "safety_gate_indicator": 1 if all_passed else 0,
        "total_checks": len(results),
        "passed_checks": len(results) - len(failing),
        "failing_checks": failing,
        "min_relative_margin": min_relative_margin,
        "details": results,
    }
