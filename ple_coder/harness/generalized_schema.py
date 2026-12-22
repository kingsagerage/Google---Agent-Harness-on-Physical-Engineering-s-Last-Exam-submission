"""Domain-Agnostic Unit-Dimension Contradiction Engine & Schema-Induced Closure (Theorems 113-115).

Zero task-specific literals: generalizes across arbitrary unseen physical engineering
disciplines (civil, structural, electrical, mechanical, geothermal, data center, fire, acoustic).
"""

from __future__ import annotations

import io
import os
import re
import xml.etree.ElementTree as ET
import zipfile
from typing import Iterable

# ---------------------------------------------------------------------------
# Theorem 115 Part 2: Row-Preserving Word (.docx) Paragraph + Table Extractor
# ---------------------------------------------------------------------------

def extract_docx_structured_text(raw_or_path: bytes | str | os.PathLike[str], max_chars: int = 120_000) -> str:
    """Extract Word document body preserving table rows (<w:tr>) as single ' | '-joined lines."""
    src = io.BytesIO(raw_or_path) if isinstance(raw_or_path, (bytes, bytearray)) else raw_or_path
    with zipfile.ZipFile(src) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    body = None
    for child in root:
        if child.tag.endswith("}body"):
            body = child
            break
    container = body if body is not None else root
    lines: list[str] = []
    total = 0

    def _p_text(elem: ET.Element) -> str:
        return " ".join("".join(elem.itertext()).split())

    for child in container:
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            t = _p_text(child)
            if t:
                lines.append(t)
                total += len(t) + 1
        elif tag == "tbl":
            for tr in child:
                if tr.tag.rsplit("}", 1)[-1] != "tr":
                    continue
                cells: list[str] = []
                for tc in tr:
                    if tc.tag.rsplit("}", 1)[-1] != "tc":
                        continue
                    ct = " ".join(_p_text(p) for p in tc.iter() if p.tag.rsplit("}", 1)[-1] == "p").strip()
                    if ct:
                        cells.append(ct)
                if cells:
                    row_line = " | ".join(cells)
                    lines.append(row_line)
                    total += len(row_line) + 1
        if total >= max_chars:
            break
    return "\n".join(lines)[:max_chars]


# ---------------------------------------------------------------------------
# Theorem 113: Domain-Agnostic Unit-Dimension Normalizer & Open-Vocab Contradictions
# ---------------------------------------------------------------------------

# Maps lowercased unit token -> (canonical_dimension, scale_to_si, offset_to_si)
_UNIT_TABLE: dict[str, tuple[str, float, float]] = {
    # Length -> meters
    "mm": ("length_m", 0.001, 0.0),
    "cm": ("length_m", 0.01, 0.0),
    "m": ("length_m", 1.0, 0.0),
    "km": ("length_m", 1000.0, 0.0),
    "in": ("length_m", 0.0254, 0.0),
    "inch": ("length_m", 0.0254, 0.0),
    "inches": ("length_m", 0.0254, 0.0),
    "ft": ("length_m", 0.3048, 0.0),
    "feet": ("length_m", 0.3048, 0.0),
    # Pressure / Stress -> Pascals
    "pa": ("pressure_pa", 1.0, 0.0),
    "kpa": ("pressure_pa", 1e3, 0.0),
    "mpa": ("pressure_pa", 1e6, 0.0),
    "gpa": ("pressure_pa", 1e9, 0.0),
    "bar": ("pressure_pa", 1e5, 0.0),
    "psi": ("pressure_pa", 6894.757, 0.0),
    "psig": ("pressure_pa", 6894.757, 0.0),
    "psia": ("pressure_pa", 6894.757, 0.0),
    "ksi": ("pressure_pa", 6894757.0, 0.0),
    "psf": ("pressure_pa", 47.88026, 0.0),
    "ksf": ("pressure_pa", 47880.26, 0.0),
    "tsf": ("pressure_pa", 95760.52, 0.0),
    # Force -> Newtons
    "n": ("force_n", 1.0, 0.0),
    "kn": ("force_n", 1e3, 0.0),
    "mn": ("force_n", 1e6, 0.0),
    "lb": ("force_n", 4.44822, 0.0),
    "lbs": ("force_n", 4.44822, 0.0),
    "lbf": ("force_n", 4.44822, 0.0),
    "kip": ("force_n", 4448.22, 0.0),
    "kips": ("force_n", 4448.22, 0.0),
    # Temperature -> Celsius (offset affine)
    "c": ("temp_c", 1.0, 0.0),
    "°c": ("temp_c", 1.0, 0.0),
    "degc": ("temp_c", 1.0, 0.0),
    "f": ("temp_c", 5.0 / 9.0, -32.0 * 5.0 / 9.0),
    "°f": ("temp_c", 5.0 / 9.0, -32.0 * 5.0 / 9.0),
    "degf": ("temp_c", 5.0 / 9.0, -32.0 * 5.0 / 9.0),
    "k": ("temp_c", 1.0, -273.15),
    # Power / Apparent Power -> Watts / VA
    "w": ("power_w", 1.0, 0.0),
    "kw": ("power_w", 1e3, 0.0),
    "mw": ("power_w", 1e6, 0.0),
    "hp": ("power_w", 745.7, 0.0),
    "ton": ("cooling_w", 3516.85, 0.0),
    "tons": ("cooling_w", 3516.85, 0.0),
    "kva": ("apparent_va", 1e3, 0.0),
    "mva": ("apparent_va", 1e6, 0.0),
    # Electrical
    "v": ("voltage_v", 1.0, 0.0),
    "kv": ("voltage_v", 1e3, 0.0),
    "a": ("current_a", 1.0, 0.0),
    "amp": ("current_a", 1.0, 0.0),
    "amps": ("current_a", 1.0, 0.0),
    "hz": ("freq_hz", 1.0, 0.0),
    # Flow & Velocity
    "gpm": ("flow_gpm", 1.0, 0.0),
    "cfm": ("airflow_cfm", 1.0, 0.0),
    "l/s": ("flow_gpm", 15.8503, 0.0),
    "mph": ("speed_mps", 0.44704, 0.0),
    "fps": ("speed_mps", 0.3048, 0.0),
    "m/s": ("speed_mps", 1.0, 0.0),
    # Acoustic & Concentration
    "db": ("sound_db", 1.0, 0.0),
    "dba": ("sound_db", 1.0, 0.0),
    "ppm": ("conc_ppm", 1.0, 0.0),
    "mg/l": ("conc_ppm", 1.0, 0.0),
    "%": ("pct", 1.0, 0.0),
}

