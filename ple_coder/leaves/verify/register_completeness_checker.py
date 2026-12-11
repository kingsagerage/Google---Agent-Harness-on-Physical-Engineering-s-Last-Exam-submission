"""Deterministic Requirements / Compliance Register Completeness & Traceability Auditor (Theorem 66)."""

from __future__ import annotations

from typing import Any

from ple_coder.tree.schema import ContractError

_DUMMY_TOKENS = {"todo", "tbd", "n/a", "placeholder", "data", "xxx", "sample", "dummy", ""}


def run(args: dict[str, Any]) -> dict[str, Any]:
    entries = args["entries"]
    min_required_rows = int(args.get("min_required_rows", 8))
    min_citation_ratio = float(args.get("min_citation_ratio", 0.70))

    if not isinstance(entries, list):
        raise ContractError("entries must be a list of requirement dicts")
    if min_required_rows < 1 or not (0.0 <= min_citation_ratio <= 1.0):
        raise ContractError("min_required_rows >= 1 and min_citation_ratio in [0, 1] required")

    violations: list[str] = []
    seen_ids: set[str] = set()
    dup_ids: list[str] = []
    cited_count = 0
    quantified_count = 0
    valid_status_count = 0

    for idx, row in enumerate(entries):
        if not isinstance(row, dict):
            violations.append(f"Row {idx} is not a dict")
            continue
        rid = str(row.get("req_id") or row.get("id") or f"ROW_{idx+1}").strip()
        if rid.lower() in seen_ids:
            dup_ids.append(rid)
        seen_ids.add(rid.lower())

        src = str(row.get("source") or row.get("citation") or "").strip()
        if src and src.lower() not in _DUMMY_TOKENS:
            cited_count += 1

        val = row.get("actual_value", row.get("value"))
        lim = row.get("limit", row.get("threshold"))
        if (val is not None and str(val).strip().lower() not in _DUMMY_TOKENS) or (
            lim is not None and str(lim).strip().lower() not in _DUMMY_TOKENS
        ):
            quantified_count += 1

        st = str(row.get("status") or row.get("compliance") or "").strip().lower()
        if st and st not in _DUMMY_TOKENS:
            valid_status_count += 1

    total = len(entries)
    citation_ratio = (cited_count / total) if total > 0 else 0.0
    quantified_ratio = (quantified_count / total) if total > 0 else 0.0
    status_ratio = (valid_status_count / total) if total > 0 else 0.0

    if total < min_required_rows:
        violations.append(f"Insufficient register rows: {total} < required minimum {min_required_rows}")
    if dup_ids:
        violations.append(f"Duplicate requirement IDs detected: {dup_ids[:8]}")
    if citation_ratio < min_citation_ratio:
        violations.append(
            f"Low source-citation coverage: {cited_count}/{total} ({citation_ratio:.2f} < {min_citation_ratio:.2f})"
        )
    if total > 0 and status_ratio < 0.80:
        violations.append(f"Missing compliance status on {total - valid_status_count}/{total} rows")

    return {
        "row_count": total,
        "unique_id_count": len(seen_ids),
        "duplicate_ids": dup_ids,
        "citation_ratio": citation_ratio,
        "quantified_ratio": quantified_ratio,
        "status_ratio": status_ratio,
        "violations": violations,
        "register_passed": len(violations) == 0,
    }
