"""Unified Authority Quarantine, Catalogue/SKU Grounding, and Workbook Row-Floor Helpers (Theorems 110-112)."""

from __future__ import annotations

import difflib
import os
import re
from typing import Iterable

_YEAR_ED_RE = re.compile(r"(?:^|[_\-\s.])(19\d{2}|20\d{2})(?:$|[_\-\s.])")
_REV_ED_RE = re.compile(
    r"(?:^|[_\-\s.])(?:rev(?:ision)?\.?\s*([0-9]+|[A-Za-z])|v(\d+(?:\.\d+)?)|r(\d+))(?:$|[_\-\s.])",
    flags=re.IGNORECASE,
)
_AGENCY_PREFIX_STD_RE = re.compile(r"^[a-z]{2,4}[_\-\s]+(\d+[-_]\d+(?:[-_]\d+)?)", flags=re.IGNORECASE)
_VERSION_ELIGIBLE_EXTS = frozenset({".pdf", ".dxf", ".docx", ".doc", ".md", ".txt"})

_NEG_AUTH_RE = re.compile(
    r"(?:retained\s+(?:in\s+the\s+project\s+library\s+)?for\s+reference\s+only|"
    r"do\s+not\s+cite(?:\s+it)?\s+as\s+authority|"
    r"not\s+adopted|"
    r"has\s+been\s+(?:cancelled|superseded)|"
    r"is\s+(?:cancelled|superseded|obsolete|non-governing|for\s+reference\s+only)|"
    r"(?:^|\n)\s*cancelled\b|"
    r"\bcancelled\s+edition\b|"
    r"\bfor\s+reference\s+only\b)",
    flags=re.IGNORECASE,
)
_REPLACED_BY_RE = re.compile(
    r"(?:superseded|replaced)\s+by\s+([A-Za-z0-9_.\- ]{3,60})",
    flags=re.IGNORECASE,
)

_SKU_CODE_RE = re.compile(r"\b([A-Z]{2,8}(?:[-_][A-Z0-9]{1,8}){0,3}[-_]?\d[A-Z0-9._-]{0,16})\b")
_NON_SKU_PREFIXES = (
    "ASCE", "AISC", "ACI", "NEC", "ASHRAE", "SDI", "AISI", "ASTM", "NFPA", "IBC",
    "IEEE", "OSHA", "GSA", "NIST", "CTI", "SMACNA", "AMCA", "ANSI", "NEMA", "ISO",
    "UFC", "UFM", "RFI", "ASI", "NCR", "REV", "ITEM", "CELL", "PLANT", "SHEET",
    "TABLE", "FIG", "SEC", "ART", "MOD", "CASE", "SCEN", "RUN", "TEST", "LOAD",
    "LINE", "NODE", "ELEM", "GRID", "ZONE", "AREA", "ROOM", "FLOOR", "ROOF",
    "CT-", "CH-", "WP-", "MP-", "BH-", "TP-", "CB-", "VMT", "KGI", "PW-", "DC-", "EC-",
)


def _edition_key(stem: str) -> tuple[str, tuple[int, int, int]] | None:
    """Parse (canonical_group_stem, (year, rev_major, rev_minor)) for version-lattice dominance."""
    low = stem.lower()
    year = 0
    rev_major = 0
    rev_minor = 0
    found = False

    m_yr = list(_YEAR_ED_RE.finditer(low))
    if m_yr:
        year = int(m_yr[-1].group(1))
        found = True
    m_rv = list(_REV_ED_RE.finditer(low))
    if m_rv:
        g1, g2, g3 = m_rv[-1].group(1), m_rv[-1].group(2), m_rv[-1].group(3)
        if g1:
            if g1.isdigit():
                rev_major = int(g1)
            else:
                rev_major = ord(g1.upper()) - ord("A") + 1
            found = True
        elif g2:
            parts = g2.split(".")
            rev_major = int(parts[0])
            rev_minor = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
            found = True
        elif g3:
            rev_major = int(g3)
            found = True

    if not found:
        return None

    # Strip year and revision tokens to form canonical topic stem
    canon = _YEAR_ED_RE.sub("_", low)
    canon = _REV_ED_RE.sub("_", canon)
    # Collapse 2-4 letter agency prefix before a multi-segment standard number (e.g. ufc_3-230-13 vs ufm_3-230-13)
    canon = _AGENCY_PREFIX_STD_RE.sub(r"\1", canon)
    canon = re.sub(r"[^a-z0-9]+", "_", canon).strip("_")
    if len(canon) < 6:
        return None
    return canon, (year, rev_major, rev_minor)


def detect_version_dominated_files(rel_paths: Iterable[str]) -> set[str]:
    """Theorem 111 Part 1: Identify strictly older editions sharing canonical stem & extension."""
    groups: dict[tuple[str, str], list[tuple[tuple[int, int, int], str]]] = {}
    for rel in rel_paths:
        bn = os.path.basename(rel)
        stem, ext = os.path.splitext(bn)
        ext_l = ext.lower()
        if ext_l not in _VERSION_ELIGIBLE_EXTS:
            continue
        parsed = _edition_key(stem)
        if not parsed:
            continue
        canon, ed_tuple = parsed
        groups.setdefault((canon, ext_l), []).append((ed_tuple, rel))

    dominated: set[str] = set()
    for _key, items in groups.items():
        if len(items) < 2:
            continue
        # Only dominate when comparable edition dimensions differ (both have year or both have rev)
        years = [it[0][0] for it in items]
        revs = [(it[0][1], it[0][2]) for it in items]
        if all(y > 0 for y in years) and len(set(years)) >= 2:
            max_ed = max(it[0] for it in items)
            for ed, rel in items:
                if ed < max_ed:
                    dominated.add(rel)
        elif all(r > (0, 0) for r in revs) and len(set(revs)) >= 2:
            max_ed = max(it[0] for it in items)
            for ed, rel in items:
                if ed < max_ed:
                    dominated.add(rel)
    return dominated