_UNIT_ALT = "|".join(
    sorted((re.escape(u) for u in _UNIT_TABLE if len(u) >= 2 or u in ("%",)), key=len, reverse=True)
    + [r"°\s*[CF]", r"deg\s*[CF]", r"(?<= )(?:[VvAaWm])(?![A-Za-z0-9/])"]
)

_OPEN_KV_RE = re.compile(
    r"([A-Za-z][A-Za-z0-9'/\- ]{2,44}?)\s*(?::|=|\bis\b|\bof\b|\bat\b|<=|>=|≤|≥)\s*"
    r"(-?\d+(?:,\d{3})*(?:\.\d+)?)(?:\s*(?:to|[-–—])\s*(-?\d+(?:,\d{3})*(?:\.\d+)?))?\s*"
    rf"({_UNIT_ALT})(?:\b|(?=\s|[,;.)\]]|$))",
    flags=re.IGNORECASE,
)

_CONCEPT_STOPWORDS = frozenset(
    {
        "the", "a", "an", "of", "for", "in", "on", "at", "to", "by", "with", "per", "and", "or",
        "is", "are", "be", "shall", "must", "not", "exceed", "than", "less", "more", "least",
        "maximum", "minimum", "max", "min", "design", "allowable", "required", "specified",
        "rated", "nominal", "total", "net", "gross", "target", "limit", "value", "basis",
        "project", "building", "system", "unit", "plant", "section", "clause", "table", "note",
    }
)


def normalize_quantity_to_si(val: float, unit_raw: str) -> tuple[str, float] | None:
    u = re.sub(r"\s+", "", (unit_raw or "").lower())
    entry = _UNIT_TABLE.get(u)
    if not entry:
        return None
    dim, scale, offset = entry
    return dim, val * scale + offset


def canonicalize_concept_phrase(phrase: str) -> str:
    """Reduce an open-vocabulary engineering phrase to 1-3 informative canonical content tokens."""
    toks = [
        t for t in re.findall(r"[a-z0-9]+", (phrase or "").lower())
        if len(t) >= 2 and not t.isdigit() and t not in _CONCEPT_STOPWORDS
    ]
    if not toks:
        return ""
    # Keep last 3 content tokens (most specific head noun phrase, e.g. 'transformer rating', 'concrete compressive strength')
    tail = toks[-3:]
    # Reject generic lone verbs/pronouns
    if len(tail) == 1 and len(tail[0]) < 4 and tail[0] not in ("ll", "pi", "pl", "pue", "wue", "cfe", "ph"):
        return ""
    return "_".join(tail)


