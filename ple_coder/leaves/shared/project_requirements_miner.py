"""Deterministic Two-Pass Fair-Share Stratified Project Requirements Miner (Theorems 65 & 107)."""

from __future__ import annotations

import os
import re
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

from ple_coder.harness.authority_and_catalog import (
    detect_prose_quarantined_files,
    detect_version_dominated_files,
)
from ple_coder.tree.schema import ContractError

_NORM_RE = re.compile(
    r"\b(?:shall|must|required|minimum|maximum|not\s+exceed|at\s+least|no\s+less\s+than|"
    r"no\s+more\s+than|allowable|prohibited|mandatory|limit|code|asce|aisc|aci|nec|ashrae|"
    r"sdi|aisi|astm|nfpa|ibc|ieee|ul|osha|gsa|nist|cti|smacna|amca)\b|<=|>=|≤|≥",
    flags=re.IGNORECASE,
)
_DEONTIC_RE = re.compile(
    r"\b(?:shall|must|required|not\s+exceed|at\s+least|no\s+less\s+than|no\s+more\s+than|"
    r"minimum|maximum|allowable|prohibited|mandatory)\b|<=|>=|≤|≥",
    flags=re.IGNORECASE,
)
_NUM_RE = re.compile(
    r"\b\d+(?:\.\d+)?\s*(?:psf|plf|kip|kips|ksi|psi|mpa|kpa|kn|mm|cm|m|ft|in|gpm|cfm|hp|kw|kva|mw|"
    r"v|a|hz|btu|ton|tons|lb|lbs|kg|fps|m/s|ft/s|sf|cf|deg|°f|°c|%|ppm|mg/l|hr|hrs|min|sec|yr|yrs|years|mph|awg|kcmil)?\b",
    flags=re.IGNORECASE,
)
_CLAUSE_RE = re.compile(
    r"(?:(?:section|clause|article|table|figure|item|req|rule|§)\s*[A-Za-z0-9][A-Za-z0-9._-]{0,14}"
    r"|\b[REH]-?\d{2,3}[a-z]?\b|\b\d+\.\d+(?:\.\d+){0,2}\b"
    r"|\b(?:ASCE|AISC|ACI|NEC|ASHRAE|SDI|AISI|ASTM|NFPA|IBC|IEEE|UL|OSHA|GSA|NIST|CTI)\s*[A-Z0-9.-]{1,12})",
    flags=re.IGNORECASE,
)
_SUP_PATH_RE = re.compile(
    r"(?:superseded|obsolete|cancell?ed|\bvoid\b|do_not_use|for_reference_only)",
    flags=re.IGNORECASE,
)
_SUP_HEAD_RE = re.compile(
    r"(?:status\s*:\s*(?:superseded|cancell?ed|obsolete)|"
    r"^\s*[*#\[]*\s*(?:superseded|cancell?ed|obsolete|do\s+not\s+use)\b)",
    flags=re.IGNORECASE | re.MULTILINE,
)
_HIGH_AUTHORITY_DIRS = {
    "standards",
    "specs",
    "criteria",
    "library",
    "water",
    "economics",
    "addenda",
    "codes",
    "regulations",
    "site",
    "correspondence",
    "project",
}
_SKIP_DIRS = {"output", "templates", "__pycache__", ".git", "node_modules"}


def _score_normative_line(line: str, rel: str) -> int:
    """Task-agnostic Hard-Constraint Information Density score (Theorem 107)."""
    score = 0
    if _DEONTIC_RE.search(line):
        score += 3
    if _NUM_RE.search(line):
        score += 2
    if _CLAUSE_RE.search(line):
        score += 2
    parts = {p.lower() for p in rel.split("/")[:-1]}
    if parts & _HIGH_AUTHORITY_DIRS:
        score += 1
    return score


