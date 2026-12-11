"""Deterministic Safety-Gated Economic Catalog Optimizer leaf (Theorem 18).

Implements Cost-Ordered Short-Circuit Scan: sorts engineering catalog candidates in strict
ascending cost order and halts at the very first entry passing every hard safety constraint,
guaranteeing global economic optimality (U = 1.0) even on non-monotone catalogs (such as
AISC W-shapes or velocity-bracketed storm pipes where binary search can fail).
"""

from __future__ import annotations

from typing import Any, Callable, Sequence

from ple_coder.leaves.verify.safety_gate_checker import run as run_safety_gate
from ple_coder.tree.schema import ContractError


def run(args: dict[str, Any]) -> dict[str, Any]:
    candidates = args["candidates"]
    if not isinstance(candidates, list) or len(candidates) == 0:
        raise ContractError("'candidates' must be a non-empty list of candidate design dicts")

    normalized: list[tuple[float, int, dict[str, Any]]] = []
    for idx, item in enumerate(candidates):
        if not isinstance(item, dict):
            raise ContractError(f"Candidate at index {idx} must be a dict")
        if "label" not in item or "cost" not in item:
            raise ContractError(f"Candidate at index {idx} must include 'label' and 'cost'")
        cost = float(item["cost"])
        if cost <= 0.0:
            raise ContractError(f"Candidate {item['label']!r} cost must be > 0, got {cost}")
        if "safe" not in item and "checks" not in item:
            raise ContractError(
                f"Candidate {item['label']!r} must include either boolean 'safe' or list 'checks'"
            )
        normalized.append((cost, idx, item))

    # Theorem 18.2: Sort in strict ascending cost order and short-circuit on first safe entry.
    normalized.sort(key=lambda tup: (tup[0], tup[1]))

    rejected_cheaper: list[str] = []
    checked = 0
    for cost, _, item in normalized:
        checked += 1
        label = str(item["label"])
        if "checks" in item and item["checks"] is not None:
            gate = run_safety_gate({"checks": item["checks"]})
            is_safe = bool(gate["safety_gate_passed"])
        else:
            is_safe = bool(item["safe"])

        if is_safe:
            return {
                "found_optimal": True,
                "optimal_label": label,
                "optimal_cost": cost,
                "safety_gate_passed": True,
                "candidates_checked": checked,
                "total_candidates": len(normalized),
                "rejected_cheaper_count": len(rejected_cheaper),
                "rejected_cheaper_labels": rejected_cheaper,
                "optimality_certificate": (
                    f"Globally optimal among {len(normalized)} catalog entries: all "
                    f"{len(rejected_cheaper)} cheaper entries failed hard safety gates."
                ),
            }
        rejected_cheaper.append(label)

    return {
        "found_optimal": False,
        "optimal_label": None,
        "optimal_cost": None,
        "safety_gate_passed": False,
        "candidates_checked": checked,
        "total_candidates": len(normalized),
        "rejected_cheaper_count": len(rejected_cheaper),
        "rejected_cheaper_labels": rejected_cheaper,
        "optimality_certificate": "No candidate in catalog satisfied hard safety constraints.",
    }


def short_circuit_catalog_search(
    catalog: Sequence[dict[str, Any]],
    cost_fn: Callable[[dict[str, Any]], float],
    safety_fn: Callable[[dict[str, Any]], bool],
) -> tuple[dict[str, Any] | None, int]:
    """Theorem 18.2 Cost-Ordered Short-Circuit Scan returning `(optimal_item, eval_count)`."""
    ordered = sorted(catalog, key=cost_fn)
    evals = 0
    for item in ordered:
        evals += 1
        if safety_fn(item):
            return item, evals
    return None, evals


def binary_search_catalog(
    catalog: Sequence[dict[str, Any]],
    cost_fn: Callable[[dict[str, Any]], float],
    safety_fn: Callable[[dict[str, Any]], bool],
) -> tuple[dict[str, Any] | None, int]:
    """Theorem 18.1 Safety-Gated Binary Search (optimal on monotone catalogs; can fail on non-monotone)."""
    ordered = sorted(catalog, key=cost_fn)
    lo, hi = 0, len(ordered) - 1
    best: dict[str, Any] | None = None
    evals = 0
    while lo <= hi:
        mid = (lo + hi) // 2
        evals += 1
        if safety_fn(ordered[mid]):
            best = ordered[mid]
            hi = mid - 1
        else:
            lo = mid + 1
    return best, evals