def _doc_match_keys(rel: str) -> list[str]:
    """Build distinctive match keys for a workspace document (exact basename, doc code, CSI section)."""
    bn = os.path.basename(rel)
    stem = os.path.splitext(bn)[0]
    keys = [bn.lower()]
    # Multi-segment document/standard codes like UFC 3-230-13 or UFC_3-400-02
    m_code = re.search(r"([A-Za-z]{2,5}[_\-\s]\d+[-_]\d+(?:[-_]\d+)?)", stem)
    if m_code:
        keys.append(re.sub(r"[_\-]+", " ", m_code.group(1)).lower())
    # CSI 6-digit spec section like 23_25_00_HVAC -> "23 25 00"
    m_csi = re.search(r"(?:^|[^0-9])(\d{2})[_\-\s](\d{2})[_\-\s](\d{2})(?:$|[^0-9])", stem)
    if m_csi:
        keys.append(f"{m_csi.group(1)} {m_csi.group(2)} {m_csi.group(3)}")
    return list(dict.fromkeys(k for k in keys if len(k) >= 6))


def detect_prose_quarantined_files(
    criteria_texts: Iterable[tuple[str, str]],
    candidate_rel_paths: Iterable[str],
) -> set[str]:
    """Theorem 111 Part 2: Detect workspace files declared reference-only / cancelled / not adopted in prose."""
    cand_list = list(candidate_rel_paths)
    cand_keys = [(rel, _doc_match_keys(rel)) for rel in cand_list]
    quarantined: set[str] = set()

    for src_rel, body in criteria_texts:
        if not body:
            continue
        for m in _NEG_AUTH_RE.finditer(body):
            # Look backward up to 240 chars (the document title precedes the status sentence) and +40 forward
            w_start = max(0, m.start() - 240)
            w_end = min(len(body), m.end() + 45)
            win = body[w_start:w_end]
            win_norm = re.sub(r"[_\-\s]+", " ", win.lower())

            # Identify any replacement governing document named right after "superseded/replaced by ..."
            protected_spans = [
                re.sub(r"[_\-\s]+", " ", rm.group(1).lower())
                for rm in _REPLACED_BY_RE.finditer(win)
            ]

            for rel, keys in cand_keys:
                if rel == src_rel:
                    continue
                for k in keys:
                    k_norm = re.sub(r"[_\-\s]+", " ", k.lower()).strip()
                    if not k_norm or k_norm not in win_norm:
                        continue
                    # Protect documents explicitly named as the replacement governing authority
                    if any(k_norm in ps for ps in protected_spans):
                        # Only quarantine if it ALSO appears BEFORE "superseded/replaced by"
                        pre_rep = win_norm.split("superseded by")[0].split("replaced by")[0]
                        if k_norm not in pre_rep:
                            continue
                    # Avoid false match on CSI section if filename has "ProjectSpec" and prose specifically says "excerpt"
                    bn_low = os.path.basename(rel).lower()
                    if re.fullmatch(r"\d{2} \d{2} \d{2}", k_norm) and "excerpt" in win_norm and "excerpt" not in bn_low:
                        continue
                    quarantined.add(rel)
                    break
    return quarantined


def normalize_sku_token(tok: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "", (tok or "").upper())


def is_plausible_sku_code(tok: str) -> bool:
    """Filter code-like equipment/material SKU strings while excluding engineering standards & generic IDs."""
    s = (tok or "").strip().upper()
    if len(s) < 5 or len(s) > 24:
        return False
    if not re.fullmatch(r"[A-Z]{2,8}(?:[-_][A-Z0-9]{1,8}){0,3}[-_]?\d[A-Z0-9._-]{0,16}", s):
        return False
    if any(s.startswith(pref) for pref in _NON_SKU_PREFIXES):
        return False
    if re.fullmatch(r"[A-Z]{1,3}[-_]?\d{1,2}", s):
        return False
    return True


def extract_sku_tokens(text: str) -> set[str]:
    out: set[str] = set()
    for m in _SKU_CODE_RE.finditer((text or "").upper()):
        tok = m.group(1).strip("._-")
        if is_plausible_sku_code(tok):
            out.add(tok)
    return out


def find_nearest_catalog_skus(bad_sku: str, catalog_tokens: Iterable[str], n: int = 5) -> list[str]:
    cands = sorted(set(catalog_tokens))
    if not cands:
        return []
    return difflib.get_close_matches(bad_sku.upper(), cands, n=n, cutoff=0.45)


def extract_prompt_workbook_row_floors(instruction: str) -> int:
    """Theorem 112 Part 2: Extract explicit minimum workbook row count (e.g., 'at least 40 rows') from Deliverable."""
    if not instruction or ".xlsx" not in instruction.lower():
        return 0
    low = instruction.lower()
    start_idx = -1
    for marker in ("## deliverable", "## what to deliver", "hand back", "submission.zip"):
        pos = low.find(marker)
        if pos >= 0:
            start_idx = pos
            break
    section = instruction[start_idx:] if start_idx >= 0 else instruction
    # Look specifically near xlsx / scenario / table mentions
    floors: list[int] = []
    for m in re.finditer(
        r"(?:at\s+least|minimum(?:\s+of)?|>=|≥)\s*\*{0,2}\s*(\d{2,3})\s*\*{0,2}\s*(?:data\s+|scenario\s+)?rows\b",
        section,
        flags=re.IGNORECASE,
    ):
        val = int(m.group(1))
        if 10 <= val <= 500:
            floors.append(val)
    return max(floors) if floors else 0
