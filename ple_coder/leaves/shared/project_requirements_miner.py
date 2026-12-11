"""Deterministic Multi-Document Project Requirements & Normative Clause Miner (Theorem 65)."""

from __future__ import annotations

import os
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

from ple_coder.tree.schema import ContractError

_NORM_RE = re.compile(
    r"\b(?:shall|must|required|minimum|maximum|not\s+exceed|at\s+least|no\s+less\s+than|"
    r"no\s+more\s+than|allowable|limit|code|asce|aisc|aci|nec|ashrae|sdi|aisi|astm|nfpa|ibc)\b|<=|>=|≤|≥",
    flags=re.IGNORECASE,
)
_NUM_RE = re.compile(
    r"\b\d+(?:\.\d+)?\s*(?:psf|plf|kip|kips|ksi|psi|mpa|kpa|kn|mm|cm|m|ft|in|gpm|cfm|hp|kw|kva|mw|"
    r"v|a|hz|btu|ton|tons|lb|lbs|kg|fps|m/s|ft/s|sf|cf|deg|°f|°c|%|ppm|mg/l|hr|hrs|min|sec|yr|yrs|years|mph|awg|kcmil)?\b",
    flags=re.IGNORECASE,
)


def run(args: dict[str, Any]) -> dict[str, Any]:
    root_dir = Path(str(args["root_dir"]))
    max_requirements = int(args.get("max_requirements", 80))
    if not root_dir.exists() or not root_dir.is_dir():
        raise ContractError(f"root_dir does not exist or is not a directory: {root_dir}")
    if max_requirements < 1:
        raise ContractError("max_requirements must be >= 1")

    files_scanned: list[str] = []
    requirements: list[dict[str, Any]] = []
    seen: set[str] = set()
    raw_chars = 0

    def add_lines(rel: str, loc: str, text: str) -> None:
        nonlocal raw_chars
        raw_chars += len(text)
        for ln in text.splitlines():
            s = " ".join(ln.strip().split())
            if len(s) < 16 or len(s) > 360:
                continue
            low_s = s.lower()
            if _NORM_RE.search(s) and (_NUM_RE.search(s) or "shall" in low_s or "must" in low_s):
                key = re.sub(r"\W+", "", low_s)[:90]
                if key not in seen:
                    seen.add(key)
                    nums = list(dict.fromkeys(m.group(0).strip() for m in _NUM_RE.finditer(s)))[:6]
                    requirements.append(
                        {"source": rel, "location": loc, "numeric_tokens": nums, "text": s[:260]}
                    )
                    if len(requirements) >= max_requirements:
                        return

    for dp, dirs, fns in os.walk(root_dir):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for fn in sorted(fns):
            if fn.startswith(".") or len(requirements) >= max_requirements:
                continue
            fp = Path(dp) / fn
            rel = fp.relative_to(root_dir).as_posix()
            low = fn.lower()
            try:
                if low.endswith((".txt", ".md", ".csv", ".tsv", ".json", ".yaml", ".yml")):
                    files_scanned.append(rel)
                    add_lines(rel, "text", fp.read_text(encoding="utf-8", errors="replace")[:80_000])
                elif low.endswith(".docx"):
                    files_scanned.append(rel)
                    with zipfile.ZipFile(fp) as zf:
                        root_xml = ET.fromstring(zf.read("word/document.xml"))
                        txt = "\n".join(
                            "".join(p.itertext())
                            for p in root_xml.iter()
                            if p.tag.endswith("}p") and "".join(p.itertext()).strip()
                        )
                    add_lines(rel, "docx", txt[:100_000])
                elif low.endswith(".xlsx"):
                    files_scanned.append(rel)
                    try:
                        import openpyxl

                        wb = openpyxl.load_workbook(fp, data_only=True)
                        for sn in wb.sheetnames[:15]:
                            lines = [
                                " | ".join(str(c).strip() for c in r if c is not None and str(c).strip() != "")
                                for r in wb[sn].iter_rows(max_row=80, values_only=True)
                            ]
                            add_lines(rel, f"sheet:{sn}", "\n".join(l for l in lines if l))
                    except Exception:
                        pass
                elif low.endswith(".pdf"):
                    files_scanned.append(rel)
                    try:
                        import pypdf

                        reader = pypdf.PdfReader(str(fp))
                        txt = "\n".join(pg.extract_text() or "" for pg in reader.pages[:40])
                        if txt:
                            add_lines(rel, "pdf", txt[:120_000])
                    except Exception:
                        pass
            except Exception:
                continue

    out_chars = sum(len(r["text"]) for r in requirements) or 1
    return {
        "root_dir": str(root_dir),
        "files_scanned": files_scanned,
        "requirement_count": len(requirements),
        "compression_ratio": round(raw_chars / out_chars, 2),
        "requirements": requirements,
    }
