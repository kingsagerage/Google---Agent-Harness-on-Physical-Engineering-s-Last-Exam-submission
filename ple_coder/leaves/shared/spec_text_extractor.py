"""Deterministic specification & code-limit extractor leaf (Theorem 13).

Scans engineering specification files (.txt, .md, or uncompressed text streams) and
extracts explicit hard numerical limits (e.g., max voltage drop <= 3%, deflection L/360,
max air velocity <= 8 m/s, min cleansing velocity >= 0.6 m/s) with exact line citations.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from ple_coder.tree.schema import ContractError, estimate_tokens

_LIMIT_PATTERN = re.compile(
    r"(?P<label>[A-Za-z][A-Za-z0-9_\- /]{2,45}?)\s*"
    r"(?P<op><=|>=|<|>|max(?:imum)?(?:\s+of)?|min(?:imum)?(?:\s+of)?|not\s+exceed)\s*"
    r"(?P<value>-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)\s*"
    r"(?P<unit>%|m/s|ft/s|MPa|kPa|GPa|Pa|psi|ksi|mm2|mm|cm|m|ft|in|V|A|kW|MW|cfm|gpm|L/s)?",
    re.IGNORECASE,
)
_DEFLECTION_PATTERN = re.compile(r"\bL\s*/\s*(?P<ratio>\d{2,4})\b")


def _normalize_op(raw_op: str) -> str:
    low = raw_op.lower().strip()
    if low in ("<=", "<", ">=", ">"):
        return low
    if low.startswith("max") or "exceed" in low:
        return "<="
    if low.startswith("min"):
        return ">="
    return "<="


def run(args: dict[str, Any]) -> dict[str, Any]:
    file_path = Path(args["file_path"]).resolve()
    if not file_path.exists() or not file_path.is_file():
        raise ContractError(f"Specification file does not exist: {file_path}")

    keyword_filter = [k.lower() for k in args.get("keywords", [])]
    raw_text = file_path.read_text(encoding="utf-8", errors="replace")
    raw_tokens = estimate_tokens(raw_text)

    constraints: list[dict[str, Any]] = []
    deflection_ratios: list[dict[str, Any]] = []

    for line_no, line in enumerate(raw_text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        if keyword_filter and not any(k in stripped.lower() for k in keyword_filter):
            continue

        for m in _LIMIT_PATTERN.finditer(stripped):
            label = m.group("label").strip(" :;-")
            val = float(m.group("value"))
            op = _normalize_op(m.group("op"))
            unit = (m.group("unit") or "").strip()
            constraints.append(
                {
                    "line": line_no,
                    "label": label,
                    "operator": op,
                    "limit": val,
                    "unit": unit,
                }
            )

        for dm in _DEFLECTION_PATTERN.finditer(stripped):
            deflection_ratios.append(
                {"line": line_no, "ratio": int(dm.group("ratio")), "clause": stripped[:120]}
            )

    out: dict[str, Any] = {
        "file_name": file_path.name,
        "constraint_count": len(constraints),
        "constraints": constraints,
        "deflection_limits": deflection_ratios,
        "raw_tokens": raw_tokens,
    }
    summary_tokens = estimate_tokens(json.dumps(out, sort_keys=True))
    out["summary_tokens"] = summary_tokens
    out["compression_ratio"] = raw_tokens / max(1, summary_tokens)
    return out