def extract_open_vocab_assertions(
    text: str,
    rel_file: str,
) -> list[tuple[str, str, float, float, str]]:
    """Theorem 113: Extract (concept_key, dim, si_lo, si_hi, display_val) tuples across any domain."""
    results: list[tuple[str, str, float, float, str]] = []
    if not text:
        return results
    for m in _OPEN_KV_RE.finditer(text[:55_000]):
        concept = canonicalize_concept_phrase(m.group(1))
        if not concept or len(concept) < 3:
            continue
        unit_raw = m.group(4).strip()
        try:
            v1 = float(m.group(2).replace(",", ""))
            v2 = float(m.group(3).replace(",", "")) if m.group(3) else v1
        except Exception:
            continue
        norm1 = normalize_quantity_to_si(v1, unit_raw)
        norm2 = normalize_quantity_to_si(v2, unit_raw)
        if not norm1 or not norm2:
            continue
        dim, s1 = norm1
        _, s2 = norm2
        lo, hi = (s1, s2) if s1 <= s2 else (s2, s1)
        disp = f"{v1:g} {unit_raw}" if v1 == v2 else f"{v1:g}-{v2:g} {unit_raw}"
        results.append((concept, dim, lo, hi, disp))
    return results


def detect_cross_doc_unit_contradictions(
    doc_texts: Iterable[tuple[str, str]],
    min_rel_gap: float = 0.03,
    max_scale_ratio: float = 2.5,
    max_results: int = 6,
) -> list[dict[str, str]]:
    """Theorem 113: Detect strictly disjoint cross-document numerical intervals across ANY engineering domain."""
    # (concept, dim) -> {rel_file: (si_lo, si_hi, disp_sample)}
    obs: dict[tuple[str, str], dict[str, tuple[float, float, str]]] = {}
    for rel, txt in doc_texts:
        for concept, dim, lo, hi, disp in extract_open_vocab_assertions(txt, rel):
            bucket = obs.setdefault((concept, dim), {})
            cur = bucket.get(rel)
            if cur is None:
                bucket[rel] = (lo, hi, disp)
            else:
                bucket[rel] = (min(cur[0], lo), max(cur[1], hi), cur[2] if (cur[1] - cur[0]) >= (hi - lo) else disp)

    scored: list[tuple[float, dict[str, str]]] = []
    for (concept, dim), fdict in obs.items():
        if len(fdict) < 2:
            continue
        items = sorted(fdict.items())
        best_pair = None
        best_rel = 0.0
        for i in range(len(items)):
            fa, (loa, hia, dispa) = items[i]
            for j in range(i + 1, len(items)):
                fb, (lob, hib, dispb) = items[j]
                if hia < lob:
                    gap = lob - hia
                    ref = max(abs(hia), abs(lob), 1.0)
                elif hib < loa:
                    gap = loa - hib
                    ref = max(abs(hib), abs(loa), 1.0)
                else:
                    continue
                rel_gap = gap / ref
                abs_min = min(abs(loa), abs(lob))
                abs_max = max(abs(hia), abs(hib))
                ratio = (abs_max / abs_min) if abs_min > 1e-6 else (1.5 if dim == "temp_c" else 99.0)
                min_abs = 0.25 if dim == "temp_c" else (0.14 if dim == "length_m" else 1e-6)
                if gap >= min_abs and rel_gap >= min_rel_gap and ratio <= max_scale_ratio and rel_gap > best_rel:
                    best_rel = rel_gap
                    best_pair = {
                        "param": f"{concept}[{dim}]",
                        "file_a": os.path.basename(fa),
                        "val_a": dispa,
                        "file_b": os.path.basename(fb),
                        "val_b": dispb,
                    }
        if best_pair:
            scored.append((best_rel, best_pair))

    scored.sort(key=lambda t: (-t[0], t[1]["param"]))
    return [p for _, p in scored[:max_results]]


# ---------------------------------------------------------------------------
# Theorem 114: Specification- & Template-Induced Deliverable Schema Closure
# ---------------------------------------------------------------------------

_XLSX_SHEET_NAME_RE = re.compile(
    r"(?:on\s+the\s+|sheet\s+(?:named|called|titled)\s+|tab\s+(?:named|called)\s+)[`'\"]([A-Za-z][A-Za-z0-9 _-]{2,31})[`'\"]"
    r"|[`'\"]([A-Za-z][A-Za-z0-9_-]{2,31})[`'\"]\s+(?:sheet|tab)\b",
    flags=re.IGNORECASE,
)