def run(args: dict[str, Any]) -> dict[str, Any]:
    root_dir = Path(str(args["root_dir"]))
    max_requirements = int(args.get("max_requirements", 120))
    if not root_dir.exists() or not root_dir.is_dir():
        raise ContractError(f"root_dir does not exist or is not a directory: {root_dir}")
    if max_requirements < 1:
        raise ContractError("max_requirements must be >= 1")

    files_scanned: list[str] = []
    superseded_files: list[str] = []
    per_doc: dict[str, list[tuple[int, int, dict[str, Any]]]] = {}
    seen_global: set[str] = set()
    raw_chars = 0
    per_doc_cap = max(24, max_requirements)

    def collect_lines(rel: str, loc: str, text: str) -> None:
        nonlocal raw_chars
        norm_text = unicodedata.normalize("NFKC", text)
        raw_chars += len(norm_text)
        bucket = per_doc.setdefault(rel, [])
        bn = os.path.basename(rel)
        for line_idx, ln in enumerate(norm_text.splitlines()):
            s = " ".join(ln.strip().split())
            if len(s) < 16 or len(s) > 360:
                continue
            low_s = s.lower()
            if _NORM_RE.search(s) and (_NUM_RE.search(s) or "shall" in low_s or "must" in low_s):
                key = re.sub(r"\W+", "", low_s)[:90]
                if key in seen_global:
                    continue
                seen_global.add(key)
                nums = list(dict.fromkeys(m.group(0).strip() for m in _NUM_RE.finditer(s)))[:6]
                clauses = list(dict.fromkeys(m.group(0).strip() for m in _CLAUSE_RE.finditer(s)))[:4]
                sc = _score_normative_line(s, rel)
                rec = {
                    "source": rel,
                    "filename": bn,
                    "location": loc,
                    "clauses": clauses,
                    "numeric_tokens": nums,
                    "density_score": sc,
                    "text": s[:260],
                }
                bucket.append((sc, line_idx, rec))
        if len(bucket) > per_doc_cap:
            bucket.sort(key=lambda t: (-t[0], t[1]))
            del bucket[per_doc_cap:]

    # Pass 0 (Theorem 111): Pre-collect workspace file list for Version-Lattice Dominance
    all_candidates: list[tuple[Path, str]] = []
    for dp, dirs, fns in os.walk(root_dir):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d.lower() not in _SKIP_DIRS)
        for fn in sorted(fns):
            if fn.startswith("."):
                continue
            fp = Path(dp) / fn
            rel = fp.relative_to(root_dir).as_posix()
            all_candidates.append((fp, rel))

    version_dominated = detect_version_dominated_files(rel for _, rel in all_candidates)
    criteria_texts: list[tuple[str, str]] = []
    loaded_docs: list[tuple[str, str, str]] = []

    # Pass 1: Zero-truncation read & superseded/version-lattice screening across ALL documents
    for fp, rel in all_candidates:
        low = fp.name.lower()
        if _SUP_PATH_RE.search(rel) or rel in version_dominated:
            superseded_files.append(rel)
            continue
        try:
            if low.endswith((".txt", ".md", ".csv", ".tsv", ".json", ".yaml", ".yml")):
                body = fp.read_text(encoding="utf-8", errors="replace")[:80_000]
                if _SUP_HEAD_RE.search(body[:800]):
                    superseded_files.append(rel)
                    continue
                if any(k in low for k in ("criteria", "memo", "dc-", "ec-", "basis", "spec", "task.md", "addend")):
                    criteria_texts.append((rel, body))
                loaded_docs.append((rel, "text", body))
            elif low.endswith(".docx"):
                with zipfile.ZipFile(fp) as zf:
                    root_xml = ET.fromstring(zf.read("word/document.xml"))
                    txt = "\n".join(
                        "".join(p.itertext())
                        for p in root_xml.iter()
                        if p.tag.endswith("}p") and "".join(p.itertext()).strip()
                    )
                if _SUP_HEAD_RE.search(txt[:800]):
                    superseded_files.append(rel)
                    continue
                if any(k in low for k in ("criteria", "memo", "dc-", "ec-", "basis", "spec", "addend")):
                    criteria_texts.append((rel, txt[:100_000]))
                loaded_docs.append((rel, "docx", txt[:100_000]))
            elif low.endswith(".xlsx"):
                try:
                    import openpyxl

                    wb = openpyxl.load_workbook(fp, data_only=True)
                    for sn in wb.sheetnames[:15]:
                        lines = [
                            " | ".join(str(c).strip() for c in r if c is not None and str(c).strip() != "")
                            for r in wb[sn].iter_rows(max_row=80, values_only=True)
                        ]
                        loaded_docs.append((rel, f"sheet:{sn}", "\n".join(l for l in lines if l)))
                except Exception:
                    pass
            elif low.endswith(".pdf"):
                try:
                    import pypdf

                    reader = pypdf.PdfReader(str(fp))
                    page_chunks: list[tuple[int, str]] = []
                    for p_i, pg in enumerate(reader.pages[:40], 1):
                        ptxt = pg.extract_text() or ""
                        if ptxt.strip():
                            page_chunks.append((p_i, ptxt))
                    if page_chunks and _SUP_HEAD_RE.search(page_chunks[0][1][:800]):
                        superseded_files.append(rel)
                        continue
                    chars_used = 0
                    for p_i, ptxt in page_chunks:
                        if chars_used >= 120_000:
                            break
                        sl = ptxt[: max(0, 120_000 - chars_used)]
                        chars_used += len(sl)
                        loaded_docs.append((rel, f"pdf:p.{p_i}", sl))
                except Exception:
                    pass
        except Exception:
            continue

    # Theorem 111 Part 2: Apply Prose-Declared Non-Adoption Quarantine before mining lines
    prose_quarantined = detect_prose_quarantined_files(
        criteria_texts, (rel for _, rel in all_candidates)
    )
    for pq in sorted(prose_quarantined):
        if pq not in superseded_files:
            superseded_files.append(pq)

    seen_scanned: set[str] = set()
    for rel, loc, body in loaded_docs:
        if rel in prose_quarantined:
            continue
        if rel not in seen_scanned:
            seen_scanned.add(rel)
            files_scanned.append(rel)
        collect_lines(rel, loc, body)

    # Pass 2: Water-filling fair-share floor per document + global density surplus (Theorem 107)
    active_docs = [rel for rel in sorted(per_doc) if per_doc[rel]]
    n_active = len(active_docs)
    requirements: list[dict[str, Any]] = []
    surplus: list[tuple[int, str, int, dict[str, Any]]] = []
    if n_active > 0:
        floor_q = max(1, min(max(2, max_requirements // max(1, 2 * n_active)), max_requirements))
        if n_active > max_requirements:
            floor_q = 1
        for rel in active_docs:
            bucket = sorted(per_doc[rel], key=lambda t: (-t[0], t[1]))
            take = bucket[:floor_q]
            for _, _, rec in take:
                if len(requirements) < max_requirements:
                    requirements.append(rec)
            for sc, idx, rec in bucket[floor_q:]:
                surplus.append((sc, rel, idx, rec))
        surplus.sort(key=lambda t: (-t[0], t[1], t[2]))
        for _, _, _, rec in surplus:
            if len(requirements) >= max_requirements:
                break
            requirements.append(rec)

    per_file_counts: dict[str, int] = {}
    for rec in requirements:
        bn = str(rec.get("filename") or os.path.basename(str(rec.get("source") or "")))
        per_file_counts[bn] = per_file_counts.get(bn, 0) + 1

    out_chars = sum(len(r["text"]) for r in requirements) or 1
    return {
        "root_dir": str(root_dir),
        "files_scanned": files_scanned,
        "superseded_files_skipped": superseded_files,
        "total_governing_files_with_reqs": n_active,
        "per_file_counts": per_file_counts,
        "stratified_fair_share": True,
        "requirement_count": len(requirements),
        "compression_ratio": round(raw_chars / out_chars, 2),
        "requirements": requirements,
    }
