"""Deterministic CSV/TSV engineering schedule auditor leaf (Theorem 13).

Parses dense engineering tables (panel schedules, BOMs, load lists) on disk and emits
a compact typed JSON digest without loading raw CSV rows into LLM context.
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any

from ple_coder.tree.schema import ContractError, estimate_tokens


def run(args: dict[str, Any]) -> dict[str, Any]:
    file_path = Path(args["file_path"]).resolve()
    if not file_path.exists() or not file_path.is_file():
        raise ContractError(f"Schedule file does not exist: {file_path}")

    numeric_columns: list[str] = list(args.get("numeric_columns", []))
    group_by: str | None = args.get("group_by")
    strict = bool(args.get("strict", True))
    delimiter = str(args.get("delimiter", ","))

    raw_text = file_path.read_text(encoding="utf-8", errors="replace")
    raw_tokens = estimate_tokens(raw_text)

    reader = csv.DictReader(raw_text.splitlines(), delimiter=delimiter)
    headers = list(reader.fieldnames or [])
    if not headers:
        raise ContractError(f"CSV file {file_path.name!r} has no header row")

    missing_cols = [c for c in numeric_columns if c not in headers]
    if missing_cols:
        raise ContractError(f"Missing required numeric column(s): {missing_cols}; headers={headers}")
    if group_by is not None and group_by not in headers:
        raise ContractError(f"group_by column {group_by!r} not found in headers={headers}")

    col_values: dict[str, list[float]] = {c: [] for c in numeric_columns}
    grouped_sums: dict[str, dict[str, float]] = {}
    corrupt_rows: list[dict[str, Any]] = []
    row_count = 0

    for row_idx, row in enumerate(reader, start=2):
        row_count += 1
        g_key = str(row.get(group_by, "<missing>")).strip() if group_by else None
        for col in numeric_columns:
            raw_val = (row.get(col) or "").strip()
            try:
                val = float(raw_val)
                if math.isnan(val) or math.isinf(val):
                    raise ValueError("non-finite")
            except ValueError as exc:
                if strict:
                    raise ContractError(
                        f"Non-numeric value {raw_val!r} in column {col!r} at CSV line {row_idx}"
                    ) from exc
                corrupt_rows.append({"line": row_idx, "column": col, "raw_value": raw_val})
                continue
            col_values[col].append(val)
            if g_key is not None:
                bucket = grouped_sums.setdefault(g_key, {c: 0.0 for c in numeric_columns})
                bucket[col] += val

    column_stats: dict[str, dict[str, float]] = {}
    for col, vals in col_values.items():
        if vals:
            column_stats[col] = {
                "count": float(len(vals)),
                "sum": sum(vals),
                "min": min(vals),
                "max": max(vals),
                "mean": sum(vals) / len(vals),
            }
        else:
            column_stats[col] = {"count": 0.0, "sum": 0.0, "min": 0.0, "max": 0.0, "mean": 0.0}

    out: dict[str, Any] = {
        "file_name": file_path.name,
        "headers": headers,
        "row_count": row_count,
        "column_stats": column_stats,
        "corrupt_cell_count": len(corrupt_rows),
        "raw_tokens": raw_tokens,
    }
    if group_by is not None:
        out["grouped_sums"] = grouped_sums
    if corrupt_rows:
        out["corrupt_cells_sample"] = corrupt_rows[:10]

    summary_tokens = estimate_tokens(json.dumps(out, sort_keys=True))
    out["summary_tokens"] = summary_tokens
    out["compression_ratio"] = raw_tokens / max(1, summary_tokens)
    return out