def extract_prompt_required_xlsx_sheets(instruction: str) -> list[str]:
    """Theorem 114 Part 1: Dynamically induce explicitly named .xlsx sheets from task.md."""
    if not instruction or ".xlsx" not in instruction.lower():
        return []
    low = instruction.lower()
    start_idx = -1
    for marker in ("## deliverable", "## what to deliver", "submission.zip", ".xlsx"):
        pos = low.find(marker)
        if pos >= 0:
            start_idx = pos
            break
    section = instruction[start_idx:] if start_idx >= 0 else instruction
    skip = {"output", "submission", "template", "workbook", "excel", "spreadsheet", "sheet", "tab", "file", "data"}
    found: list[str] = []
    seen: set[str] = set()
    for m in _XLSX_SHEET_NAME_RE.finditer(section):
        raw = (m.group(1) or m.group(2) or "").strip()
        if not raw or "." in raw or raw.lower() in skip:
            continue
        if raw.lower() not in seen:
            seen.add(raw.lower())
            found.append(raw)
    return found


def extract_prompt_required_memo_recipients(instruction: str) -> dict[str, str]:
    """Theorem 114 Part 2: Extract explicitly requested FROM / TO / CC recipients for memo deliverables."""
    out: dict[str, str] = {}
    if not instruction or ".docx" not in instruction.lower():
        return out
    patterns = [
        (
            "from",
            re.compile(
                r"(?:[Ww]rite\s+(?:it|the\s+memo|a\s+memo|memo|memorandum)\s+from|[Mm]emo(?:randum)?\s+from|[Ff][Rr][Oo][Mm]\s*:)\s+"
                r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})\b"
            ),
        ),
        (
            "to",
            re.compile(r"(?:\b[Tt]o\s+|\b[Tt][Oo]\s*:\s*)([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})(?:\s*,|\s+copied|\s+and\b|\s*$)"),
        ),
        (
            "cc",
            re.compile(r"(?:[Cc]opied\s+to|[Cc][Cc]\s*:)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})\b"),
        ),
    ]
    for role, rx in patterns:
        m = rx.search(instruction)
        if m:
            out[role] = m.group(1).strip()
    return out


_DXF_NULL_KV_RE = re.compile(
    r"\b([A-Z][A-Z0-9_]{2,24})\s*[:=]\s*(?:None|NULL|TBD|N/A|NaN|TODO|\?\?\?)\b",
    flags=re.IGNORECASE,
)


def audit_dxf_schedule_placeholders(dxf_text: str) -> list[str]:
    """Theorem 114 Part 3: Detect explicit None/TBD/N/A/NaN schedule key values in DXF text."""
    hits: list[str] = []
    seen: set[str] = set()
    for m in _DXF_NULL_KV_RE.finditer(dxf_text or ""):
        s = re.sub(r"\s+", " ", m.group(0).strip())
        if s.lower() not in seen:
            seen.add(s.lower())
            hits.append(s)
    return hits[:8]


def audit_docx_template_preservation(
    template_bytes: bytes | None,
    output_bytes: bytes,
    required_recipients: dict[str, str] | None = None,
) -> list[str]:
    """Theorem 114 Part 2: Verify output .docx preserves template sections and prompt-named recipients."""
    issues: list[str] = []
    try:
        out_txt = extract_docx_structured_text(output_bytes, max_chars=80_000)
    except Exception:
        return issues
    out_low = out_txt.lower()

    if required_recipients:
        for role, person in required_recipients.items():
            if person and person.lower() not in out_low:
                issues.append(
                    f"missing prompt-required memo {role.upper()} recipient {person!r} in output DOCX"
                )
            elif role == "cc" and not re.search(r"\b(?:cc|copy|copied)\s*:", out_low):
                issues.append(
                    f"missing explicit 'CC:' line for {person!r} in output DOCX memorandum header"
                )

    if template_bytes:
        try:
            tpl_txt = extract_docx_structured_text(template_bytes, max_chars=40_000)
            tpl_headings: list[str] = []
            for ln in tpl_txt.splitlines():
                s = ln.strip()
                # Short numbered or title-like heading lines in the template form
                if 4 <= len(s) <= 64 and not s.endswith(".") and (
                    re.match(r"^(?:\d+\.?\s+|[A-Z][A-Za-z0-9 &/\-]{3,40}:?$)", s)
                ):
                    clean_h = re.sub(r"^\d+\.?\s*", "", s).rstrip(":").strip()
                    if len(clean_h) >= 4 and clean_h.lower() not in ("memorandum", "memo", "draft", "template", "insert", "enter"):
                        if not any(ph in clean_h.lower() for ph in ("[", "]", "placeholder", "insert", "enter", "tbd", "xxx")):
                            if clean_h not in tpl_headings:
                                tpl_headings.append(clean_h)
            missing_h = [h for h in tpl_headings[:10] if h.lower() not in out_low]
            if len(tpl_headings) >= 3 and len(missing_h) >= 2:
                issues.append(
                    f"output DOCX dropped template section heading(s): {missing_h[:5]}; keep the attached form's required sections"
                )
        except Exception:
            pass
    return issues
