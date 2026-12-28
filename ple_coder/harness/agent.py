"""Wake-phase PLE-Coder agent: top-down Skill Tree navigation + deterministic leaf execution."""

from __future__ import annotations

import ast
import asyncio
import base64
import hashlib
import inspect
import io
import json
import math
import os
import re
import shlex
import sys
import tempfile
import unicodedata
import zipfile
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Awaitable, Callable

from ple_coder.harness.authority_and_catalog import extract_prompt_workbook_row_floors
from ple_coder.harness.crystallizer import TaskLocalCrystallizer, VerificationTestCase
from ple_coder.harness.flexible_dispatch import (
    TrajectoryTelemetryMonitor,
    compute_wall_reserve_sec,
    select_reasoning_effort,
)
from ple_coder.harness.generalized_schema import (
    audit_docx_template_preservation,
    extract_docx_structured_text,
    extract_prompt_required_memo_recipients,
    extract_prompt_required_xlsx_sheets,
)
from ple_coder.harness.llm_client import AgentAction, LLMClient
from ple_coder.harness.provenance_graph import (
    build_turn0_provenance_digest,
    probe_mcp_provenance_channels,
    run_two_hop_provenance_search,
    scan_workspace_provenance_via_bridge,
)
from ple_coder.protocol import LocalWorkspaceBridge, MCPClient, TaskBridge, TaskMessage
from ple_coder.sleep.trace import EpisodeTrace, ToolStep
from ple_coder.tree.registry import SkillTreeRegistry
from ple_coder.tree.schema import LeafContract

SYSTEM_PROMPT = """You are PLE-Coder, an autonomous physical engineering agent operating via a Hierarchical Skill Tree.
Invoke the provided function tools directly (or when tools are not attached, respond ONLY with a single valid JSON object):
  {"thought": "<concise 1-sentence reasoning>", "action": "<tool_name>", "args": { ... }}

SKILL TREE PROTOCOL (IMPORTANT):
- Prefer verified Skill Tree code leaves over manual arithmetic or raw parsing whenever an applicable leaf exists!
- Step 1: Use "tree_inspect" on "shared", "domains", or "verify" to discover deterministic leaves and their exact contracts.
- Step 2: Invoke applicable leaves via "leaf_run" (relative file_path/root_dir args resolve against workdir automatically).
- Step 3: If an engineering domain is NOT in the Skill Tree and requires repeated sweep evaluations, use "crystallize_leaf" with >=3 independent verification tests.
- Step 4: ALWAYS clear ALL hard safety/compliance constraints first ("verify.safety_gate_checker" + "verify.physics_conservation_checker"), then optimize cost ("verify.catalog_pareto_optimizer") over feasible designs before calling "finish".
- Whenever a task includes a requirements, compliance, or constraint register (`.xlsx` or `.csv`, even as a blank template), ALWAYS run "shared.project_requirements_miner" across ALL non-superseded governing folders (`project/`, `library/`, `criteria/`, `addenda/`, `specs/`, `site/`, `correspondence/`), use the EXACT column names specified in `task.md` or `templates/`, put the EXACT workspace filename (e.g. `criteria_manual.md`, `spec_section.pdf`, `addendum_02.md`) in the `document`/`source` column (never generic English titles), extract EVERY active governing requirement exhaustively (extra valid rows are neutral whereas omitting a governing requirement forfeits entire physical constraint families — and NEVER cite a superseded/cancelled document as authority!), and verify via "verify.register_completeness_checker".
- Populate existing template `.xlsx` rows IN-PLACE (never append duplicate rows below blank template rows), generate `.dxf` drawings ONLY via `ezdxf` (never hand-written ASCII DXF) and round-trip verify with `ezdxf.readfile()`, place archive deliverables at the exact prescribed zip root, keep `.csv` and `.xlsx` deliverables 100% consistent, and ALWAYS run a Python self-verification script over your final deliverables before calling "finish" to confirm zero blank cells, exact `quantity * unit_price == extended_price` arithmetic, and zero multi-mode `demand > capacity` self-contradictions.
- On engineering verification, review, or memo tasks (especially when `mcp_servers` or `provenance_graph_digest` are present), ALWAYS audit cross-channel document provenance BEFORE writing your deliverable: inspect every entity in `provenance_graph_digest` and call `"provenance_search"` on discovered 1-hop RFIs, register items, drawing IDs, or borrow/material sources to trace superseding RFIs, email misroutings, or revision-date conflicts across BOTH files and MCP channels, cross-check drawing title-block revision dates via `inspect_visual` (`tile="title_block"`), and cite exact governing specification clause numbers.
- Whenever a task involves engineering drawings, floor plans, CAD plots, device takeoffs, or PDF title/revision blocks, use `"inspect_visual"` to visually read the drawing directly (never invent placeholder quantities because text extraction was empty!). If a drawing has `downscale_factor >= 1.5`, ALWAYS zoom in with `tile="2x2:1"`..`"2x2:4"` (or `tile="title_block"` for revision dates) before counting symbols or concluding zero devices!
- If `mcp_servers` is non-empty in the task payload, use `"provenance_search"`, the Turn-0 `mcp_tool_catalog` (or `"mcp_list_tools"` with a keyword `query`), and `"mcp_call"` to inspect the task's live project MCP servers.
- NEVER call "finish" with a progress update, "next steps" plan, or placeholder/mock quantities — execute every required calculation, visual/MCP check, script, and file write until all deliverables are saved in the requested output path.
- NEVER create 0-byte/stub files (`touch`), unmodified copies of `templates/*`, dummy placeholder cells (`data`, `TODO`), unpopulated template register rows, or unevaluated raw Excel formulas (`=SUM(...)` without LibreOffice recalculation, since `data_only=True` graders read them as `None`); compute and write concrete Python numeric values into every required template row and cell matching exact `.xlsx`/`.csv`/`.json` template schemas.
- EFFICIENCY: When native tools are enabled, you may emit multiple independent read-only tool calls (e.g., reading 2-4 source files, inspecting multiple Skill Tree branches, or querying multiple MCP channels) in ONE turn; avoid re-reading unmodified files already loaded in context.

Available actions:
1. "tree_inspect": {"node_id": "<branch_or_leaf_id>"}
2. "leaf_run": {"leaf_id": "<leaf_id>", "leaf_args": { ... }}
3. "crystallize_leaf": {"leaf_id": "<name>", "title": "...", "summary": "...", "code": "def run(args): ...", "contract": {...}, "verification_tests": [...], "expected_calls": 20}
4. "run_command": {"command": "<shell command>"}
5. "read_file": {"path": "<relative_or_abs_path>"}
6. "write_file": {"path": "<path>", "content": "<utf-8 text>"}
7. "inspect_visual": {"path": "<pdf_dxf_or_image_path>", "page": 1, "crop": [0.0, 0.0, 1.0, 1.0]}
8. "provenance_search": {"query": "<entity_id_rfi_drawing_or_keyword>"}
9. "mcp_list_tools": {"server": "<mcp_server_name>", "query": "<optional keyword filter>"}
10. "mcp_call": {"server": "<mcp_server_name>", "tool": "<tool_name>", "arguments": { ... }}
11. "finish": {"summary": "<final engineering summary>"}
"""


@dataclass(frozen=True)
class SolveResult:
    status: str
    summary: str
    trace: EpisodeTrace


_DELIV_EXTS = r"(?:json|csv|txt|md|yaml|yml|xlsx|docx|pdf|ifc|dxf|zip|py|html|xml|pptx)"

_OUTPUT_FILE_RE = re.compile(
    rf"\b(?:write|create|save|output|produce)\s+[`'\"]?([A-Za-z0-9_./-]+\.{_DELIV_EXTS})[`'\"]?",
    flags=re.IGNORECASE,
)
_DELIVERABLE_TO_FILE_RE = re.compile(
    rf"\b(?:write|save|place|deliver|package)\s+(?:your\s+|the\s+|all\s+)?(?:final\s+)?(?:deliverables?|submission|package|archive|outputs?|files?)\s+(?:to|at|in|into|as)\s+[`'\"]?([A-Za-z0-9_./-]+\.{_DELIV_EXTS})[`'\"]?",
    flags=re.IGNORECASE,
)
_OUTPUT_DIR_RE = re.compile(
    r"\b(?:write|save|place|put)\s+(?:all\s+|your\s+)?(?:deliverables?|outputs?|files?)\s+(?:to|in|into|under)\s+[`'\"]?(/[A-Za-z0-9_./-]+/output/?)[`'\"]?",
    flags=re.IGNORECASE,
)
_BACKTICK_OUTPUT_FILE_RE = re.compile(
    rf"[`'\"]((?:/[A-Za-z0-9_.-]+)*/?output/[A-Za-z0-9_./-]+\.{_DELIV_EXTS})[`'\"]",
    flags=re.IGNORECASE,
)
_DEFERRAL_SUMMARY_RE = re.compile(
    r"\b(?:further\s+iterations?\s+will|next\s+steps?\s+will|remaining\s+deliverables?|will\s+refine|"
    r"to\s+be\s+completed|not\s+yet\s+(?:implemented|populated|completed)|preliminary\s+data|"
    r"placeholder\s+(?:quantities|values|numbers|counts)|lack\s+of\s+visual\s+access|"
    r"(?:dummy|mock)\s+(?:values|quantities|data)|unable\s+to\s+view\s+(?:the\s+)?drawings?)\b",
    flags=re.IGNORECASE,
)

_ZERO_COUNT_VISUAL_RE = re.compile(
    r"\b(?:no\s+(?:electrical\s+|mechanical\s+|structural\s+)?(?:devices?|items?|fixtures?|symbols?|equipment|components?)\s+"
    r"(?:were\s+)?(?:identified|found|detected|observed|shown|present)|"
    r"all\s+quantities\s+are\s+zero|zero\s+(?:devices?|items?|fixtures?|symbols?)\s+(?:found|identified|detected)|"
    r"0\s+(?:devices?|fixtures?|symbols?)\s+(?:found|identified|detected))\b",
    flags=re.IGNORECASE,
)

_MAX_EXTRACTED_CHARS = 28_000


def _compute_budget_status(
    step_idx: int,
    max_steps: int,
    elapsed_sec: float = 0.0,
    timeout_sec: float = 0.0,
) -> dict[str, Any]:
    """Theorems 87 & 105: Cache-invariant Dual Turn + Wall-Clock Reserve Horizon Trigger.

    Appended ONLY to the newest observation suffix (never mutating Turn-0 or earlier prefix messages),
    so prompt-cache hit rates remain strictly invariant while eliminating both turn-budget and
    wall-clock (`agent_timeout_sec`) zero-deliverable timeouts.
    """
    remaining = max(0, max_steps - step_idx)
    if max_steps <= 12:
        reserve = max(2, max_steps // 3)
    else:
        reserve = min(max(12, int(round(0.22 * max_steps))), 22)
    wall_rem = max(0.0, timeout_sec - elapsed_sec) if timeout_sec > 0.0 else None
    wall_reserve = compute_wall_reserve_sec(timeout_sec) if timeout_sec > 0.0 else 0.0
    wall_final = wall_rem is not None and wall_rem <= min(90.0, max(30.0, 0.25 * wall_reserve))
    wall_synth = wall_rem is not None and wall_rem <= wall_reserve

    status: dict[str, Any] = {
        "step": step_idx,
        "max_steps": max_steps,
        "remaining": remaining,
        "reserve_steps": reserve,
    }
    if wall_rem is not None:
        status["wall_remaining_sec"] = int(round(wall_rem))
    if remaining <= 4 or wall_final:
        status["phase"] = "FINAL_EMIT"
        status["directive"] = (
            f"FINAL {remaining} TURNS: Save/package all required deliverables immediately, verify non-empty outputs, "
            f"and call finish before turn {max_steps}."
        )
    elif remaining <= reserve or wall_synth:
        status["phase"] = "SYNTHESIS_RESERVE"
        status["directive"] = (
            f"RESERVE HORIZON ({remaining} turns left): Stop broad exploratory loops now. Synthesize all gathered "
            f"physics, provenance, and specification findings, write and self-verify every required deliverable, "
            f"and call finish before turn {max_steps}."
        )
    else:
        status["phase"] = "explore"
    return status


def _dedupe_output_paths(paths: list[str]) -> list[str]:
    """Drop redundant relative paths already covered by an absolute path suffix (e.g. output/submission.zip)."""
    abs_paths = [p for p in paths if p.startswith("/")]
    out: list[str] = []
    for p in paths:
        if not p.startswith("/"):
            suffix = "/" + p.lstrip("./")
            if any(ap.endswith(suffix) for ap in abs_paths):
                continue
        if p not in out:
            out.append(p)
    return out


def _extract_requested_output_files(instruction: str) -> list[str]:
    """Extract explicitly requested deliverable filenames (including .zip/.py) from instructions or task.md."""
    seen: list[str] = []
    for pat in (_DELIVERABLE_TO_FILE_RE, _OUTPUT_FILE_RE, _BACKTICK_OUTPUT_FILE_RE):
        for match in pat.findall(instruction):
            cleaned = match.strip().rstrip(".,;:")
            if cleaned and cleaned not in seen:
                seen.append(cleaned)
    return _dedupe_output_paths(seen)


_ZIP_MEMBER_DELIV_RE = re.compile(
    r"[`'\"]([A-Za-z0-9_.<>{}\[\]-]+\.(?:xlsx|csv|pdf|docx|md|dxf|json))[`'\"]",
    flags=re.IGNORECASE,
)
_SET_BINDING_RE = re.compile(
    r"\b([A-Za-z][A-Za-z0-9_]{0,12})\s+(?:in|∈)\s*\{([^}]{2,180})\}",
    flags=re.IGNORECASE,
)


def _extract_expected_zip_spec(instruction: str) -> tuple[list[str], list[dict[str, str]], bool]:
    """Theorems 102 & 108: Extract literal members, parameterized templates (with explicit set expansion), and zip-root flag."""
    if not instruction or ".zip" not in instruction.lower():
        return [], [], False
    low = instruction.lower()
    start_idx = -1
    for marker in ("## deliverable", "## what to deliver", "hand back", "write one file,", "containing at its root", "submission.zip"):
        pos = low.find(marker)
        if pos >= 0:
            start_idx = pos
            break
    section = instruction[start_idx:] if start_idx >= 0 else instruction
    require_zip_root = bool(
        re.search(r"\b(?:at\s+(?:its|the\s+zip)\s+root|at\s+zip\s+root|in\s+the\s+zip\s+root)\b", section, re.I)
    )
    set_bindings: dict[str, list[str]] = {}
    for m_set in _SET_BINDING_RE.finditer(section):
        var = m_set.group(1).strip()
        raw_vals = [v.strip().strip("`'\"") for v in m_set.group(2).split(",")]
        vals = [v for v in raw_vals if v and re.fullmatch(r"[A-Za-z0-9_-]{1,24}", v)]
        if vals:
            set_bindings[var] = vals

    skip_markers = ("template", "example", "sample", "submission.zip", "task.md")
    expected: list[str] = []
    patterns: list[dict[str, str]] = []
    seen_low: set[str] = set()
    seen_pat: set[tuple[str, str]] = set()
    for match in _ZIP_MEMBER_DELIV_RE.finditer(section):
        fname = match.group(1).strip()
        fn_low = fname.lower()
        pre_start = max(0, match.start() - 2)
        if "/" in section[pre_start : match.start() + 1]:
            continue
        if any(sk in fn_low for sk in skip_markers):
            continue
        ctx_before = section[max(0, match.start() - 48) : match.start()].lower()
        if any(neg in ctx_before for neg in ("templates/", "project/", "library/", "copied from", "provided in", "do not include")):
            continue
        stem, ext = os.path.splitext(fname)
        ph_match = re.search(r"([_-])(?:<([A-Za-z][A-Za-z0-9_]*)>|\{([A-Za-z][A-Za-z0-9_]*)\}|\[([A-Za-z][A-Za-z0-9_]*)\]|([A-Z]))$", stem)
        if not ph_match:
            for bvar in set_bindings:
                if stem.endswith(f"_{bvar}") or stem.endswith(f"-{bvar}"):
                    ph_match = re.search(rf"([_-])({re.escape(bvar)})$", stem)
                    break
        if ph_match:
            sep = ph_match.group(1)
            var_name = next((g for g in ph_match.groups()[1:] if g), "X")
            prefix = stem[: ph_match.start()] + sep
            bound_vals = set_bindings.get(var_name)
            if bound_vals:
                for val in bound_vals:
                    concrete = f"{prefix}{val}{ext}"
                    if concrete.lower() not in seen_low:
                        seen_low.add(concrete.lower())
                        expected.append(concrete)
            else:
                pkey = (prefix.lower(), ext.lower())
                if pkey not in seen_pat:
                    seen_pat.add(pkey)
                    patterns.append(
                        {
                            "template": fname,
                            "prefix": prefix.lower(),
                            "ext": ext.lower(),
                            "var": var_name,
                        }
                    )
            continue
        if fn_low not in seen_low:
            seen_low.add(fn_low)
            expected.append(fname)
    return expected, patterns, require_zip_root


def _extract_expected_zip_members(instruction: str) -> tuple[list[str], bool]:
    """Theorems 102 & 108 wrapper returning (expected_literal_and_expanded_members, require_zip_root)."""
    expected, _, require_zip_root = _extract_expected_zip_spec(instruction)
    return expected, require_zip_root


def _extract_requested_output_dirs(instruction: str) -> list[str]:
    """Extract explicitly requested output directories (e.g. /filesystem/.../output/)."""
    seen: list[str] = []
    for match in _OUTPUT_DIR_RE.findall(instruction):
        cleaned = match.strip().rstrip("/")
        if cleaned and cleaned not in seen:
            seen.append(cleaned)
    return seen


def _has_deferral_language(summary: str) -> bool:
    """Theorem 26: Detect self-admitted deferral/incompleteness in finish summary."""
    return bool(_DEFERRAL_SUMMARY_RE.search(summary or ""))


async def _audit_archive_and_templates_via_bridge(
    bridge: TaskBridge,
    zip_paths: list[str],
    output_dirs: list[str],
    inspected_refs: list[str] | None = None,
    expected_zip_members: list[str] | None = None,
    expected_zip_patterns: list[dict[str, str]] | None = None,
    require_zip_root: bool = False,
    allow_soft_register_breadth: bool = True,
    min_xlsx_rows: int = 0,
    expected_xlsx_sheets: list[str] | None = None,
) -> list[str]:
    """Theorems 24-25, 27-28, 48, 53, 61, 71, 77, 79, 90, 101-103, 108, 110-112 & 114-115: Audit ZIP
    validity, native parser round-trips (.xlsx/.docx/.pdf/.dxf), literal & parameterized archive
    members + companion symmetry & zip-root layout, schema-induced sheet names & DXF schedule non-null
    checks, SHA-256 template mutation, precision-preserving register verification & table-aware
    Version-Lattice + Prose non-adoption quarantine, catalogue/SKU grounding, workbook row floors,
    multi-mode demand<=capacity pairs, and line-item arithmetic reconciliation."""
    issues: list[str] = []
    candidate_roots: list[str] = []
    for zp in zip_paths:
        norm_zp = zp.replace("\\", "/")
        if "/output/" in norm_zp:
            candidate_roots.append(norm_zp.split("/output/", 1)[0])
        elif norm_zp.startswith("output/") and isinstance(bridge, LocalWorkspaceBridge):
            candidate_roots.append(str(bridge.workdir).replace("\\", "/"))
    for od in output_dirs:
        norm_od = od.replace("\\", "/").rstrip("/")
        if norm_od.endswith("/output"):
            candidate_roots.append(norm_od[: -len("/output")])
    roots = list(dict.fromkeys(r for r in candidate_roots if r))
    refs_blob = "\n".join(inspected_refs or []).lower()
    exp_members = list(expected_zip_members or [])
    exp_patterns = list(expected_zip_patterns or [])
    exp_sheets = list(expected_xlsx_sheets or [])

    py_audit = (
        "import csv, difflib, hashlib, io, json, math, os, re, subprocess, unicodedata, zipfile, xml.etree.ElementTree as ET\n"
        f"zip_paths = {zip_paths!r}\n"
        f"roots = {roots!r}\n"
        f"refs_blob = {refs_blob!r}\n"
        f"expected_zip_members = {exp_members!r}\n"
        f"expected_zip_patterns = {exp_patterns!r}\n"
        f"require_zip_root = {bool(require_zip_root)!r}\n"
        f"allow_soft_register_breadth = {bool(allow_soft_register_breadth)!r}\n"
        f"min_xlsx_rows = {int(min_xlsx_rows)!r}\n"
        f"expected_xlsx_sheets = {exp_sheets!r}\n"
        "issues = []\n"
        "zip_members = {}\n"
        "xlsx_blobs = []\n"
        "csv_blobs = []\n"
        "json_blobs = []\n"
        "dxf_texts = []\n"
        "tpl_xlsx_schemas = {}\n"
        "tpl_csv_schemas = {}\n"
        "tpl_json_schemas = {}\n"
        "proj_doc_tokens = set()\n"
        "proj_doc_names = []\n"
        "gov_doc_names = []\n"
        "superseded_doc_names = set()\n"
        "superseded_doc_stems = set()\n"
        "DUMMY = {'data', 'todo', 'tbd', 'placeholder', 'n/a', 'xxx', 'sample', 'dummy'}\n"
        "SUP_NAME_RE = re.compile(r'(?:superseded|obsolete|cancell?ed|\\bvoid\\b|do_not_use|for_reference_only)', re.I)\n"
        "SUP_DISCLAIMER_RE = re.compile(r'(?:superseded|obsolete|cancell?ed|replaced\\s+by|not\\s+governing|rejected|\\bvoid\\b)', re.I)\n"
        "def check_blob(label, bn, raw):\n"
        "  if len(raw) == 0:\n"
        "    issues.append(f'0-byte stub file rejected: {label}')\n"
        "    return\n"
        "  if bn.endswith('.pdf'):\n"
        "    if not raw.startswith(b'%PDF') or len(raw) < 256:\n"
        "      issues.append(f'invalid/stub PDF rejected (must be real PDF >=256B): {label} ({len(raw)}B)')\n"
        "    else:\n"
        "      try:\n"
        "        import pypdf\n"
        "        pr = pypdf.PdfReader(io.BytesIO(raw))\n"
        "        if len(pr.pages) < 1:\n"
        "          issues.append(f'empty PDF rejected (0 pages): {label}')\n"
        "      except ImportError:\n"
        "        pass\n"
        "      except Exception as pe:\n"
        "        issues.append(f'corrupt/unreadable PDF rejected by pypdf: {label} ({pe})')\n"
        "  if bn.endswith(('.xlsx', '.docx', '.pptx')) and not raw.startswith(b'PK\\x03\\x04'):\n"
        "    issues.append(f'corrupt/fake Office file rejected (not valid OOXML ZIP): {label} ({len(raw)}B)')\n"
        "  elif bn.endswith('.docx'):\n"
        "    try:\n"
        "      import docx\n"
        "      docx.Document(io.BytesIO(raw))\n"
        "    except ImportError:\n"
        "      pass\n"
        "    except Exception as de:\n"
        "      issues.append(f'corrupt/unreadable DOCX rejected by python-docx: {label} ({de})')\n"
        "  if bn.endswith('.dxf'):\n"
        "    txt = raw.decode('utf-8', errors='replace')\n"
        "    up = txt.upper()\n"
        "    if len(raw) < 80 or 'SECTION' not in up or 'ENTITIES' not in up or 'EOF' not in up:\n"
        "      issues.append(f'corrupt/stub DXF rejected (missing SECTION/ENTITIES/EOF): {label} ({len(raw)}B)')\n"
        "    else:\n"
        "      try:\n"
        "        import ezdxf\n"
        "        ddoc = ezdxf.read(io.StringIO(txt))\n"
        "        aud = ddoc.audit()\n"
        "        if aud.has_errors:\n"
        "          issues.append(f'invalid DXF rejected by ezdxf audit: {label} ({len(aud.errors)} error(s), e.g. {aud.errors[0]})')\n"
        "        else:\n"
        "          ent_strs = []\n"
        "          for e in ddoc.modelspace():\n"
        "            et = e.dxftype()\n"
        "            if et == 'TEXT':\n"
        "              ent_strs.append(str(e.dxf.text or ''))\n"
        "            elif et == 'MTEXT':\n"
        "              ent_strs.append(str(e.plain_text() or ''))\n"
        "            elif et == 'INSERT':\n"
        "              for att in getattr(e, 'attribs', []):\n"
        "                ent_strs.append(f'{att.dxf.tag}={att.dxf.text}')\n"
        "          if ent_strs:\n"
        "            dxf_texts.append((label, '\\n'.join(ent_strs)))\n"
        "      except ImportError:\n"
        "        dxf_texts.append((label, txt[:40000]))\n"
        "      except Exception as dxe:\n"
        "        issues.append(f'invalid DXF rejected by ezdxf parser: {label} ({dxe}); generate DXF via ezdxf, never hand-crafted text')\n"
        "  if bn.endswith('.json'):\n"
        "    try:\n"
        "      json.loads(raw.decode('utf-8'))\n"
        "    except Exception as je:\n"
        "      issues.append(f'invalid JSON deliverable rejected: {label} ({je})')\n"
        "  if bn.endswith(('.md', '.txt', '.json')) and len(raw.strip()) < 40:\n"
        "    issues.append(f'trivially short text deliverable rejected: {label} ({len(raw)}B)')\n"
        "for zp in zip_paths:\n"
        "  if not os.path.isfile(zp):\n"
        "    issues.append(f'required archive missing: {zp}')\n"
        "    continue\n"
        "  try:\n"
        "    with zipfile.ZipFile(zp, 'r') as zf:\n"
        "      bad = zf.testzip()\n"
        "      if bad is not None:\n"
        "        issues.append(f'corrupt zip member {bad} in {zp}')\n"
        "      names = [n for n in zf.namelist() if not n.endswith('/') and not os.path.basename(n).startswith('.')]\n"
        "      if not names:\n"
        "        issues.append(f'archive {zp} has 0 files')\n"
        "      top_dirs = {n.split('/', 1)[0].lower() for n in names if '/' in n}\n"
        "      accidental_wrap = bool(names) and all('/' in n for n in names) and len(top_dirs) == 1 and next(iter(top_dirs)) in ('output', 'outputs', 'submission', 'deliverables', 'deliverable', 'package', '.')\n"
        "      if (require_zip_root and names and all('/' in n for n in names)) or accidental_wrap:\n"
        "        wrap_lbl = next(iter(top_dirs)) if len(top_dirs) == 1 else 'a subdirectory'\n"
        "        issues.append(f'zip root layout violated in {zp}: all {len(names)} files are nested under {wrap_lbl!r} instead of placed at the zip root; repack from inside output/ (e.g., cd output && zip -r submission.zip ...)')\n"
        "      for n in names:\n"
        "        bn = os.path.basename(n).lower()\n"
        "        raw = zf.read(n)\n"
        "        check_blob(f'{zp}:{n}', bn, raw)\n"
        "        zip_members[bn] = hashlib.sha256(raw).hexdigest()\n"
        "        if bn.endswith('.xlsx') and len(raw) > 0:\n"
        "          xlsx_blobs.append((f'{zp}:{n}', raw))\n"
        "        elif bn.endswith('.csv') and len(raw) > 0:\n"
        "          csv_blobs.append((f'{zp}:{n}', raw))\n"
        "        elif bn.endswith('.json') and len(raw) > 0:\n"
        "          json_blobs.append((f'{zp}:{n}', raw))\n"
        "  except Exception as e:\n"
        "    issues.append(f'invalid zip {zp}: {e}')\n"
        "if expected_zip_members and zip_paths:\n"
        "  for em in expected_zip_members:\n"
        "    if em.lower() not in zip_members:\n"
        "      issues.append(f'missing prompt-required deliverable {em} inside {zip_paths[0]}')\n"
        "if expected_zip_patterns and zip_paths:\n"
        "  var_matched_items = {}\n"
        "  for pat in expected_zip_patterns:\n"
        "    pref = str(pat.get('prefix') or '').lower()\n"
        "    ext_p = str(pat.get('ext') or '').lower()\n"
        "    tpl_n = str(pat.get('template') or f'{pref}*{ext_p}')\n"
        "    v_n = str(pat.get('var') or 'X')\n"
        "    matched_suffixes = set()\n"
        "    for zm_bn in zip_members:\n"
        "      if zm_bn.startswith(pref) and zm_bn.endswith(ext_p) and len(zm_bn) > len(pref) + len(ext_p):\n"
        "        matched_suffixes.add(zm_bn[len(pref):len(zm_bn) - len(ext_p)])\n"
        "    if not matched_suffixes:\n"
        "      issues.append(f'missing prompt-required parameterized deliverable matching {tpl_n} inside {zip_paths[0]}')\n"
        "    else:\n"
        "      var_matched_items.setdefault(v_n, []).append((tpl_n, pref, ext_p, matched_suffixes))\n"
        "  for v_n, grp in var_matched_items.items():\n"
        "    if len(grp) >= 2:\n"
        "      union_s = set().union(*(g[3] for g in grp))\n"
        "      for tpl_n, pref, ext_p, ms in grp:\n"
        "        missing_s = sorted(union_s - ms)\n"
        "        if missing_s:\n"
        "          issues.append(f'companion parametric deliverable mismatch for {tpl_n} in {zip_paths[0]}: missing items {missing_s[:5]} present in sibling deliverables')\n"
        "for root in roots:\n"
        "  tdir = os.path.join(root, 'templates')\n"
        "  odir = os.path.join(root, 'output')\n"
        "  pdir = os.path.join(root, 'project')\n"
        "  if os.path.isdir(tdir):\n"
        "    out_hashes = {}\n"
        "    if os.path.isdir(odir):\n"
        "      for dp, _, fns in os.walk(odir):\n"
        "        for fn in fns:\n"
        "          if not fn.startswith('.'):\n"
        "            fp = os.path.join(dp, fn)\n"
        "            try:\n"
        "              raw = open(fp, 'rb').read()\n"
        "              out_hashes[fn.lower()] = hashlib.sha256(raw).hexdigest()\n"
        "            except Exception:\n"
        "              pass\n"
        "    present = zip_members if zip_paths else {**out_hashes, **zip_members}\n"
        "    for fn in sorted(os.listdir(tdir)):\n"
        "      low = fn.lower()\n"
        "      if low.startswith('.') or low.startswith('readme'):\n"
        "        continue\n"
        "      stem, ext = os.path.splitext(low)\n"
        "      expected = stem.replace('_template', '').replace('-template', '') + ext\n"
        "      tpl_fp = os.path.join(tdir, fn)\n"
        "      tpl_sha = hashlib.sha256(open(tpl_fp, 'rb').read()).hexdigest() if os.path.isfile(tpl_fp) else ''\n"
        "      key = expected if expected in present else (low if low in present else None)\n"
        "      if key is None:\n"
        "        loc = zip_paths[0] if zip_paths else odir\n"
        "        issues.append(f'missing template counterpart {expected} in {loc} (from templates/{fn})')\n"
        "      elif tpl_sha and present.get(key) == tpl_sha:\n"
        "        issues.append(f'unmodified template copy rejected: {key} is SHA-256 identical to templates/{fn}; populate with computed values')\n"
        "      elif ext == '.xlsx' and os.path.isfile(tpl_fp):\n"
        "        tpl_xlsx_schemas[key] = tpl_fp\n"
        "      elif ext == '.csv' and os.path.isfile(tpl_fp):\n"
        "        tpl_csv_schemas[key] = tpl_fp\n"
        "      elif ext == '.json' and os.path.isfile(tpl_fp):\n"
        "        tpl_json_schemas[key] = tpl_fp\n"
        "  # Theorems 79, 101 & 111: Collect ALL non-output workspace source folders + Unified Version-Lattice & Prose Quarantine\n"
        "  SKIP_SRC_DIRS = {'output', 'templates', '__pycache__', '.git', 'node_modules', 'scripts'}\n"
        "  YEAR_ED_RE = re.compile(r'(?:^|[_\\-\\s.])(19\\d{2}|20\\d{2})(?:$|[_\\-\\s.])')\n"
        "  REV_ED_RE = re.compile(r'(?:^|[_\\-\\s.])(?:rev(?:ision)?\\.?\\s*([0-9]+|[A-Za-z])|v(\\d+(?:\\.\\d+)?)|r(\\d+))(?:$|[_\\-\\s.])', re.I)\n"
        "  AG_STD_RE = re.compile(r'^[a-z]{2,4}[_\\-\\s]+(\\d+[-_]\\d+(?:[-_]\\d+)?)', re.I)\n"
        "  NEG_AUTH_RE = re.compile(r'(?:retained\\s+(?:in\\s+the\\s+project\\s+library\\s+)?for\\s+reference\\s+only|do\\s+not\\s+cite(?:\\s+it)?\\s+as\\s+authority|not\\s+adopted|has\\s+been\\s+(?:cancelled|superseded)|is\\s+(?:cancelled|superseded|obsolete|non-governing|for\\s+reference\\s+only)|(?:^|\\n)\\s*cancelled\\b|\\bcancelled\\s+edition\\b|\\bfor\\s+reference\\s+only\\b)', re.I)\n"
        "  REP_BY_RE = re.compile(r'(?:superseded|replaced)\\s+by\\s+([A-Za-z0-9_.\\- ]{3,60})', re.I)\n"
        "  ver_groups = {}\n"
        "  all_ws_files = []\n"
        "  criteria_blobs = []\n"
        "  for entry_name in sorted(os.listdir(root)) if os.path.isdir(root) else []:\n"
        "    if entry_name.startswith('.') or entry_name.lower() in SKIP_SRC_DIRS:\n"
        "      continue\n"
        "    sdir = os.path.join(root, entry_name)\n"
        "    if not os.path.isdir(sdir):\n"
        "      continue\n"
        "    for dp, dns, fns in os.walk(sdir):\n"
        "      dns[:] = [d for d in dns if not d.startswith('.') and d.lower() not in SKIP_SRC_DIRS]\n"
        "      for fn in sorted(fns):\n"
        "        if fn.startswith('.'):\n"
        "          continue\n"
        "        fp_src = os.path.join(dp, fn)\n"
        "        rel_src = os.path.relpath(fp_src, root).replace('\\\\', '/')\n"
        "        fn_low = fn.lower()\n"
        "        stem_p, ext_p = os.path.splitext(fn_low)\n"
        "        all_ws_files.append((fp_src, rel_src, fn, fn_low, stem_p, ext_p))\n"
        "        is_sup = bool(SUP_NAME_RE.search(fn_low) or SUP_NAME_RE.search(os.path.relpath(dp, root)))\n"
        "        body_crit = ''\n"
        "        if fn_low.endswith(('.txt', '.md', '.csv')):\n"
        "          try:\n"
        "            body_crit = open(fp_src, 'r', encoding='utf-8', errors='replace').read(40000)\n"
        "          except Exception:\n"
        "            body_crit = ''\n"
        "        elif fn_low.endswith('.docx') and any(k in fn_low for k in ('criteria', 'memo', 'dc-', 'ec-', 'basis', 'spec', 'addend')):\n"
        "          try:\n"
        "            with zipfile.ZipFile(fp_src) as zdx:\n"
        "              rxml = ET.fromstring(zdx.read('word/document.xml'))\n"
        "              b_el = next((c for c in rxml if c.tag.endswith('}body')), rxml)\n"
        "              dl = []\n"
        "              for ch in b_el:\n"
        "                tg = ch.tag.rsplit('}', 1)[-1]\n"
        "                if tg == 'p':\n"
        "                  pt = ' '.join(''.join(ch.itertext()).split())\n"
        "                  if pt: dl.append(pt)\n"
        "                elif tg == 'tbl':\n"
        "                  for tr in ch:\n"
        "                    if tr.tag.rsplit('}', 1)[-1] != 'tr': continue\n"
        "                    cs = [' '.join(' '.join(''.join(p.itertext()).split()) for p in tc.iter() if p.tag.rsplit('}', 1)[-1] == 'p').strip() for tc in tr if tc.tag.rsplit('}', 1)[-1] == 'tc']\n"
        "                    cs = [c for c in cs if c]\n"
        "                    if cs: dl.append(' | '.join(cs))\n"
        "              body_crit = '\\n'.join(dl)[:60000]\n"
        "          except Exception:\n"
        "            body_crit = ''\n"
        "        if not is_sup and body_crit and re.search(r'(?:status\\s*:\\s*(?:superseded|cancell?ed|obsolete)|^\\s*[*#\\[]*\\s*(?:superseded|cancell?ed|obsolete|do\\s+not\\s+use)\\b)', body_crit[:800], re.I | re.M):\n"
        "          is_sup = True\n"
        "        if body_crit and any(k in fn_low for k in ('criteria', 'memo', 'dc-', 'ec-', 'basis', 'spec', 'addend')):\n"
        "          criteria_blobs.append((rel_src, body_crit))\n"
        "        if ext_p in ('.pdf', '.dxf', '.docx', '.doc', '.md', '.txt'):\n"
        "          yr_m = list(YEAR_ED_RE.finditer(stem_p))\n"
        "          rv_m = list(REV_ED_RE.finditer(stem_p))\n"
        "          if yr_m or rv_m:\n"
        "            yv = int(yr_m[-1].group(1)) if yr_m else 0\n"
        "            rmaj, rmin = 0, 0\n"
        "            if rv_m:\n"
        "              g1, g2, g3 = rv_m[-1].group(1), rv_m[-1].group(2), rv_m[-1].group(3)\n"
        "              if g1:\n"
        "                rmaj = int(g1) if g1.isdigit() else (ord(g1.upper()) - ord('A') + 1)\n"
        "              elif g2:\n"
        "                ps = g2.split('.'); rmaj = int(ps[0]); rmin = int(ps[1]) if len(ps) > 1 and ps[1].isdigit() else 0\n"
        "              elif g3:\n"
        "                rmaj = int(g3)\n"
        "            can = AG_STD_RE.sub(r'\\1', REV_ED_RE.sub('_', YEAR_ED_RE.sub('_', stem_p)))\n"
        "            can = re.sub(r'[^a-z0-9]+', '_', can).strip('_')\n"
        "            if len(can) >= 6:\n"
        "              ver_groups.setdefault((can, ext_p), []).append(((yv, rmaj, rmin), fn, fn_low, stem_p))\n"
        "        if is_sup:\n"
        "          superseded_doc_names.add(fn_low)\n"
        "          superseded_doc_stems.add(stem_p)\n"
        "        else:\n"
        "          if fn not in gov_doc_names:\n"
        "            gov_doc_names.append(fn)\n"
        "        if fn not in proj_doc_names:\n"
        "          proj_doc_names.append(fn)\n"
        "        proj_doc_tokens.add(fn_low)\n"
        "        proj_doc_tokens.add(stem_p)\n"
        "        for tok in re.split(r'[\\s._-]+', stem_p):\n"
        "          if len(tok) >= 4 and tok not in ('project', 'final', 'draft', 'copy', 'data', 'spec', 'plan', 'report', 'sheet', 'file', 'manual', 'notes', 'general'):\n"
        "            proj_doc_tokens.add(tok)\n"
        "        for code_tok in re.findall(r'\\b\\d{2}[ _-]\\d{2}[ _-]\\d{2}\\b|\\b[a-z]{1,4}-\\d{2,4}\\b', stem_p):\n"
        "          proj_doc_tokens.add(code_tok)\n"
        "          proj_doc_tokens.add(code_tok.replace('_', ' ').replace('-', ' '))\n"
        "          proj_doc_tokens.add(code_tok.replace(' ', '_').replace('-', '_'))\n"
        "  # Version-Lattice dominance quarantine\n"
        "  for _gk, vlist in ver_groups.items():\n"
        "    if len(vlist) >= 2:\n"
        "      yrs = [x[0][0] for x in vlist]\n"
        "      rvs = [(x[0][1], x[0][2]) for x in vlist]\n"
        "      if (all(y > 0 for y in yrs) and len(set(yrs)) >= 2) or (all(r > (0, 0) for r in rvs) and len(set(rvs)) >= 2):\n"
        "        max_e = max(x[0] for x in vlist)\n"
        "        for ed, fn, fn_low, stem_p in vlist:\n"
        "          if ed < max_e:\n"
        "            superseded_doc_names.add(fn_low)\n"
        "            superseded_doc_stems.add(stem_p)\n"
        "            if fn in gov_doc_names:\n"
        "              gov_doc_names.remove(fn)\n"
        "  # Prose-Declared Non-Adoption quarantine\n"
        "  for src_rel, cbody in criteria_blobs:\n"
        "    for mneg in NEG_AUTH_RE.finditer(cbody):\n"
        "      win_n = re.sub(r'[_\\-\\s]+', ' ', cbody[max(0, mneg.start() - 240):min(len(cbody), mneg.end() + 45)].lower())\n"
        "      prot_sp = [re.sub(r'[_\\-\\s]+', ' ', rm.group(1).lower()) for rm in REP_BY_RE.finditer(win_n)]\n"
        "      for _fp, r_src, fn, fn_low, stem_p, _ex in all_ws_files:\n"
        "        if r_src == src_rel:\n"
        "          continue\n"
        "        dkeys = [fn_low]\n"
        "        mc = re.search(r'([a-z]{2,5}[_\\-\\s]\\d+[-_]\\d+(?:[-_]\\d+)?)', stem_p)\n"
        "        if mc:\n"
        "          dkeys.append(re.sub(r'[_\\-]+', ' ', mc.group(1)))\n"
        "        mcsi = re.search(r'(?:^|[^0-9])(\\d{2})[_\\-\\s](\\d{2})[_\\-\\s](\\d{2})(?:$|[^0-9])', stem_p)\n"
        "        if mcsi:\n"
        "          dkeys.append(f'{mcsi.group(1)} {mcsi.group(2)} {mcsi.group(3)}')\n"
        "        for dk in dkeys:\n"
        "          dkn = re.sub(r'[_\\-\\s]+', ' ', dk).strip()\n"
        "          if len(dkn) < 6 or dkn not in win_n:\n"
        "            continue\n"
        "          if any(dkn in ps for ps in prot_sp):\n"
        "            pre_r = win_n.split('superseded by')[0].split('replaced by')[0]\n"
        "            if dkn not in pre_r:\n"
        "              continue\n"
        "          if re.fullmatch(r'\\d{2} \\d{2} \\d{2}', dkn) and 'excerpt' in win_n and 'excerpt' not in fn_low:\n"
        "            continue\n"
        "          superseded_doc_names.add(fn_low)\n"
        "          superseded_doc_stems.add(stem_p)\n"
        "          if fn in gov_doc_names:\n"
        "            gov_doc_names.remove(fn)\n"
        "          break\n"
        "  # Theorem 110: Build Workspace Catalogue/SKU Universe when vendor/catalog/pricing files exist\n"
        "  SKU_RE = re.compile(r'\\b([A-Z]{2,8}(?:[-_][A-Z0-9]{1,8}){0,3}[-_]?\\d[A-Z0-9._-]{0,16})\\b')\n"
        "  NON_SKU_PREF = ('ASCE','AISC','ACI','NEC','ASHRAE','SDI','AISI','ASTM','NFPA','IBC','IEEE','OSHA','GSA','NIST','CTI','SMACNA','AMCA','ANSI','NEMA','ISO','UFC','UFM','RFI','ASI','NCR','REV','ITEM','CELL','PLANT','SHEET','TABLE','FIG','SEC','ART','MOD','CASE','SCEN','RUN','TEST','LOAD','LINE','NODE','ELEM','GRID','ZONE','AREA','ROOM','FLOOR','ROOF','CT-','CH-','WP-','MP-','BH-','TP-','CB-','VMT','KGI','PW-','DC-','EC-')\n"
        "  def _is_sku(tk):\n"
        "    s = (tk or '').strip().upper()\n"
        "    if len(s) < 5 or len(s) > 24 or re.fullmatch(r'[A-Z]{1,3}[-_]?\\d{1,2}', s):\n"
        "      return False\n"
        "    if not re.fullmatch(r'[A-Z]{2,8}(?:[-_][A-Z0-9]{1,8}){0,3}[-_]?\\d[A-Z0-9._-]{0,16}', s):\n"
        "      return False\n"
        "    return not any(s.startswith(p) for p in NON_SKU_PREF)\n"
        "  def _nsku(tk):\n"
        "    return re.sub(r'[^A-Z0-9]+', '', (tk or '').upper())\n"
        "  cat_tokens = set()\n"
        "  all_ws_sku_norms = set()\n"
        "  cat_files = [t for t in all_ws_files if any(k in t[1].lower() for k in ('vendor', 'catalog', 'submittal', 'pricing', 'equipment', 'product', 'manufacturer', 'schedule'))]\n"
        "  if zip_paths and cat_files:\n"
        "    ws_scanned_cat = 0\n"
        "    for fp_c, rel_c, _fn_c, fn_l_c, _st_c, ext_c in all_ws_files:\n"
        "      if ws_scanned_cat >= 45:\n"
        "        break\n"
        "      is_cat_src = any(k in rel_c.lower() for k in ('vendor', 'catalog', 'submittal', 'pricing', 'equipment', 'product', 'manufacturer', 'schedule', 'library'))\n"
        "      if not is_cat_src and ext_c not in ('.md', '.txt', '.csv', '.json', '.xlsx'):\n"
        "        continue\n"
        "      ws_scanned_cat += 1\n"
        "      txt_c = ''\n"
        "      try:\n"
        "        if ext_c in ('.txt', '.md', '.csv', '.json', '.yaml', '.yml'):\n"
        "          txt_c = open(fp_c, 'r', encoding='utf-8', errors='replace').read(50000)\n"
        "        elif ext_c == '.docx':\n"
        "          with zipfile.ZipFile(fp_c) as zc:\n"
        "            txt_c = re.sub(r'<[^>]+>', ' ', zc.read('word/document.xml').decode('utf-8', errors='replace'))[:50000]\n"
        "        elif ext_c == '.xlsx':\n"
        "          try:\n"
        "            import openpyxl as _ox\n"
        "            wbc = _ox.load_workbook(fp_c, data_only=True, read_only=True)\n"
        "            parts_c = []\n"
        "            for snc in wbc.sheetnames[:10]:\n"
        "              for ri_c, rc_row in enumerate(wbc[snc].iter_rows(values_only=True)):\n"
        "                if ri_c > 220:\n"
        "                  break\n"
        "                parts_c.append(' '.join(str(x) for x in rc_row if x is not None))\n"
        "            wbc.close()\n"
        "            txt_c = '\\n'.join(parts_c)[:60000]\n"
        "          except Exception:\n"
        "            pass\n"
        "        elif ext_c == '.pdf' and is_cat_src:\n"
        "          pp = subprocess.run(['pdftotext', '-l', '25', fp_c, '-'], capture_output=True, text=True, timeout=8)\n"
        "          if pp.returncode == 0 and pp.stdout:\n"
        "            txt_c = unicodedata.normalize('NFKC', pp.stdout[:60000])\n"
        "          else:\n"
        "            try:\n"
        "              import pypdf as _pp\n"
        "              rdc = _pp.PdfReader(fp_c)\n"
        "              txt_c = unicodedata.normalize('NFKC', ' '.join((pg.extract_text() or '') for pg in rdc.pages[:25])[:60000])\n"
        "            except Exception:\n"
        "              pass\n"
        "      except Exception:\n"
        "        txt_c = ''\n"
        "      if txt_c:\n"
        "        for msk in SKU_RE.finditer(txt_c.upper()):\n"
        "          tk = msk.group(1).strip('._-')\n"
        "          if _is_sku(tk):\n"
        "            all_ws_sku_norms.add(_nsku(tk))\n"
        "            if is_cat_src:\n"
        "              cat_tokens.add(tk)\n"
        "  if os.path.isdir(pdir):\n"
        "    proj_files = []\n"
        "    for dp, _, fns in os.walk(pdir):\n"
        "      for fn in sorted(fns):\n"
        "        if not fn.startswith('.'):\n"
        "          proj_files.append(os.path.relpath(os.path.join(dp, fn), root).replace('\\\\', '/'))\n"
        "    if len(proj_files) >= 2:\n"
        "      unread = [pf for pf in proj_files if os.path.basename(pf).lower() not in refs_blob]\n"
        "      read_cnt = len(proj_files) - len(unread)\n"
        "      req_cnt = min(len(proj_files), max(2, math.ceil(0.5 * len(proj_files))))\n"
        "      if read_cnt < req_cnt:\n"
        "        issues.append(f'insufficient project input coverage ({read_cnt}/{len(proj_files)} read); inspect unread project files: {unread[:6]}')\n"
        "try:\n"
        "  import openpyxl\n"
        "  _has_openpyxl = True\n"
        "except Exception:\n"
        "  _has_openpyxl = False\n"
        "if _has_openpyxl:\n"
        "  if not xlsx_blobs:\n"
        "    for root in roots:\n"
        "      odir = os.path.join(root, 'output')\n"
        "      if os.path.isdir(odir):\n"
        "        for dp, _, fns in os.walk(odir):\n"
        "          for fn in sorted(fns):\n"
        "            if fn.lower().endswith('.xlsx') and not fn.startswith('.'):\n"
        "              fp = os.path.join(dp, fn)\n"
        "              try:\n"
        "                xlsx_blobs.append((fp, open(fp, 'rb').read()))\n"
        "              except Exception:\n"
        "                pass\n"
        "  for label, raw in xlsx_blobs:\n"
        "    if not raw.startswith(b'PK\\x03\\x04'):\n"
        "      continue\n"
        "    try:\n"
        "      wb = openpyxl.load_workbook(io.BytesIO(raw), data_only=True)\n"
        "      wb_raw = openpyxl.load_workbook(io.BytesIO(raw), data_only=False)\n"
        "    except Exception as xe:\n"
        "      issues.append(f'corrupt/unreadable XLSX rejected: {label} ({xe})')\n"
        "      continue\n"
        "    blank = []\n"
        "    dummy_cells = 0\n"
        "    total_data_cells = 0\n"
        "    uneval_formulas = 0\n"
        "    uneval_samples = []\n"
        "    for s in wb.sheetnames:\n"
        "      ws = wb[s]\n"
        "      ws_raw = wb_raw[s]\n"
        "      rows = [r for r in ws.iter_rows(max_row=40, values_only=True) if any(c is not None and str(c).strip() != '' for c in r)]\n"
        "      if len(rows) <= 1:\n"
        "        blank.append(s)\n"
        "      for r in rows[1:]:\n"
        "        for c in r:\n"
        "          if c is not None and str(c).strip() != '':\n"
        "            total_data_cells += 1\n"
        "            if str(c).strip().lower() in DUMMY:\n"
        "              dummy_cells += 1\n"
        "      for r_idx, (row_raw, row_val) in enumerate(zip(ws_raw.iter_rows(max_row=250, max_col=40, values_only=True), ws.iter_rows(max_row=250, max_col=40, values_only=True)), start=1):\n"
        "        for c_idx, (cv_raw, cv_val) in enumerate(zip(row_raw, row_val), start=1):\n"
        "          if isinstance(cv_raw, str) and cv_raw.startswith('=') and cv_val is None:\n"
        "            uneval_formulas += 1\n"
        "            if len(uneval_samples) < 5:\n"
        "              uneval_samples.append(f'{s}!R{r_idx}C{c_idx}')\n"
        "    if len(wb.sheetnames) >= 2 and len(blank) > len(wb.sheetnames) / 2:\n"
        "      issues.append(f'{label} has {len(blank)}/{len(wb.sheetnames)} blank sheets: {blank[:6]}')\n"
        "    if total_data_cells >= 4 and (dummy_cells / total_data_cells) >= 0.5:\n"
        "      issues.append(f'{label} contains placeholder cells ({dummy_cells}/{total_data_cells}); replace with computed values')\n"
        "    if uneval_formulas >= 1:\n"
        "      issues.append(f'unevaluated Excel formulas detected in {label} ({uneval_formulas} formula cells evaluate to None under data_only=True, e.g. {uneval_samples}); write computed Python numeric values directly (or recalculate via LibreOffice)')\n"
        "    # Theorems 48, 53 & 61: Template sheet/header/row-completeness & blank-template register cardinality audit\n"
        "    REG_NAME_KEYS = ('register', 'requirement', 'compliance', 'criteria', 'checklist')\n"
        "    REG_HDR_ID = ('req_id', 'req id', 'requirement', 'clause', 'criterion', 'rule_id', 'code_ref')\n"
        "    REG_HDR_VAL = ('status', 'compliance', 'citation', 'source', 'limit', 'target', 'threshold', 'value', 'check')\n"
        "    preseeded_by_sheet = {}\n"
        "    out_bn = os.path.basename(label.split(':')[-1]).lower()\n"
        "    if out_bn in tpl_xlsx_schemas:\n"
        "      try:\n"
        "        twb = openpyxl.load_workbook(tpl_xlsx_schemas[out_bn], data_only=True)\n"
        "        missing_sheets = [s for s in twb.sheetnames if s not in wb.sheetnames]\n"
        "        if missing_sheets:\n"
        "          issues.append(f'template sheet schema violated in {label}: missing sheet(s) {missing_sheets[:6]}')\n"
        "        for s in twb.sheetnames:\n"
        "          if s not in wb.sheetnames:\n"
        "            continue\n"
        "          trows = [r for r in twb[s].iter_rows(max_row=5, values_only=True) if any(c is not None and str(c).strip() != '' for c in r)]\n"
        "          if not trows:\n"
        "            continue\n"
        "          thdrs = [str(c).strip().lower() for c in trows[0] if c is not None and str(c).strip() != '']\n"
        "          if len(thdrs) < 2:\n"
        "            continue\n"
        "          orows = [r for r in wb[s].iter_rows(max_row=6, values_only=True) if any(c is not None and str(c).strip() != '' for c in r)]\n"
        "          otokens = {str(c).strip().lower() for r in orows for c in r if c is not None and str(c).strip() != ''}\n"
        "          kept = sum(1 for h in thdrs if h in otokens)\n"
        "          if (kept / len(thdrs)) < 0.70:\n"
        "            issues.append(f'template header schema violated in {label} sheet {s!r}: kept only {kept}/{len(thdrs)} template header columns; preserve original template headers')\n"
        "          n_hdr = len(thdrs)\n"
        "          tpl_all = list(twb[s].iter_rows(max_row=250, max_col=max(n_hdr + 4, 20), values_only=True))\n"
        "          hdr_pos = next((i for i, r in enumerate(tpl_all[:6]) if any(c is not None and str(c).strip() != '' for c in r)), 0)\n"
        "          preseeded = []\n"
        "          for r in tpl_all[hdr_pos + 1:]:\n"
        "            non_empty = [c for c in r if c is not None and str(c).strip() != '']\n"
        "            if not non_empty or len(non_empty) >= n_hdr:\n"
        "              continue\n"
        "            k0 = str(r[0]).strip() if len(r) > 0 and r[0] is not None and str(r[0]).strip() != '' else (str(r[1]).strip() if len(r) > 1 and r[1] is not None and str(r[1]).strip() != '' else '')\n"
        "            if k0 and len(k0) <= 60:\n"
        "              preseeded.append((k0, len(non_empty)))\n"
        "          preseeded_by_sheet[s] = len(preseeded)\n"
        "          if len(preseeded) >= 3:\n"
        "            out_row_min_fill = {}\n"
        "            out_row_counts = {}\n"
        "            for orow in wb[s].iter_rows(max_row=300, max_col=max(n_hdr + 4, 20), values_only=True):\n"
        "              o_non = [c for c in orow if c is not None and str(c).strip() != '']\n"
        "              if not o_non:\n"
        "                continue\n"
        "              for ci in (0, 1):\n"
        "                if len(orow) > ci and orow[ci] is not None and str(orow[ci]).strip() != '':\n"
        "                  ok_key = str(orow[ci]).strip().lower()\n"
        "                  out_row_counts[ok_key] = out_row_counts.get(ok_key, 0) + 1\n"
        "                  prev = out_row_min_fill.get(ok_key)\n"
        "                  out_row_min_fill[ok_key] = len(o_non) if prev is None else min(prev, len(o_non))\n"
        "            unfilled = [k for k, tpl_cnt in preseeded if out_row_min_fill.get(k.lower(), 0) <= tpl_cnt]\n"
        "            if (len(unfilled) / len(preseeded)) > 0.20:\n"
        "              issues.append(f'template register rows unpopulated in {label} sheet {s!r} ({len(unfilled)}/{len(preseeded)} rows unfilled or left blank above appended duplicates, e.g. {unfilled[:8]}); populate template rows IN-PLACE')\n"
        "      except Exception:\n"
        "        pass\n"
        "    # Theorems 61 & 71: Catch stub blank-template XLSX registers and ungrounded textbook-only citations\n"
        "    for s in wb.sheetnames:\n"
        "      if preseeded_by_sheet.get(s, 0) >= 1:\n"
        "        continue\n"
        "      ws = wb[s]\n"
        "      all_s_rows = [r for r in ws.iter_rows(max_row=250, max_col=30, values_only=True) if any(c is not None and str(c).strip() != '' for c in r)]\n"
        "      if not all_s_rows:\n"
        "        continue\n"
        "      hdr_blob = ' '.join(str(c).strip().lower() for c in all_s_rows[0] if c is not None)\n"
        "      sname_low = s.lower()\n"
        "      is_reg_sheet = (\n"
        "        any(k in sname_low for k in REG_NAME_KEYS)\n"
        "        or (any(k in out_bn for k in REG_NAME_KEYS) and any(k in hdr_blob for k in REG_HDR_ID))\n"
        "        or (any(k in hdr_blob for k in REG_HDR_ID) and any(k in hdr_blob for k in REG_HDR_VAL))\n"
        "      )\n"
        "      if is_reg_sheet:\n"
        "        xhdr_cols = [str(c).strip().lower() if c is not None else '' for c in all_s_rows[0]]\n"
        "        xdoc_col_idx = next((idx for idx, cn in enumerate(xhdr_cols) if cn in ('document', 'source', 'source_doc', 'source_document', 'file', 'filename', 'doc', 'doc_id', 'reference', 'authority')), None)\n"
        "        xcl_col_idx = next((idx for idx, cn in enumerate(xhdr_cols) if cn in ('clause', 'section', 'clause_ref', 'code_ref', 'article', 'table', 'clause_id')), None)\n"
        "        real_data_rows = []\n"
        "        grounded_rows = 0\n"
        "        sup_hits_x = []\n"
        "        bad_brief_x = []\n"
        "        blank_cl_x = 0\n"
        "        cited_gov_x = set()\n"
        "        PH_CL = {'', 'n/a', 'na', 'tbd', 'none', 'general', 'all', 'various', '-', '--', 'unknown', 'todo'}\n"
        "        for r in all_s_rows[1:]:\n"
        "          vals = [str(c).strip() for c in r if c is not None and str(c).strip() != '']\n"
        "          if len(vals) >= 2 and not all(v.lower() in DUMMY for v in vals):\n"
        "            real_data_rows.append(vals[0])\n"
        "            row_low = ' '.join(vals).lower()\n"
        "            if proj_doc_tokens and any(tok in row_low for tok in proj_doc_tokens):\n"
        "              grounded_rows += 1\n"
        "            for gfn in gov_doc_names:\n"
        "              gstem = os.path.splitext(gfn.lower())[0]\n"
        "              if gfn.lower() in row_low or (len(gstem) >= 4 and gstem in row_low):\n"
        "                cited_gov_x.add(gfn)\n"
        "            if xdoc_col_idx is not None and xdoc_col_idx < len(r) and r[xdoc_col_idx] is not None:\n"
        "              dcell_x = str(r[xdoc_col_idx]).strip().lower()\n"
        "              if dcell_x in ('task.md', 'prompt', 'brief', 'project brief', 'task brief') or 'templates/' in dcell_x:\n"
        "                bad_brief_x.append(f'{vals[0]}->{dcell_x}')\n"
        "              if superseded_doc_stems and dcell_x and not SUP_DISCLAIMER_RE.search(row_low):\n"
        "                if any(sn in dcell_x for sn in superseded_doc_names) or any(len(ss) >= 5 and ss in dcell_x for ss in superseded_doc_stems):\n"
        "                  sup_hits_x.append(f'{vals[0]}->{dcell_x}')\n"
        "            if xcl_col_idx is not None:\n"
        "              cl_v = str(r[xcl_col_idx]).strip().lower() if (xcl_col_idx < len(r) and r[xcl_col_idx] is not None) else ''\n"
        "              if cl_v in PH_CL:\n"
        "                blank_cl_x += 1\n"
        "        if sup_hits_x:\n"
        "          issues.append(f'superseded-document authority citation in {label} sheet {s!r}: {sup_hits_x[:5]}; citing a superseded/cancelled document as authority forfeits the register family — replace with governing document')\n"
        "        if bad_brief_x:\n"
        "          issues.append(f'non-governing brief/template citation in {label} sheet {s!r}: {bad_brief_x[:5]}; cite real governing workspace documents (e.g. {(gov_doc_names or proj_doc_names)[:5]}), never task.md or templates')\n"
        "        if xcl_col_idx is not None and len(real_data_rows) >= 8 and blank_cl_x >= 3 and (blank_cl_x / len(real_data_rows)) >= 0.25:\n"
        "          issues.append(f'register precision risk (Theorem 115) in {label} sheet {s!r}: {blank_cl_x}/{len(real_data_rows)} rows have empty/placeholder clause values (N/A/TBD/General); ungrounded rows risk voiding precision < 0.60 — cite specific section/table/clause numbers or drop speculative rows')\n"
        "        if len(real_data_rows) < 8:\n"
        "          issues.append(f'stub requirements/compliance register rejected in {label} sheet {s!r}: only {len(real_data_rows)} row(s) filed (minimum >= 8 distinct requirements required to prevent register forfeit); run shared.project_requirements_miner on workspace and populate every requirement row')\n"
        "        elif len(proj_doc_names) >= 2 and proj_doc_tokens and grounded_rows == 0:\n"
        "          issues.append(f'ungrounded requirements register in {label} sheet {s!r}: 0/{len(real_data_rows)} rows cite actual workspace documents ({(gov_doc_names or proj_doc_names)[:6]}); cite exact governing filenames')\n"
        "        elif allow_soft_register_breadth and len(gov_doc_names) >= 4:\n"
        "          target_rows_x = max(18, min(35, 2 * len(gov_doc_names)))\n"
        "          target_docs_x = min(len(gov_doc_names), max(3, math.ceil(0.35 * len(gov_doc_names))))\n"
        "          if len(real_data_rows) < target_rows_x or (len(gov_doc_names) >= 5 and len(cited_gov_x) < target_docs_x):\n"
        "            uncited_x = [g for g in gov_doc_names if g not in cited_gov_x][:6]\n"
        "            issues.append(f'register breadth warning (Theorem 101): {label} sheet {s!r} filed only {len(real_data_rows)} rows across {len(cited_gov_x)}/{len(gov_doc_names)} governing docs (target >= {target_rows_x} rows, >= {target_docs_x} docs); extra valid governing rows are neutral while omitted clauses forfeit physical families — run shared.project_requirements_miner on uncited governing docs {uncited_x}')\n"
        "# Theorem 71: Audit CSV requirements/constraint registers inside ZIP or output/\n"
        "REG_NAME_KEYS_CSV = ('register', 'requirement', 'compliance', 'criteria', 'checklist', 'constraint')\n"
        "REG_HDR_ID_CSV = ('req_id', 'req id', 'requirement', 'clause', 'criterion', 'rule_id', 'code_ref', 'document')\n"
        "REG_HDR_VAL_CSV = ('status', 'compliance', 'citation', 'source', 'limit', 'target', 'threshold', 'value', 'applies_to', 'items_bound')\n"
        "if not csv_blobs:\n"
        "  for root in roots:\n"
        "    odir = os.path.join(root, 'output')\n"
        "    if os.path.isdir(odir):\n"
        "      for dp, _, fns in os.walk(odir):\n"
        "        for fn in sorted(fns):\n"
        "          if fn.lower().endswith('.csv') and not fn.startswith('.'):\n"
        "            fp = os.path.join(dp, fn)\n"
        "            try:\n"
        "              csv_blobs.append((fp, open(fp, 'rb').read()))\n"
        "            except Exception:\n"
        "              pass\n"
        "for clabel, craw in csv_blobs:\n"
        "  cbn = os.path.basename(clabel.split(':')[-1]).lower()\n"
        "  try:\n"
        "    ctext = craw.decode('utf-8', errors='replace')\n"
        "    crows = [r for r in csv.reader(io.StringIO(ctext)) if any(c.strip() != '' for c in r)]\n"
        "  except Exception:\n"
        "    continue\n"
        "  if not crows:\n"
        "    continue\n"
        "  chdr = ' '.join(c.strip().lower() for c in crows[0])\n"
        "  is_csv_reg = (\n"
        "    any(k in cbn for k in REG_NAME_KEYS_CSV)\n"
        "    and (any(k in chdr for k in REG_HDR_ID_CSV) or any(k in chdr for k in REG_HDR_VAL_CSV))\n"
        "  )\n"
        "  if is_csv_reg:\n"
        "    chdr_cols = [c.strip().lower() for c in crows[0]]\n"
        "    doc_col_idx = next((idx for idx, cn in enumerate(chdr_cols) if cn in ('document', 'source', 'source_doc', 'source_document', 'file', 'filename', 'doc', 'doc_id', 'reference', 'authority')), None)\n"
        "    cl_col_idx = next((idx for idx, cn in enumerate(chdr_cols) if cn in ('clause', 'section', 'clause_ref', 'code_ref', 'article', 'table', 'clause_id')), None)\n"
        "    exact_fn_set = {fn.lower() for fn in proj_doc_names} | {os.path.splitext(fn.lower())[0] for fn in proj_doc_names}\n"
        "    doc_code_set = set()\n"
        "    for fn in proj_doc_names:\n"
        "      for ct in re.findall(r'\\b\\d{2}[ _-]\\d{2}[ _-]\\d{2}\\b|\\b[a-z]{1,4}-\\d{2,4}\\b', os.path.splitext(fn.lower())[0]):\n"
        "        doc_code_set.add(ct)\n"
        "        doc_code_set.add(ct.replace('_', ' '))\n"
        "    creal = []\n"
        "    cgrounded = 0\n"
        "    cdoc_col_grounded = 0\n"
        "    csup_hits = []\n"
        "    cbad_brief = []\n"
        "    cblank_cl = 0\n"
        "    ccited_gov = set()\n"
        "    PH_CL_C = {'', 'n/a', 'na', 'tbd', 'none', 'general', 'all', 'various', '-', '--', 'unknown', 'todo'}\n"
        "    for r in crows[1:]:\n"
        "      vals = [c.strip() for c in r if c.strip() != '']\n"
        "      if len(vals) >= 2 and not all(v.lower() in DUMMY for v in vals):\n"
        "        creal.append(vals[0])\n"
        "        rlow = ' '.join(vals).lower()\n"
        "        if proj_doc_tokens and any(tok in rlow for tok in proj_doc_tokens):\n"
        "          cgrounded += 1\n"
        "        for gfn in gov_doc_names:\n"
        "          gstem = os.path.splitext(gfn.lower())[0]\n"
        "          if gfn.lower() in rlow or (len(gstem) >= 4 and gstem in rlow):\n"
        "            ccited_gov.add(gfn)\n"
        "        if doc_col_idx is not None and doc_col_idx < len(r):\n"
        "          dcell = r[doc_col_idx].strip().lower()\n"
        "          if dcell in ('task.md', 'prompt', 'brief', 'project brief', 'task brief') or 'templates/' in dcell:\n"
        "            cbad_brief.append(f'{vals[0]}->{dcell}')\n"
        "          if dcell and (any(ef in dcell for ef in exact_fn_set) or any(ct in dcell for ct in doc_code_set)):\n"
        "            cdoc_col_grounded += 1\n"
        "          if dcell and superseded_doc_stems and not SUP_DISCLAIMER_RE.search(rlow):\n"
        "            if any(sn in dcell for sn in superseded_doc_names) or any(len(ss) >= 5 and ss in dcell for ss in superseded_doc_stems):\n"
        "              csup_hits.append(f'{vals[0]}->{dcell}')\n"
        "        if cl_col_idx is not None:\n"
        "          cl_c = r[cl_col_idx].strip().lower() if cl_col_idx < len(r) else ''\n"
        "          if cl_c in PH_CL_C:\n"
        "            cblank_cl += 1\n"
        "    if csup_hits:\n"
        "      issues.append(f'superseded-document authority citation in {clabel}: {csup_hits[:5]}; citing a superseded/cancelled document as authority forfeits the register family — replace with governing document')\n"
        "    if cbad_brief:\n"
        "      issues.append(f'non-governing brief/template citation in {clabel}: {cbad_brief[:5]}; cite real governing workspace documents (e.g. {(gov_doc_names or proj_doc_names)[:5]}), never task.md or templates')\n"
        "    if cl_col_idx is not None and len(creal) >= 8 and cblank_cl >= 3 and (cblank_cl / len(creal)) >= 0.25:\n"
        "      issues.append(f'register precision risk (Theorem 115) in {clabel}: {cblank_cl}/{len(creal)} rows have empty/placeholder clause values (N/A/TBD/General); ungrounded rows risk voiding precision < 0.60 — cite specific section/table/clause numbers or drop speculative rows')\n"
        "    if len(creal) < 8:\n"
        "      issues.append(f'stub CSV requirements/constraint register rejected in {clabel}: only {len(creal)} row(s) filed (minimum >= 8 required to prevent register forfeit); run shared.project_requirements_miner on workspace and populate every requirement row')\n"
        "    elif len(proj_doc_names) >= 2 and proj_doc_tokens and cgrounded == 0:\n"
        "      issues.append(f'ungrounded CSV register in {clabel}: 0/{len(creal)} rows cite actual workspace documents ({(gov_doc_names or proj_doc_names)[:6]}); cite exact governing filenames')\n"
        "    elif doc_col_idx is not None and len(proj_doc_names) >= 2 and proj_doc_tokens and (cdoc_col_grounded / len(creal)) < 0.35:\n"
        "      issues.append(f'column-scoped ungrounded CSV register in {clabel}: only {cdoc_col_grounded}/{len(creal)} rows put actual workspace filenames in column {chdr_cols[doc_col_idx]!r} (expected exact governing filenames such as {(gov_doc_names or proj_doc_names)[:6]}, NOT generic prose titles)')\n"
        "    elif allow_soft_register_breadth and len(gov_doc_names) >= 4:\n"
        "      target_rows_c = max(18, min(35, 2 * len(gov_doc_names)))\n"
        "      target_docs_c = min(len(gov_doc_names), max(3, math.ceil(0.35 * len(gov_doc_names))))\n"
        "      if len(creal) < target_rows_c or (len(gov_doc_names) >= 5 and len(ccited_gov) < target_docs_c):\n"
        "        uncited_c = [g for g in gov_doc_names if g not in ccited_gov][:6]\n"
        "        issues.append(f'register breadth warning (Theorem 101): {clabel} filed only {len(creal)} rows across {len(ccited_gov)}/{len(gov_doc_names)} governing docs (target >= {target_rows_c} rows, >= {target_docs_c} docs); extra valid governing rows are neutral while omitted clauses forfeit physical families — run shared.project_requirements_miner on uncited governing docs {uncited_c}')\n"
        "# Theorem 77: Full-format CSV column-header parity & JSON key-schema parity against templates/\n"
        "for clabel, craw in csv_blobs:\n"
        "  cbn = os.path.basename(clabel.split(':')[-1]).lower()\n"
        "  if cbn in tpl_csv_schemas:\n"
        "    try:\n"
        "      trows = [r for r in csv.reader(io.StringIO(open(tpl_csv_schemas[cbn], 'r', encoding='utf-8', errors='replace').read())) if any(c.strip() != '' for c in r)]\n"
        "      orows = [r for r in csv.reader(io.StringIO(craw.decode('utf-8', errors='replace'))) if any(c.strip() != '' for c in r)]\n"
        "      if trows and orows:\n"
        "        th = [c.strip().lower() for c in trows[0] if c.strip()]\n"
        "        oh = {c.strip().lower() for c in orows[0] if c.strip()}\n"
        "        miss_c = [c for c in th if c not in oh]\n"
        "        if miss_c:\n"
        "          issues.append(f'CSV template header mismatch in {clabel}: missing column(s) {miss_c[:8]}')\n"
        "    except Exception:\n"
        "      pass\n"
        "if not json_blobs:\n"
        "  for root in roots:\n"
        "    odir = os.path.join(root, 'output')\n"
        "    if os.path.isdir(odir):\n"
        "      for dp, _, fns in os.walk(odir):\n"
        "        for fn in sorted(fns):\n"
        "          if fn.lower().endswith('.json') and not fn.startswith('.'):\n"
        "            fp = os.path.join(dp, fn)\n"
        "            try:\n"
        "              json_blobs.append((fp, open(fp, 'rb').read()))\n"
        "            except Exception:\n"
        "              pass\n"
        "for jlabel, jraw in json_blobs:\n"
        "  jbn = os.path.basename(jlabel.split(':')[-1]).lower()\n"
        "  if jbn in tpl_json_schemas:\n"
        "    try:\n"
        "      tobj = json.loads(open(tpl_json_schemas[jbn], 'r', encoding='utf-8', errors='replace').read())\n"
        "      oobj = json.loads(jraw.decode('utf-8', errors='replace'))\n"
        "      if isinstance(tobj, dict) and isinstance(oobj, dict):\n"
        "        miss_k = [k for k in tobj.keys() if k not in oobj]\n"
        "        if miss_k:\n"
        "          issues.append(f'JSON template schema mismatch in {jlabel}: missing top-level key(s) {miss_k[:8]}')\n"
        "        for k, tv in tobj.items():\n"
        "          ov = oobj.get(k)\n"
        "          if isinstance(tv, list) and tv and isinstance(tv[0], dict) and isinstance(ov, list) and ov and isinstance(ov[0], dict):\n"
        "            miss_nk = [nk for nk in tv[0].keys() if nk not in ov[0]]\n"
        "            if miss_nk:\n"
        "              issues.append(f'JSON template item schema mismatch in {jlabel}[{k!r}]: missing field(s) {miss_nk[:8]}')\n"
        "    except Exception:\n"
        "      pass\n"
        "# Theorem 90: Executable Pre-Finish Numeric & Constraint-Assertion Audit on .xlsx/.csv deliverables\n"
        "ERR_TOKS = {'#ref!', '#div/0!', '#value!', '#name?', '#n/a', '#num!', 'nan', 'inf', '-inf'}\n"
        "def _to_float(v):\n"
        "  if isinstance(v, bool) or v is None:\n"
        "    return None\n"
        "  if isinstance(v, (int, float)):\n"
        "    return None if (v != v or abs(v) == float('inf')) else float(v)\n"
        "  s = str(v).strip().replace(',', '')\n"
        "  if not s:\n"
        "    return None\n"
        "  pct = s.endswith('%')\n"
        "  if pct:\n"
        "    s = s[:-1].strip()\n"
        "  try:\n"
        "    fv = float(s)\n"
        "    return (fv / 100.0) if pct else fv\n"
        "  except Exception:\n"
        "    return None\n"
        "def _audit_table_constraints(tlabel, rows):\n"
        "  if not rows:\n"
        "    return\n"
        "  err_hits = []\n"
        "  viol_hits = []\n"
        "  hdr_idx = None\n"
        "  hdrs = []\n"
        "  for ri, r in enumerate(rows[:6]):\n"
        "    str_cells = [str(c).strip().lower() for c in r if c is not None and str(c).strip()]\n"
        "    if len(str_cells) >= 2 and any(k in ' '.join(str_cells) for k in ('util', 'dcr', 'd/c', 'demand', 'capacity', 'allowable', 'limit', 'status', 'pass', 'cost', 'price', 'qty', 'quantity', 'size')):\n"
        "      hdr_idx = ri\n"
        "      hdrs = [str(c).strip().lower() if c is not None else '' for c in r]\n"
        "      break\n"
        "  util_cols = [i for i, h in enumerate(hdrs) if any(k in h for k in ('utilization', 'dcr', 'd/c', 'd_c', 'demand_capacity', 'stress_ratio')) and not any(ex in h for ex in ('void', 'aspect', 'poisson', 'gear', 'slender', 'compression'))]\n"
        "  dem_cols = [i for i, h in enumerate(hdrs) if any(k in h for k in ('demand', 'applied', 'actual_drop', 'voltage_drop_pct')) and 'capacity' not in h and 'limit' not in h]\n"
        "  cap_cols = [i for i, h in enumerate(hdrs) if any(k in h for k in ('capacity', 'allowable', 'max_limit', 'limit_pct')) and 'demand' not in h]\n"
        "  def _mode_key(h):\n"
        "    s = re.sub(r'(?:demand|applied|actual|capacity|allowable|max_limit|limit)', '', h)\n"
        "    s = re.sub(r'_(?:psf|plf|kip|kips|psi|ksi|mpa|kpa|pct|lb|lbs|ft|in|a|v)$', '', s.strip('_ '))\n"
        "    return re.sub(r'[^a-z0-9]+', '_', s).strip('_')\n"
        "  dem_cap_pairs = []\n"
        "  if len(dem_cols) == 1 and len(cap_cols) == 1:\n"
        "    dem_cap_pairs.append((dem_cols[0], cap_cols[0]))\n"
        "  else:\n"
        "    for dc in dem_cols:\n"
        "      mk = _mode_key(hdrs[dc])\n"
        "      if not mk:\n"
        "        continue\n"
        "      for cc in cap_cols:\n"
        "        if _mode_key(hdrs[cc]) == mk:\n"
        "          dem_cap_pairs.append((dc, cc))\n"
        "          break\n"
        "  qty_col = next((i for i, h in enumerate(hdrs) if h in ('quantity', 'qty', 'count')), None)\n"
        "  uprice_col = next((i for i, h in enumerate(hdrs) if h in ('unit_price', 'unit_cost', 'unit_rate', 'unit_price_usd', 'unit_cost_usd')), None)\n"
        "  ext_col = next((i for i, h in enumerate(hdrs) if h in ('extended_price', 'extended_cost', 'ext_price', 'line_total', 'extended_price_usd', 'extended_cost_usd')), None)\n"
        "  arith_hits = []\n"
        "  for ri, r in enumerate(rows):\n"
        "    r_text = ' '.join(str(c).lower() for c in r if c is not None)\n"
        "    for ci, c in enumerate(r):\n"
        "      if isinstance(c, float) and (c != c or abs(c) == float('inf')):\n"
        "        err_hits.append(f'R{ri+1}C{ci+1}=NaN/Inf')\n"
        "      elif isinstance(c, str) and c.strip().lower() in ERR_TOKS:\n"
        "        err_hits.append(f'R{ri+1}C{ci+1}={c.strip()}')\n"
        "    if hdr_idx is not None and ri > hdr_idx and not any(b in r_text for b in ('baseline', 'existing', 'before', 'unmitigated')):\n"
        "      for uc in util_cols:\n"
        "        if uc < len(r):\n"
        "          fv = _to_float(r[uc])\n"
        "          if fv is not None and fv > 1.005:\n"
        "            viol_hits.append(f'R{ri+1} {hdrs[uc]}={fv:.3f}>1.0')\n"
        "      for dc, cc in dem_cap_pairs:\n"
        "        if dc < len(r) and cc < len(r):\n"
        "          dv = _to_float(r[dc])\n"
        "          cv = _to_float(r[cc])\n"
        "          if dv is not None and cv is not None and cv > 0 and dv > cv * 1.005:\n"
        "            viol_hits.append(f'R{ri+1} {hdrs[dc]}={dv:.3g}>{hdrs[cc]}={cv:.3g}')\n"
        "      if qty_col is not None and uprice_col is not None and ext_col is not None and max(qty_col, uprice_col, ext_col) < len(r):\n"
        "        qv = _to_float(r[qty_col])\n"
        "        uv = _to_float(r[uprice_col])\n"
        "        ev = _to_float(r[ext_col])\n"
        "        if qv is not None and uv is not None and ev is not None and qv > 0 and uv > 0:\n"
        "          exp_e = qv * uv\n"
        "          if abs(exp_e - ev) > max(0.05, 0.01 * abs(exp_e)):\n"
        "            arith_hits.append(f'R{ri+1} {qv:g}*{uv:g}={exp_e:.2f}!={ev:.2f}')\n"
        "  if err_hits:\n"
        "    issues.append(f'numeric/formula error cell(s) in {tlabel}: {err_hits[:6]}')\n"
        "  if viol_hits:\n"
        "    issues.append(f'constraint assertion warning: design violation(s) in {tlabel}: {viol_hits[:6]}; repair violating rows so demand <= capacity (DCR <= 1.0) before finish')\n"
        "  if arith_hits:\n"
        "    issues.append(f'constraint assertion warning: line-item arithmetic mismatch in {tlabel}: {arith_hits[:6]}; verify quantity * unit_price == extended_price')\n"
        "SKU_COL_RE = re.compile(r'^(?:cell_?)?(?:model|sku|part_?(?:no|num|number|id)|catalog(?:ue)?_?(?:no|id)?|product_?(?:id|code|model)?|equipment_?model|deck_?(?:type|profile|model)|fastener_?(?:sku|model)|inverter_?model|cable_?(?:sku|code))$', re.I)\n"
        "ungrounded_skus = []\n"
        "def _check_sku_candidate(src_lbl, raw_val):\n"
        "  if len(cat_tokens) < 3:\n"
        "    return\n"
        "  for msk in SKU_RE.finditer(str(raw_val or '').upper()):\n"
        "    tk = msk.group(1).strip('._-')\n"
        "    if _is_sku(tk) and _nsku(tk) not in all_ws_sku_norms:\n"
        "      if (src_lbl, tk) not in ungrounded_skus:\n"
        "        ungrounded_skus.append((src_lbl, tk))\n"
        "for xlabel, xraw in xlsx_blobs:\n"
        "  try:\n"
        "    wb_c = openpyxl.load_workbook(io.BytesIO(xraw), data_only=True)\n"
        "    max_sheet_rows = 0\n"
        "    for sn in wb_c.sheetnames:\n"
        "      rows_c = [list(r) for r in wb_c[sn].iter_rows(max_row=400, values_only=True) if any(v is not None for v in r)]\n"
        "      max_sheet_rows = max(max_sheet_rows, max(0, len(rows_c) - 1))\n"
        "      _audit_table_constraints(f'{xlabel}[{sn}]', rows_c[:200])\n"
        "      if len(cat_tokens) >= 3 and len(rows_c) >= 2:\n"
        "        hdr_s = [re.sub(r'[^a-z0-9]+', '_', str(c or '').strip().lower()).strip('_') for c in rows_c[0]]\n"
        "        sku_cols = [ci for ci, h in enumerate(hdr_s) if SKU_COL_RE.match(h)]\n"
        "        for rr in rows_c[1:]:\n"
        "          for ci in sku_cols:\n"
        "            if ci < len(rr) and rr[ci] is not None:\n"
        "              _check_sku_candidate(f'{xlabel}[{sn}]', rr[ci])\n"
        "    if min_xlsx_rows > 0 and 'register' not in xlabel.lower() and max_sheet_rows < min_xlsx_rows:\n"
        "      issues.append(f'under-populated workbook {xlabel}: max populated sheet has {max_sheet_rows} data rows (prompt requires at least {min_xlsx_rows} rows)')\n"
        "    if expected_xlsx_sheets and 'register' not in xlabel.lower():\n"
        "      low_sn = {sn.strip().lower() for sn in wb_c.sheetnames}\n"
        "      miss_sh = [es for es in expected_xlsx_sheets if es.strip().lower() not in low_sn]\n"
        "      if miss_sh:\n"
        "        issues.append(f'missing prompt-named workbook sheet(s) in {xlabel}: {miss_sh[:5]} (present: {wb_c.sheetnames[:8]})')\n"
        "  except Exception:\n"
        "    pass\n"
        "for clabel, craw in csv_blobs:\n"
        "  try:\n"
        "    rows_c = [r for r in csv.reader(io.StringIO(craw.decode('utf-8', errors='replace'))) if any(v.strip() for v in r)][:200]\n"
        "    _audit_table_constraints(clabel, rows_c)\n"
        "    if len(cat_tokens) >= 3 and len(rows_c) >= 2 and 'register' not in clabel.lower():\n"
        "      hdr_s = [re.sub(r'[^a-z0-9]+', '_', str(c or '').strip().lower()).strip('_') for c in rows_c[0]]\n"
        "      sku_cols = [ci for ci, h in enumerate(hdr_s) if SKU_COL_RE.match(h)]\n"
        "      for rr in rows_c[1:]:\n"
        "        for ci in sku_cols:\n"
        "          if ci < len(rr):\n"
        "            _check_sku_candidate(clabel, rr[ci])\n"
        "  except Exception:\n"
        "    pass\n"
        "if dxf_texts:\n"
        "  DXF_NULL_RE = re.compile(r'\\b([A-Z][A-Z0-9_]{2,24})\\s*[:=]\\s*(?:None|NULL|TBD|N/A|NaN|TODO|\\?\\?\\?)\\b', re.I)\n"
        "  for dlabel, dtxt in dxf_texts:\n"
        "    null_hits = list(dict.fromkeys(re.sub(r'\\s+', ' ', m.group(0).strip()) for m in DXF_NULL_RE.finditer(dtxt)))[:6]\n"
        "    if null_hits:\n"
        "      issues.append(f'unfilled/null DXF schedule field(s) in {dlabel}: {null_hits}; populate every required numeric/schedule tag before finish')\n"
        "if len(cat_tokens) >= 3 and dxf_texts:\n"
        "  DXF_SKU_CTX = re.compile(r'(?:(?:cell\\s+)?model|sku|part\\s*(?:no|number)?|deck\\s*(?:type|profile)|equipment\\s*model)\\s*[:=\\s]+([A-Z]{2,8}(?:[-_][A-Z0-9]{1,8}){0,3}[-_]?\\d[A-Z0-9._-]{0,16})', re.I)\n"
        "  for dlabel, dtxt in dxf_texts:\n"
        "    for mdx in DXF_SKU_CTX.finditer(dtxt):\n"
        "      _check_sku_candidate(dlabel, mdx.group(1))\n"
        "    # Also check standalone DXF text entities when a MODEL header exists in the DXF\n"
        "    if re.search(r'\\bmodel\\b|\\bsku\\b', dtxt, re.I):\n"
        "      for dln in dtxt.splitlines():\n"
        "        ds = dln.strip()\n"
        "        if _is_sku(ds):\n"
        "          _check_sku_candidate(dlabel, ds)\n"
        "if ungrounded_skus:\n"
        "  cat_sorted = sorted(cat_tokens)\n"
        "  for slbl, bad_tk in ungrounded_skus[:5]:\n"
        "    near = difflib.get_close_matches(bad_tk, cat_sorted, n=5, cutoff=0.4)\n"
        "    hint_near = f'; nearest valid workspace catalog codes: {near}' if near else f'; sample valid catalog codes: {cat_sorted[:6]}'\n"
        "    issues.append(f'ungrounded catalogue SKU/model {bad_tk!r} in {slbl} (not found in any workspace vendor/catalog file{hint_near})')\n"
        "print(json.dumps(issues))\n"
    )
    try:
        if isinstance(bridge, LocalWorkspaceBridge):
            import subprocess

            proc = subprocess.run(
                [sys.executable, "-"],
                input=py_audit,
                cwd=str(bridge.workdir),
                capture_output=True,
                text=True,
                timeout=30,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                parsed = json.loads(proc.stdout.strip().splitlines()[-1])
                if isinstance(parsed, list):
                    issues.extend(str(x) for x in parsed)
        else:
            b64_audit = base64.b64encode(zlib.compress(py_audit.encode("utf-8"), level=9)).decode("ascii")
            res = await bridge.run_command(
                f'python3 -c "import base64,zlib;exec(zlib.decompress(base64.b64decode({b64_audit!r})))"'
            )
            if res.exit_code == 0 and res.stdout.strip():
                parsed = json.loads(res.stdout.strip().splitlines()[-1])
                if isinstance(parsed, list):
                    issues.extend(str(x) for x in parsed)
    except Exception:
        pass
    return issues


async def _audit_ifc_deliverables_via_bridge(
    bridge: TaskBridge,
    ifc_paths: list[str],
) -> list[str]:
    """Universal IFC BIM integrity gate: validates ISO-10303-21 header, IfcProductDefinitionShape wrapping,
    and ifcopenshell geometry tessellation (eliminating IfcShapeRepresentation cast errors before finish)."""
    if not ifc_paths:
        return []
    py_ifc = (
        "import json, os\n"
        f"ifc_paths = {ifc_paths!r}\n"
        "issues = []\n"
        "for ip in ifc_paths:\n"
        "  if not os.path.isfile(ip):\n"
        "    continue\n"
        "  raw = open(ip, 'rb').read()\n"
        "  if len(raw) < 100 or b'ISO-10303-21' not in raw[:512]:\n"
        "    issues.append(f'invalid/stub IFC file rejected (missing ISO-10303-21 header): {ip} ({len(raw)}B)')\n"
        "    continue\n"
        "  try:\n"
        "    import ifcopenshell\n"
        "    m = ifcopenshell.open(ip)\n"
        "    prods = [e for e in m.by_type('IfcProduct') if getattr(e, 'Representation', None) is not None]\n"
        "    bad_reps = []\n"
        "    for e in prods:\n"
        "      rep = e.Representation\n"
        "      if not rep.is_a('IfcProductRepresentation'):\n"
        "        bad_reps.append(f'{getattr(e, \"Name\", e.is_a())}:{rep.is_a()}')\n"
        "    if bad_reps:\n"
        "      issues.append(f'invalid IFC Representation in {ip} (must wrap IfcShapeRepresentation inside IfcProductDefinitionShape): {bad_reps[:6]}')\n"
        "    elif prods:\n"
        "      try:\n"
        "        import ifcopenshell.geom\n"
        "        settings = ifcopenshell.geom.settings()\n"
        "        tess_errs = []\n"
        "        for e in prods[:20]:\n"
        "          try:\n"
        "            ifcopenshell.geom.create_shape(settings, e)\n"
        "          except Exception as te:\n"
        "            tess_errs.append(f'{getattr(e, \"Name\", e.is_a())}:{str(te)[:80]}')\n"
        "        if tess_errs and len(tess_errs) == len(prods[:20]):\n"
        "          issues.append(f'IFC geometry tessellation failed on all {len(tess_errs)} checked products in {ip}: {tess_errs[:4]}')\n"
        "      except Exception:\n"
        "        pass\n"
        "  except ImportError:\n"
        "    pass\n"
        "  except Exception as exc:\n"
        "    issues.append(f'unparseable IFC file {ip}: {exc}')\n"
        "print(json.dumps(issues))\n"
    )
    try:
        if isinstance(bridge, LocalWorkspaceBridge):
            import subprocess

            proc = subprocess.run(
                [sys.executable, "-c", py_ifc],
                cwd=str(bridge.workdir),
                capture_output=True,
                text=True,
                timeout=30,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                parsed = json.loads(proc.stdout.strip().splitlines()[-1])
                return [str(x) for x in parsed] if isinstance(parsed, list) else []
        else:
            res = await bridge.run_command(f"python3 -c {shlex.quote(py_ifc)}")
            if res.exit_code == 0 and res.stdout.strip():
                parsed = json.loads(res.stdout.strip().splitlines()[-1])
                return [str(x) for x in parsed] if isinstance(parsed, list) else []
    except Exception:
        return []
    return []


async def _extract_binary_via_bridge(bridge: TaskBridge, path: str, raw: bytes) -> dict[str, object]:
    """Theorem 21: Auto-extract PDF/XLSX/DOCX inside the task container to avoid binary context pollution."""
    lower = path.lower()
    quoted = shlex.quote(path)

    if raw.startswith(b"%PDF") or lower.endswith(".pdf"):
        cmd = (
            f"pdftotext {quoted} - 2>/dev/null || python3 -c "
            f"\"import pypdf; r=pypdf.PdfReader({path!r}); print('\\n'.join(p.extract_text() or '' for p in r.pages))\""
        )
        res = await bridge.run_command(cmd)
        text = unicodedata.normalize("NFKC", res.stdout.strip())
        if res.exit_code == 0 and text:
            return {
                "ok": True,
                "path": path,
                "auto_extracted_from": "pdf",
                "raw_bytes": len(raw),
                "truncated": len(text) > _MAX_EXTRACTED_CHARS,
                "content": text[:_MAX_EXTRACTED_CHARS],
            }

    if raw.startswith(b"PK\x03\x04") and lower.endswith(".xlsx"):
        py_code = (
            f"import openpyxl; wb=openpyxl.load_workbook({path!r}, data_only=True); "
            "out=[]; "
            "[out.append(f'=== SHEET: {s} ===\\n' + '\\n'.join("
            "'\\t'.join('' if c is None else str(c) for c in row) "
            "for row in wb[s].iter_rows(max_row=80, values_only=True) if any(c is not None for c in row))) "
            "for s in wb.sheetnames]; print('\\n\\n'.join(out))"
        )
        res = await bridge.run_command(f"python3 -c {shlex.quote(py_code)}")
        text = res.stdout.strip()
        if res.exit_code == 0 and text:
            return {
                "ok": True,
                "path": path,
                "auto_extracted_from": "xlsx",
                "raw_bytes": len(raw),
                "truncated": len(text) > _MAX_EXTRACTED_CHARS,
                "content": text[:_MAX_EXTRACTED_CHARS],
            }

    if raw.startswith(b"PK\x03\x04") and lower.endswith(".docx"):
        try:
            text = extract_docx_structured_text(raw, max_chars=_MAX_EXTRACTED_CHARS + 2000).strip()
            if text:
                return {
                    "ok": True,
                    "path": path,
                    "auto_extracted_from": "docx",
                    "raw_bytes": len(raw),
                    "truncated": len(text) > _MAX_EXTRACTED_CHARS,
                    "content": text[:_MAX_EXTRACTED_CHARS],
                }
        except Exception:
            pass
        py_code = (
            f"import zipfile, xml.etree.ElementTree as ET; "
            f"z=zipfile.ZipFile({path!r}); root=ET.fromstring(z.read('word/document.xml')); "
            "txt='\\n'.join(''.join(p.itertext()) for p in root.iter() if p.tag.endswith('}p') and ''.join(p.itertext()).strip()); "
            "print(txt)"
        )
        res = await bridge.run_command(f"python3 -c {shlex.quote(py_code)}")
        text = res.stdout.strip()
        if res.exit_code == 0 and text:
            return {
                "ok": True,
                "path": path,
                "auto_extracted_from": "docx",
                "raw_bytes": len(raw),
                "truncated": len(text) > _MAX_EXTRACTED_CHARS,
                "content": text[:_MAX_EXTRACTED_CHARS],
            }

    if raw.startswith(b"PK\x03\x04") and lower.endswith(".zip"):
        try:
            with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
                bad = zf.testzip()
                infos = [zi for zi in zf.infolist() if not zi.is_dir()]
                members = [{"name": zi.filename, "bytes": zi.file_size} for zi in infos[:80]]
                return {
                    "ok": True,
                    "path": path,
                    "auto_extracted_from": "zip",
                    "raw_bytes": len(raw),
                    "valid_zip": bad is None,
                    "corrupt_member": bad,
                    "member_count": len(infos),
                    "members": members,
                    "content": "\n".join(f"{m['name']} ({m['bytes']} B)" for m in members),
                }
        except Exception as zexc:
            return {
                "ok": False,
                "path": path,
                "auto_extracted_from": "zip",
                "raw_bytes": len(raw),
                "valid_zip": False,
                "error": f"Invalid zip archive: {zexc}",
            }

    return {
        "ok": True,
        "path": path,
        "binary": True,
        "raw_bytes": len(raw),
        "hint": (
            "Binary file detected (omitted raw bytes to protect context). "
            "Inspect it via run_command using an appropriate CLI/Python parser."
        ),
    }


def _is_binary_bytes(raw: bytes) -> bool:
    head = raw[:4096]
    return head.startswith(b"%PDF") or head.startswith(b"PK\x03\x04") or (b"\x00" in head)


def _resolve_visual_tile_crop(
    tile_spec: str | None,
    crop: list[float] | None,
    overlap_delta: float = 0.05,
) -> list[float] | None:
    """Theorem 78: Resolve overlapping tile shorthand ('2x2:1'..'2x2:4', '3x3:1'..'3x3:9', 'title_block') to [x0,y0,x1,y1]."""
    if isinstance(crop, (list, tuple)) and len(crop) == 4:
        try:
            x0, y0, x1, y1 = [max(0.0, min(1.0, float(v))) for v in crop]
            if x1 > x0 + 0.01 and y1 > y0 + 0.01:
                return [x0, y0, x1, y1]
        except Exception:
            pass
    if not tile_spec:
        return None
    spec = str(tile_spec).strip().lower()
    if spec in ("title_block", "titleblock", "revision_block", "rev_block"):
        return [0.65, 0.70, 1.0, 1.0]
    m_quad = re.fullmatch(r"(?:q|quad|quadrant)[_-]?([1-4])", spec)
    if m_quad:
        spec = f"2x2:{m_quad.group(1)}"
    m_grid = re.fullmatch(r"([2-4])x([2-4])[:/_-]([1-9][0-9]?)", spec)
    if m_grid:
        cols, rows, idx = int(m_grid.group(1)), int(m_grid.group(2)), int(m_grid.group(3))
        if 1 <= idx <= cols * rows:
            r_i = (idx - 1) // cols
            c_i = (idx - 1) % cols
            x0 = max(0.0, c_i / cols - (overlap_delta if c_i > 0 else 0.0))
            x1 = min(1.0, (c_i + 1) / cols + (overlap_delta if c_i < cols - 1 else 0.0))
            y0 = max(0.0, r_i / rows - (overlap_delta if r_i > 0 else 0.0))
            y1 = min(1.0, (r_i + 1) / rows + (overlap_delta if r_i < rows - 1 else 0.0))
            return [round(x0, 4), round(y0, 4), round(x1, 4), round(y1, 4)]
    return None


async def _render_visual_via_bridge(
    bridge: TaskBridge,
    path: str,
    page: int = 1,
    crop: list[float] | None = None,
    max_dim: int = 1536,
    tile: str | None = None,
) -> dict[str, Any]:
    """Theorems 76 & 78: Render PDF page, DXF plan, or raster image with optional overlapping ROI tile to compact base64 PNG/JPEG."""
    page_idx = max(1, int(page or 1))
    dim_cap = max(256, min(2048, int(max_dim or 1536)))
    crop_box = _resolve_visual_tile_crop(tile_spec=tile, crop=crop)

    py_vis = (
        "import io, json, os, subprocess, tempfile, uuid\n"
        f"path = {path!r}\n"
        f"page = {page_idx}\n"
        f"crop = {crop_box!r}\n"
        f"max_dim = {dim_cap}\n"
        "if not os.path.isfile(path):\n"
        "  print(json.dumps({'ok': False, 'error': f'Visual file not found: {path}'}))\n"
        "  raise SystemExit(0)\n"
        "low = path.lower()\n"
        "img = None\n"
        "raw_mime = 'image/png'\n"
        "raw_bytes = None\n"
        "num_pages = 1\n"
        "try:\n"
        "  from PIL import Image\n"
        "  has_pil = True\n"
        "except Exception:\n"
        "  has_pil = False\n"
        "if low.endswith('.pdf'):\n"
        "  rendered_png = None\n"
        "  try:\n"
        "    import pypdfium2 as pdfium\n"
        "    doc = pdfium.PdfDocument(path)\n"
        "    num_pages = len(doc)\n"
        "    p_i = min(max(1, page), max(1, num_pages)) - 1\n"
        "    img = doc[p_i].render(scale=2.5).to_pil()\n"
        "  except Exception:\n"
        "    img = None\n"
        "  if img is None:\n"
        "    try:\n"
        "      import fitz\n"
        "      doc = fitz.open(path)\n"
        "      num_pages = len(doc)\n"
        "      p_i = min(max(1, page), max(1, num_pages)) - 1\n"
        "      pix = doc[p_i].get_pixmap(dpi=180)\n"
        "      rendered_png = pix.tobytes('png')\n"
        "      if has_pil:\n"
        "        img = Image.open(io.BytesIO(rendered_png))\n"
        "    except Exception:\n"
        "      pass\n"
        "  if img is None and rendered_png is None:\n"
        "    with tempfile.TemporaryDirectory() as td:\n"
        "      out_pref = os.path.join(td, 'p')\n"
        "      r = subprocess.run(['pdftoppm', '-png', '-r', '180', '-f', str(page), '-l', str(page), path, out_pref], capture_output=True)\n"
        "      pngs = sorted(f for f in os.listdir(td) if f.endswith('.png'))\n"
        "      if r.returncode == 0 and pngs:\n"
        "        rendered_png = open(os.path.join(td, pngs[0]), 'rb').read()\n"
        "        if has_pil:\n"
        "          img = Image.open(io.BytesIO(rendered_png))\n"
        "  if img is None and rendered_png is not None:\n"
        "    raw_bytes = rendered_png\n"
        "elif low.endswith('.dxf'):\n"
        "  try:\n"
        "    import ezdxf, matplotlib\n"
        "    matplotlib.use('Agg')\n"
        "    import matplotlib.pyplot as plt\n"
        "    from ezdxf.addons.drawing import RenderContext, Frontend\n"
        "    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend\n"
        "    doc = ezdxf.readfile(path)\n"
        "    fig = plt.figure(figsize=(10, 10), dpi=160)\n"
        "    ax = fig.add_axes([0, 0, 1, 1])\n"
        "    ctx = RenderContext(doc)\n"
        "    Frontend(ctx, MatplotlibBackend(ax)).draw_layout(doc.modelspace(), finalize=True)\n"
        "    buf = io.BytesIO()\n"
        "    fig.savefig(buf, format='png', dpi=160, bbox_inches='tight')\n"
        "    plt.close(fig)\n"
        "    raw_bytes = buf.getvalue()\n"
        "    if has_pil:\n"
        "      img = Image.open(io.BytesIO(raw_bytes))\n"
        "  except Exception as exc:\n"
        "    print(json.dumps({'ok': False, 'error': f'DXF visual render failed: {exc}'}))\n"
        "    raise SystemExit(0)\n"
        "else:\n"
        "  if has_pil:\n"
        "    try:\n"
        "      img = Image.open(path)\n"
        "    except Exception as exc:\n"
        "      print(json.dumps({'ok': False, 'error': f'Image open failed: {exc}'}))\n"
        "      raise SystemExit(0)\n"
        "  else:\n"
        "    raw_bytes = open(path, 'rb').read()\n"
        "    if low.endswith(('.jpg', '.jpeg')):\n"
        "      raw_mime = 'image/jpeg'\n"
        "    elif low.endswith('.webp'):\n"
        "      raw_mime = 'image/webp'\n"
        "w, h, ow, oh, cw, ch = 0, 0, 0, 0, 0, 0\n"
        "if img is not None:\n"
        "  img = img.convert('RGB')\n"
        "  ow, oh = img.size\n"
        "  if crop is not None:\n"
        "    box = (int(crop[0]*ow), int(crop[1]*oh), max(int(crop[0]*ow)+1, int(crop[2]*ow)), max(int(crop[1]*oh)+1, int(crop[3]*oh)))\n"
        "    img = img.crop(box)\n"
        "  cw, ch = img.size\n"
        "  w, h = cw, ch\n"
        "  if max(w, h) > max_dim:\n"
        "    scale = max_dim / float(max(w, h))\n"
        "    img = img.resize((max(1, int(w*scale)), max(1, int(h*scale))))\n"
        "    w, h = img.size\n"
        "  buf = io.BytesIO()\n"
        "  img.save(buf, format='PNG', optimize=True)\n"
        "  raw_bytes = buf.getvalue()\n"
        "  raw_mime = 'image/png'\n"
        "  if len(raw_bytes) > 450000:\n"
        "    buf2 = io.BytesIO()\n"
        "    img.save(buf2, format='JPEG', quality=85)\n"
        "    raw_bytes = buf2.getvalue()\n"
        "    raw_mime = 'image/jpeg'\n"
        "if raw_bytes is None:\n"
        "  print(json.dumps({'ok': False, 'error': f'Could not render visual file {path} (install pypdfium2/pymupdf/pdftoppm/PIL)'}))\n"
        "elif len(raw_bytes) > 1500000:\n"
        "  print(json.dumps({'ok': False, 'error': f'Visual asset too large ({len(raw_bytes)}B); use crop=[x0,y0,x1,y1] or smaller max_dim'}))\n"
        "else:\n"
        "  ext = '.jpg' if raw_mime == 'image/jpeg' else ('.webp' if raw_mime == 'image/webp' else '.png')\n"
        "  out_tmp = os.path.join(tempfile.gettempdir(), f'.ple_vis_{uuid.uuid4().hex[:12]}{ext}')\n"
        "  with open(out_tmp, 'wb') as f_out:\n"
        "    f_out.write(raw_bytes)\n"
        "  ds = round(max(cw, ch) / float(max(1, max(w, h))), 2) if (cw and w) else 1.0\n"
        "  out_obj = {'ok': True, 'path': path, 'tmp_path': out_tmp, 'page': page, 'num_pages': num_pages, 'crop': crop, 'orig_width': ow, 'orig_height': oh, 'width': w, 'height': h, 'downscale_factor': ds, 'mime': raw_mime, 'bytes': len(raw_bytes)}\n"
        "  if crop is None and ds >= 1.5:\n"
        "    g_rec = 3 if ds >= 2.6 else 2\n"
        "    out_obj['recommended_grid'] = f'{g_rec}x{g_rec}'\n"
        "    out_obj['visual_zoom_hint'] = f'High-res drawing downscaled {ds}x ({ow}x{oh}->{w}x{h}); small symbols/text may be below Nyquist legibility. Re-inspect with tile=\"2x2:1\"..\"2x2:4\" or tile=\"title_block\" before counting or reading small text.'\n"
        "  print(json.dumps(out_obj))\n"
    )
    import base64

    try:
        meta: dict[str, Any]
        if isinstance(bridge, LocalWorkspaceBridge):
            import subprocess

            proc = subprocess.run(
                [sys.executable, "-c", py_vis],
                cwd=str(bridge.workdir),
                capture_output=True,
                text=True,
                timeout=30,
            )
            if proc.returncode != 0 or not proc.stdout.strip():
                return {"ok": False, "error": proc.stderr.strip()[:400] or "Visual render subprocess failed"}
            meta = json.loads(proc.stdout.strip().splitlines()[-1])
        else:
            res = await bridge.run_command(f"python3 -c {shlex.quote(py_vis)}")
            if res.exit_code != 0 or not res.stdout.strip():
                return {"ok": False, "error": (res.stderr or res.stdout).strip()[:400] or "Visual render command failed"}
            meta = json.loads(res.stdout.strip().splitlines()[-1])

        if not meta.get("ok"):
            return meta
        tmp_path = str(meta.pop("tmp_path", "")).strip()
        if not tmp_path:
            return {"ok": False, "error": "Visual renderer did not return tmp_path"}
        if isinstance(bridge, LocalWorkspaceBridge):
            raw_img = Path(tmp_path).read_bytes()
            try:
                Path(tmp_path).unlink(missing_ok=True)
            except Exception:
                pass
        else:
            # Out-of-band binary read over Protocol v1 read_file -> completely bypasses 20KB exec stdout cap!
            raw_img = await bridge.read_file(tmp_path)
            try:
                await bridge.run_command(f"rm -f {shlex.quote(tmp_path)}")
            except Exception:
                pass
        meta["b64"] = base64.b64encode(raw_img).decode("ascii")
        return meta
    except Exception as exc:
        return {"ok": False, "error": f"inspect_visual error: {exc}"}


_NUMERIC_FACT_RE = re.compile(
    r"(?:"
    r"\b\d+(?:\.\d+)?\s*(?:psf|plf|kip|kips|ksi|psi|mpa|kpa|kn|mm|cm|m|ft|in|gpm|cfm|hp|kw|kva|mw|v|a|hz|btu|ton|tons|lb|lbs|kg|fps|m/s|ft/s|sf|cf|deg|°f|°c|%|yr|yrs|years)\b"
    r"|\b(?:asce|aisc|aci|nec|ashrae|sdi|aisi|astm|ibc|nfpa)\s*[\d.-]+"
    r"|[A-Za-z_][A-Za-z0-9_ /()-]{1,28}\s*[:=]\s*\$?\s*-?\d+(?:,\d{3})*(?:\.\d+)?"
    r")",
    flags=re.IGNORECASE,
)


def _extract_numeric_fact_lines(text: str, max_lines: int = 10, max_line_chars: int = 140) -> list[str]:
    """Theorem 47: Retain high-signal numeric/unit/code lines during observation compaction."""
    if not text:
        return []
    facts: list[str] = []
    seen: set[str] = set()
    for raw_line in text.splitlines():
        line = " ".join(raw_line.strip().split())
        if len(line) < 6:
            continue
        if _NUMERIC_FACT_RE.search(line):
            clipped = line[:max_line_chars]
            key = clipped.lower()
            if key not in seen:
                seen.add(key)
                facts.append(clipped)
                if len(facts) >= max_lines:
                    break
    return facts


_SALIENT_ERROR_OR_HEADER_RE = re.compile(
    r"(?:"
    r"\b(?:error|exception|traceback|failed|failure|warning|critical|assert|violation|reject|hold|exceeds?|invalid|nan|#div/0!)\b"
    r"|^(?:from|to|cc|bcc|date|subject|rev(?:ision)?|issued|status|sheet|drawing|article|section|clause)\s*:"
    r")",
    flags=re.IGNORECASE,
)


def _distill_large_observation(
    text: str,
    max_chars: int = 16_000,
) -> tuple[str, bool]:
    """Theorem 96: Heavy-tail Pareto observation compressor preserving Head + Salient Middle + Full Tail."""
    if not text or len(text) <= max_chars:
        return text, False
    cap = max(1200, int(max_chars))
    head_n = int(cap * 0.45)
    tail_n = int(cap * 0.35)
    mid_budget = max(300, cap - head_n - tail_n - 220)
    head = text[:head_n]
    tail = text[-tail_n:]
    mid = text[head_n : len(text) - tail_n]

    priority_lines: list[str] = []
    numeric_lines: list[str] = []
    seen: set[str] = set()
    for raw_ln in mid.splitlines():
        ln = " ".join(raw_ln.strip().split())
        if len(ln) < 6:
            continue
        clipped = ln[:160]
        key = clipped.lower()
        if key in seen:
            continue
        if _SALIENT_ERROR_OR_HEADER_RE.search(ln):
            seen.add(key)
            priority_lines.append(clipped)
        elif _NUMERIC_FACT_RE.search(ln):
            seen.add(key)
            numeric_lines.append(clipped)

    chosen: list[str] = []
    used = 0
    for ln in priority_lines + numeric_lines:
        add_len = len(ln) + 1
        if used + add_len > mid_budget:
            break
        chosen.append(ln)
        used += add_len

    mid_block = "\n".join(chosen)
    marker = (
        f"\n...[Theorem 96 distilled {len(mid):,} middle chars -> "
        f"{len(chosen)} salient error/header/numeric lines; head & tail preserved]...\n"
    )
    if mid_block:
        return f"{head}{marker}{mid_block}\n...[TAIL]...\n{tail}", True
    return f"{head}{marker}{tail}", True


_PY_INLINE_CMD_RE = re.compile(r"^\s*(python3?|/[^\s]+python3?)\s+-c\s+(.*)$", flags=re.DOTALL)


def _transpile_broken_python_inline_cmd(cmd: str, force_try: bool = False) -> tuple[str, bool]:
    """Theorem 95(a): Lossless AST-verified transpiler eliminating bash quote-escaping crashes on `python3 -c`."""
    m = _PY_INLINE_CMD_RE.match(cmd or "")
    if not m:
        return cmd, False
    py_bin = m.group(1)
    rest = m.group(2).strip()
    if not rest:
        return cmd, False

    # Case 1: Model emitted literal backslash-escaped outer quotes (`python3 -c \"...\"` or `python3 -c \'...\'`)
    is_escaped_outer = rest.startswith(('\\"', "\\'"))
    # Case 2: Normal outer quote, but shlex.split fails (unbalanced nested quotes/newlines) or force_try after ec=2
    shlex_failed = False
    if not is_escaped_outer:
        try:
            toks = shlex.split(cmd)
            # Only consider single pure `python -c <code>` invocations (never rewrite chained shell pipelines!)
            if len(toks) != 3 or toks[1] != "-c":
                if not force_try:
                    return cmd, False
        except ValueError:
            shlex_failed = True
        if not shlex_failed and not force_try:
            return cmd, False

    candidates: list[str] = []
    if is_escaped_outer:
        q = rest[1]
        body = rest[2:]
        if body.endswith(f"\\{q}"):
            body = body[:-2]
        elif body.endswith(q):
            body = body[:-1]
        candidates.append(body)
        candidates.append(body.replace(f"\\{q}", q))
        candidates.append(body.replace('\\"', '"').replace("\\'", "'").replace("\\n", "\n"))
    elif len(rest) >= 2 and rest[0] in ('"', "'"):
        q = rest[0]
        body = rest[1:-1] if rest.endswith(q) else rest[1:]
        candidates.append(body)
        if q == '"':
            candidates.append(body.replace('\\"', '"').replace("\\$", "$").replace("\\`", "`"))
        else:
            candidates.append(body.replace("\\'", "'"))

    for cand in candidates:
        code = cand.strip("\r")
        if not code.strip():
            continue
        try:
            ast.parse(code)
        except SyntaxError:
            continue
        b64 = base64.b64encode(code.encode("utf-8")).decode("ascii")
        safe_cmd = f'{py_bin} -c "import base64;exec(base64.b64decode(\'{b64}\').decode(\'utf-8\'))"'
        return safe_cmd, True
    return cmd, False


_READONLY_CMD_HEADS = frozenset({"find", "ls", "cat", "head", "tail", "wc", "pdftotext", "file", "stat", "tree", "grep", "rg"})
_MUTATING_SHELL_TOKENS = (">", ">>", " tee ", "-exec", "-delete", "rm ", "mv ", "cp ", "chmod ", "mkdir ", "touch ", "sed -i", "&&", "||", ";")


def _is_pure_readonly_shell_cmd(cmd: str) -> bool:
    """Theorem 95(b): Conservative detector for strictly read-only inspection shell commands."""
    s = (cmd or "").strip()
    if not s or "\n" in s:
        return False
    if any(tok in s for tok in _MUTATING_SHELL_TOKENS):
        return False
    parts = s.split()
    if not parts:
        return False
    head = Path(parts[0]).name.lower()
    return head in _READONLY_CMD_HEADS


async def _bootstrap_workspace_dossier(
    bridge: TaskBridge,
    workdir: str,
    instruction: str,
) -> dict[str, Any] | None:
    """Theorems 45-46 & 97: Single-shot Turn-0 workspace dossier + universal RFC-5322/drawing/package metadata."""
    if not workdir:
        return None
    is_local = isinstance(bridge, LocalWorkspaceBridge)
    # On LocalWorkspaceBridge (unit tests / local runs), skip bootstrap unless standard PLE layout exists
    if is_local:
        wd = Path(workdir)
        if not ((wd / "task.md").is_file() or (wd / "templates").is_dir() or (wd / "project").is_dir()):
            return None

    # Extract any /filesystem/<slug> hint from instruction so we find the real task root even if workdir is /workspace
    fs_hints = re.findall(r"/filesystem/[A-Za-z0-9_.-]+", instruction or "")
    py_dossier = (
        "import email.parser, importlib.util, json, os, re, shutil, subprocess\n"
        f"workdir = {workdir!r}\n"
        f"fs_hints = {fs_hints!r}\n"
        f"allow_fallback_root = {not is_local!r}\n"
        "cands = []\n"
        "for c in list(fs_hints) + [workdir]:\n"
        "  if c and os.path.isdir(c) and c not in cands:\n"
        "    cands.append(c)\n"
        "if os.path.isdir('/filesystem'):\n"
        "  try:\n"
        "    for d in sorted(os.listdir('/filesystem')):\n"
        "      p = os.path.join('/filesystem', d)\n"
        "      if os.path.isdir(p) and p not in cands:\n"
        "        cands.append(p)\n"
        "  except Exception:\n"
        "    pass\n"
        "root = None\n"
        "for c in cands:\n"
        "  if os.path.isfile(os.path.join(c, 'task.md')) or os.path.isdir(os.path.join(c, 'templates')) or os.path.isdir(os.path.join(c, 'project')):\n"
        "    root = c\n"
        "    break\n"
        "if root is None and allow_fallback_root:\n"
        "  for c in ([workdir] + cands):\n"
        "    if c and os.path.isdir(c) and c not in ('/', '/tmp', '/var', '/usr', '/etc'):\n"
        "      try:\n"
        "        if any(not x.startswith('.') for x in os.listdir(c)):\n"
        "          root = c\n"
        "          break\n"
        "      except Exception:\n"
        "        pass\n"
        "if root is None:\n"
        "  print(json.dumps({}))\n"
        "  raise SystemExit(0)\n"
        "out = {'task_root': root, 'files': [], 'template_schemas': {}, 'template_row_keys': {}}\n"
        "pkgs = [p for p in ('openpyxl', 'docx', 'fitz', 'pypdf', 'pypdfium2', 'pandas', 'scipy', 'numpy', 'ezdxf', 'ifcopenshell') if importlib.util.find_spec(p) is not None]\n"
        "for cli in ('pdftotext', 'pdftoppm', 'libreoffice'):\n"
        "  if shutil.which(cli):\n"
        "    pkgs.append(cli)\n"
        "if pkgs:\n"
        "  out['installed_tools'] = pkgs\n"
        "tmd = os.path.join(root, 'task.md')\n"
        "if os.path.isfile(tmd):\n"
        "  try:\n"
        "    out['task_md_path'] = tmd\n"
        "    out['task_md'] = open(tmd, 'r', encoding='utf-8', errors='replace').read()[:8000]\n"
        "  except Exception:\n"
        "    pass\n"
        "eml_headers = []\n"
        "drawing_meta = []\n"
        "DWG_RE = re.compile(r'(?:^|[_/ -])[A-Z]-?\\d{2,3}(?:[_ .()-]|$)', re.I)\n"
        "REV_LINE_RE = re.compile(r'\\b(?:rev(?:ision)?\\s*[.:#-]?\\s*[A-Z0-9]+|issued|date\\s*[:=]|detail\\s+\\d+|el(?:ev(?:ation)?)?\\.?\\s*[+-]?\\d)', re.I)\n"
        "for dp, dirs, fns in os.walk(root):\n"
        "  dirs[:] = sorted(d for d in dirs if not d.startswith('.') and d not in ('__pycache__', 'node_modules', '.git'))\n"
        "  for fn in sorted(fns):\n"
        "    if fn.startswith('.'):\n"
        "      continue\n"
        "    fp = os.path.join(dp, fn)\n"
        "    try:\n"
        "      sz = os.path.getsize(fp)\n"
        "    except Exception:\n"
        "      sz = 0\n"
        "    rel = os.path.relpath(fp, root).replace('\\\\', '/')\n"
        "    if len(out['files']) < 120:\n"
        "      out['files'].append({'path': rel, 'bytes': sz})\n"
        "    low_rel = rel.lower()\n"
        "    if low_rel.endswith('.eml') and len(eml_headers) < 10:\n"
        "      try:\n"
        "        raw_hdr = open(fp, 'r', encoding='utf-8', errors='replace').read(4096)\n"
        "        msg_h = email.parser.HeaderParser().parsestr(raw_hdr)\n"
        "        rec = {'path': rel}\n"
        "        for hk in ('From', 'To', 'Cc', 'Date', 'Subject'):\n"
        "          hv = str(msg_h.get(hk) or '').strip()\n"
        "          if hv:\n"
        "            rec[hk.lower()] = ' '.join(hv.split())[:140]\n"
        "        if len(rec) > 1:\n"
        "          eml_headers.append(rec)\n"
        "      except Exception:\n"
        "        pass\n"
        "    elif low_rel.endswith(('.pdf', '.dxf')) and len(drawing_meta) < 10 and (any(k in low_rel for k in ('drawing', 'plan', 'sheet', 'cad')) or DWG_RE.search(fn)):\n"
        "      drec = {'path': rel, 'bytes': sz}\n"
        "      if low_rel.endswith('.pdf') and shutil.which('pdftotext'):\n"
        "        try:\n"
        "          pr = subprocess.run(['pdftotext', '-l', '2', fp, '-'], capture_output=True, text=True, timeout=4)\n"
        "          ptxt = pr.stdout if pr.returncode == 0 else ''\n"
        "          rlines = []\n"
        "          for ln in ptxt.splitlines():\n"
        "            s = ' '.join(ln.strip().split())\n"
        "            if 4 <= len(s) <= 120 and REV_LINE_RE.search(s) and s not in rlines:\n"
        "              rlines.append(s)\n"
        "              if len(rlines) >= 4:\n"
        "                break\n"
        "          if rlines:\n"
        "            drec['rev_lines'] = rlines\n"
        "          elif not ptxt.strip():\n"
        "            drec['visual_only'] = True\n"
        "        except Exception:\n"
        "          pass\n"
        "      drawing_meta.append(drec)\n"
        "if eml_headers:\n"
        "  out['correspondence_headers'] = eml_headers\n"
        "if drawing_meta:\n"
        "  out['drawing_sheets'] = drawing_meta\n"
        "if len(out['files']) > 15:\n"
        "  grouped = {}\n"
        "  for item in out['files']:\n"
        "    p = item['path']\n"
        "    d_p, b_n = (p.rsplit('/', 1) if '/' in p else ('.', p))\n"
        "    grouped.setdefault(d_p, []).append(b_n)\n"
        "  out['file_count'] = len(out['files'])\n"
        "  out['files_by_dir'] = grouped\n"
        "  del out['files']\n"
        "tdir = os.path.join(root, 'templates')\n"
        "if os.path.isdir(tdir):\n"
        "  try:\n"
        "    import openpyxl\n"
        "    for fn in sorted(os.listdir(tdir)):\n"
        "      if fn.lower().endswith('.xlsx') and not fn.startswith('.'):\n"
        "        wb = openpyxl.load_workbook(os.path.join(tdir, fn), data_only=True)\n"
        "        sheets = {}\n"
        "        row_keys_map = {}\n"
        "        for s in wb.sheetnames:\n"
        "          all_rows = [r for r in wb[s].iter_rows(max_row=120, values_only=True) if any(c is not None and str(c).strip() != '' for c in r)]\n"
        "          hdr = [str(c).strip()[:60] for c in (all_rows[0] if all_rows else []) if c is not None and str(c).strip() != ''][:24]\n"
        "          sheets[s] = hdr\n"
        "          rkeys = []\n"
        "          for r in all_rows[1:]:\n"
        "            k = str(r[0]).strip()[:40] if len(r) > 0 and r[0] is not None and str(r[0]).strip() != '' else (str(r[1]).strip()[:40] if len(r) > 1 and r[1] is not None and str(r[1]).strip() != '' else '')\n"
        "            if k:\n"
        "              rkeys.append(k)\n"
        "          if rkeys:\n"
        "            row_keys_map[s] = {'data_rows': len(all_rows) - 1, 'keys_preview': rkeys[:40]}\n"
        "        out['template_schemas'][fn] = sheets\n"
        "        if row_keys_map:\n"
        "          out['template_row_keys'][fn] = row_keys_map\n"
        "  except Exception:\n"
        "    pass\n"
        "  try:\n"
        "    import csv\n"
        "    for fn in sorted(os.listdir(tdir)):\n"
        "      if fn.startswith('.'):\n"
        "        continue\n"
        "      fp = os.path.join(tdir, fn)\n"
        "      if fn.lower().endswith('.csv') and os.path.isfile(fp):\n"
        "        rows = [r for r in csv.reader(open(fp, 'r', encoding='utf-8', errors='replace')) if any(c.strip() != '' for c in r)]\n"
        "        if rows:\n"
        "          out['template_schemas'][fn] = {'columns': [c.strip()[:60] for c in rows[0][:30]], 'data_rows': max(0, len(rows) - 1)}\n"
        "      elif fn.lower().endswith('.json') and os.path.isfile(fp):\n"
        "        obj = json.loads(open(fp, 'r', encoding='utf-8', errors='replace').read())\n"
        "        if isinstance(obj, dict):\n"
        "          sch = {}\n"
        "          for k, v in list(obj.items())[:25]:\n"
        "            if isinstance(v, list) and v and isinstance(v[0], dict):\n"
        "              sch[k] = {'list_of_keys': list(v[0].keys())[:25]}\n"
        "            elif isinstance(v, dict):\n"
        "              sch[k] = {'dict_keys': list(v.keys())[:25]}\n"
        "            else:\n"
        "              sch[k] = type(v).__name__\n"
        "          out['template_schemas'][fn] = sch\n"
        "  except Exception:\n"
        "    pass\n"
        "print(json.dumps(out))\n"
    )
    try:
        if isinstance(bridge, LocalWorkspaceBridge):
            import subprocess

            proc = subprocess.run(
                [sys.executable, "-c", py_dossier],
                cwd=str(bridge.workdir),
                capture_output=True,
                text=True,
                timeout=20,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                data = json.loads(proc.stdout.strip().splitlines()[-1])
                return data if isinstance(data, dict) and data else None
        else:
            res = await bridge.run_command(f"python3 -c {shlex.quote(py_dossier)}")
            if res.exit_code == 0 and res.stdout.strip():
                data = json.loads(res.stdout.strip().splitlines()[-1])
                return data if isinstance(data, dict) and data else None
    except Exception:
        return None
    return None


def _format_mcp_namespace_summary(tools: list[dict[str, Any]]) -> dict[str, Any]:
    """Theorems 1 & 75: Ultra-compact Turn-0 namespace histogram (~200 B vs 15 KB) preventing Turn-0 context dilution."""
    counts: dict[str, int] = {}
    for t in tools:
        name = str(t.get("name") or "").strip()
        if not name:
            continue
        ns = re.split(r"[_.:/-]", name, maxsplit=1)[0].lower() or "misc"
        counts[ns] = counts.get(ns, 0) + 1
    top_ns = dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:16])
    return {
        "total_tools": len(tools),
        "namespaces": top_ns,
        "hint": "Call mcp_list_tools(server=..., query='<namespace_or_keyword>') to inspect matching tool schemas on demand.",
    }


def _format_compact_mcp_catalog(
    tools: list[dict[str, Any]],
    max_tools: int = 150,
) -> list[dict[str, Any]]:
    """Theorem 75: Two-stage progressive-disclosure compact MCP tool index (eliminates alphabetical starvation)."""
    compact: list[dict[str, Any]] = []
    for t in tools[:max_tools]:
        schema = t.get("inputSchema") if isinstance(t.get("inputSchema"), dict) else {}
        props = schema.get("properties") if isinstance(schema.get("properties"), dict) else {}
        req = [str(k) for k in (schema.get("required") or []) if isinstance(k, str)]
        opt = [str(k) for k in props.keys() if str(k) not in req][:6]
        entry: dict[str, Any] = {
            "name": str(t.get("name") or ""),
            "desc": " ".join(str(t.get("description") or "").split())[:88],
        }
        if req:
            entry["req"] = req
        if opt:
            entry["opt"] = opt
        compact.append(entry)
    return compact


def _suggest_mcp_tools(
    query_name: str,
    all_tools: list[dict[str, Any]],
    top_k: int = 8,
) -> list[dict[str, Any]]:
    """Return top-k closest matching MCP tools by token/substring overlap when a tool name is unknown."""
    q_low = query_name.lower()
    q_tokens = {tok for tok in re.split(r"[^a-z0-9]+", q_low) if len(tok) >= 2}
    # Expand common domain synonyms so e.g. 'gmail'/'email' finds 'mail'/'message'/'thread'
    synonyms = {
        "gmail": {"mail", "email", "message", "thread", "inbox"},
        "email": {"mail", "gmail", "message", "thread", "inbox"},
        "mail": {"email", "gmail", "message", "thread", "inbox"},
        "chat": {"message", "channel", "slack", "rocketchat"},
        "rfi": {"issue", "ticket", "register", "document", "search"},
        "file": {"drive", "owncloud", "doc", "folder", "dir"},
    }
    expanded = set(q_tokens)
    for tok in list(q_tokens):
        expanded.update(synonyms.get(tok, set()))
    scored: list[tuple[int, dict[str, Any]]] = []
    for t in all_tools:
        name = str(t.get("name") or "")
        desc = str(t.get("description") or "")
        blob = f"{name} {desc}".lower()
        n_tokens = {tok for tok in re.split(r"[^a-z0-9]+", name.lower()) if len(tok) >= 2}
        score = 3 * len(expanded & n_tokens) + sum(1 for tok in expanded if tok in blob)
        if score > 0:
            scored.append((score, t))
    scored.sort(key=lambda pair: (-pair[0], str(pair[1].get("name") or "")))
    return _format_compact_mcp_catalog([t for _, t in scored[:top_k]], max_tools=top_k)


def _compute_compaction_cutoff(
    num_obs: int,
    keep_recent_obs: int,
    compaction_epoch: int = 1,
) -> int:
    """Theorem 92: Compute block-aligned epoch compaction cutoff (immutable prefix across E-1 interior turns)."""
    excess = max(0, num_obs - max(0, keep_recent_obs))
    ep = max(1, int(compaction_epoch))
    if ep <= 1:
        return excess
    return (excess // ep) * ep


def _compact_messages_for_llm(
    messages: list[dict[str, Any]],
    keep_recent_obs: int = 8,
    max_old_obs_chars: int = 600,
    compaction_epoch: int = 1,
) -> list[dict[str, Any]]:
    """Theorems 30, 47, 76 & 92: Block-aligned KV-cache-preserving numeric compaction + ephemeral W_img=1 vision compaction.

    - Preserves messages[0] (system), messages[1] (initial task + Turn-0 dossier), any pinned `task.md` read,
      and the most recent uncompacted tail verbatim.
    - Theorem 92: When `compaction_epoch = E > 1` (e.g. optimal E* = 12 for gamma=0.10, W_min=8), compacts
      older observations ONLY at fixed epoch boundaries `cutoff = floor((n - W_min) / E) * E`, keeping the
      prompt prefix bit-for-bit immutable across E-1 consecutive turns so provider KV caches stay >85% hot.
    - Theorem 76: Any multimodal list message containing an `image_url` that is NOT the immediately active
      latest message (`idx < len(messages) - 1`) is ALWAYS compacted into its lightweight text receipt so
      visual tokens remain O(V * T_img) rather than O(V * T * T_img).
    """
    obs_indices = [i for i in range(2, len(messages)) if messages[i].get("role") == "user"]
    cutoff_n = _compute_compaction_cutoff(len(obs_indices), keep_recent_obs, compaction_epoch)
    cutoff_set = set(obs_indices[:cutoff_n]) if cutoff_n > 0 else set()
    last_idx = len(messages) - 1
    compacted: list[dict[str, Any]] = []
    for idx, msg in enumerate(messages):
        raw_content = msg.get("content", "")
        # Theorem 76: Ephemeral W_img=1 compaction for older multimodal image frames
        if isinstance(raw_content, list):
            if idx == last_idx:
                compacted.append(msg)
            else:
                text_parts = [
                    str(blk.get("text", ""))
                    for blk in raw_content
                    if isinstance(blk, dict) and blk.get("type") == "text"
                ]
                summary_txt = " ".join(text_parts).strip()[:400]
                compacted.append(
                    {
                        "role": msg.get("role", "user"),
                        "content": json.dumps(
                            {
                                "observation": {
                                    "compacted_visual": True,
                                    "note": "Image frame omitted after inspection (Theorem 76 W_img=1).",
                                    "meta": summary_txt,
                                }
                            }
                        ),
                    }
                )
            continue
        if idx not in cutoff_set or len(raw_content) <= max_old_obs_chars:
            compacted.append(msg)
            continue
        try:
            parsed = json.loads(raw_content)
            obs = parsed.get("observation") if isinstance(parsed, dict) else None
            if isinstance(obs, dict):
                path_str = str(obs.get("path") or "")
                # Pin task.md specification verbatim so requirements are never forgotten
                if Path(path_str).name.lower() == "task.md":
                    compacted.append(msg)
                    continue
                receipt: dict[str, Any] = {
                    "compacted": True,
                    "ok": obs.get("ok"),
                }
                for key in ("path", "leaf_id", "auto_extracted_from", "raw_bytes", "exit_code", "server", "tool"):
                    if key in obs:
                        receipt[key] = obs[key]
                body_str = str(obs.get("content") or obs.get("stdout") or obs.get("error") or "")
                if body_str:
                    receipt["preview"] = body_str[:240]
                    receipt["omitted_chars"] = max(0, len(body_str) - 240)
                    num_facts = _extract_numeric_fact_lines(body_str, max_lines=12)
                    if num_facts:
                        receipt["numeric_facts"] = num_facts
                compacted.append({"role": "user", "content": json.dumps({"observation": receipt})})
                continue
        except Exception:
            pass
        compacted.append(
            {
                "role": "user",
                "content": raw_content[:max_old_obs_chars] + "... [compacted older observation]",
            }
        )
    return compacted


def _extract_workspace_strata(dossier: dict[str, Any] | None) -> dict[str, list[str]]:
    """Theorem 98: Extract functional directory strata from a Turn-0 workspace dossier (zero task hardcoding)."""
    if not isinstance(dossier, dict):
        return {}
    skip_tokens = ("output", "templates", "__pycache__", ".git", "node_modules")
    raw_map: dict[str, list[str]] = {}
    fbd = dossier.get("files_by_dir")
    if isinstance(fbd, dict):
        for d, fns in fbd.items():
            if isinstance(d, str) and isinstance(fns, list) and fns:
                raw_map[d.strip("/")] = [str(x) for x in fns if x]
    else:
        for item in dossier.get("files") or []:
            if isinstance(item, dict) and isinstance(item.get("path"), str):
                p = item["path"].replace("\\", "/").strip("/")
                d_p, b_n = p.rsplit("/", 1) if "/" in p else (".", p)
                raw_map.setdefault(d_p, []).append(b_n)

    strata: dict[str, list[str]] = {}
    for d_key, fns in sorted(raw_map.items()):
        if not d_key or d_key == ".":
            continue
        segs = [s.lower() for s in d_key.split("/") if s]
        if any(seg in skip_tokens for seg in segs):
            continue
        # Roll leaf subdirs under a shared 2-level discipline stratum if deeply nested, else keep directory key
        strata[d_key] = fns
    return strata


def _evaluate_stratum_coverage(
    strata: dict[str, list[str]],
    inspected_refs: list[str],
) -> tuple[list[str], list[str]]:
    """Theorem 98: Partition workspace strata into (covered_dirs, uncovered_dirs) based on agent tool refs."""
    if not strata:
        return [], []
    blob = "\n".join(inspected_refs).replace("\\", "/").lower()
    fn_counts: dict[str, int] = {}
    for fns in strata.values():
        for fn in set(f.lower() for f in fns):
            fn_counts[fn] = fn_counts.get(fn, 0) + 1
    covered: list[str] = []
    uncovered: list[str] = []
    for d_key, fns in strata.items():
        d_low = d_key.lower()
        base_low = d_low.rsplit("/", 1)[-1]
        hit = (d_low in blob) or (len(base_low) >= 4 and base_low in blob) or any(
            len(fn) >= 5 and fn_counts.get(fn.lower(), 0) == 1 and fn.lower() in blob for fn in fns[:20]
        )
        if hit:
            covered.append(d_key)
        else:
            uncovered.append(d_key)
    return covered, uncovered


class PLECoderAgent:
    """Wake-phase solver that traverses the Skill Tree top-down and logs structured traces."""

    def __init__(
        self,
        registry: SkillTreeRegistry,
        llm: LLMClient,
        max_steps: int = 40,
        crystallizer: TaskLocalCrystallizer | None = None,
        require_post_write_audit: bool | None = None,
        enforce_stratum_coverage: bool | None = None,
    ) -> None:
        self.registry = registry
        self.llm = llm
        self.max_steps = max_steps
        self.crystallizer = crystallizer or TaskLocalCrystallizer()
        self.require_post_write_audit = require_post_write_audit
        self.enforce_stratum_coverage = enforce_stratum_coverage

    async def solve(
        self,
        task: TaskMessage,
        bridge: TaskBridge,
        task_id: str | None = None,
        on_usage: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
    ) -> SolveResult:
        # Isolate per-episode task_local mutations from the permanent Skill Tree.
        task_registry = SkillTreeRegistry(self.registry.tree.clone())
        trace = EpisodeTrace(
            session=task.session,
            task_id=task_id or task.session,
            instruction=task.instruction,
        )

        # Theorem 1: Only inject the trunk (root) initially — sublinear progressive disclosure.
        trunk_view, trunk_tokens = task_registry.inspect_node(task_registry.tree.root_id)
        trace.record_node(task_registry.tree.root_id, tokens_added=trunk_tokens)

        mcp_clients: dict[str, MCPClient] = {}
        mcp_tool_cache: dict[str, list[dict[str, Any]]] = {}
        for srv in task.mcp_servers:
            s_name = str(srv.get("name", "")).strip()
            s_url = str(srv.get("url", "")).strip()
            if s_name and s_url:
                mcp_clients[s_name] = MCPClient(bridge=bridge, url=s_url)

        disable_skill_tree = os.environ.get("PLE_CODER_DISABLE_SKILL_TREE", "").strip() == "1"
        initial_payload: dict[str, object] = {
            "instruction": task.instruction,
            "workdir": task.workdir,
        }
        if not disable_skill_tree:
            initial_payload["skill_tree_trunk"] = trunk_view
        if task.mcp_servers:
            initial_payload["mcp_servers"] = task.mcp_servers
            # Theorems 1 & 75: Turn-0 ultra-compact MCP namespace summary (~200B, zero context dilution)
            # Full tool schemas stay cached in mcp_tool_cache for instant mcp_list_tools(query=...) & self-healing mcp_call.
            mcp_catalog_turn0: dict[str, Any] = {}
            for s_name, client in mcp_clients.items():
                try:
                    t_list = await client.list_tools()
                    if isinstance(t_list, list) and t_list:
                        mcp_tool_cache[s_name] = t_list
                        if len(t_list) <= 12 or os.environ.get("PLE_CODER_MCP_FLAT_DUMP", "0") == "1":
                            mcp_catalog_turn0[s_name] = {
                                "total_tools": len(t_list),
                                "tools": _format_compact_mcp_catalog(t_list, max_tools=150),
                            }
                        else:
                            mcp_catalog_turn0[s_name] = _format_mcp_namespace_summary(t_list)
                except Exception:
                    pass
            if mcp_catalog_turn0:
                initial_payload["mcp_tool_catalog"] = mcp_catalog_turn0

        requested_outputs = _extract_requested_output_files(task.instruction)
        requested_output_dirs = _extract_requested_output_dirs(task.instruction)
        expected_zip_members, expected_zip_patterns, require_zip_root = _extract_expected_zip_spec(task.instruction)
        min_xlsx_rows = extract_prompt_workbook_row_floors(task.instruction)
        expected_xlsx_sheets = extract_prompt_required_xlsx_sheets(task.instruction)
        required_memo_recipients = extract_prompt_required_memo_recipients(task.instruction)
        inspected_refs: list[str] = []

        # Theorems 45-46: Single-shot Turn-0 Workspace Dossier Bootstrapper
        dossier = await _bootstrap_workspace_dossier(
            bridge=bridge,
            workdir=task.workdir,
            instruction=task.instruction,
        )
        if dossier:
            initial_payload["workspace_dossier"] = dossier
            tmd_text = str(dossier.get("task_md") or "")
            tmd_path = str(dossier.get("task_md_path") or "")
            if tmd_path:
                inspected_refs.append(tmd_path)
            if tmd_text:
                base_dir = str(dossier.get("task_root") or "").replace("\\", "/").rstrip("/")
                tmd_zmembers, tmd_zpats, tmd_zroot = _extract_expected_zip_spec(tmd_text)
                min_xlsx_rows = max(min_xlsx_rows, extract_prompt_workbook_row_floors(tmd_text))
                for sh_n in extract_prompt_required_xlsx_sheets(tmd_text):
                    if sh_n.lower() not in {x.lower() for x in expected_xlsx_sheets}:
                        expected_xlsx_sheets.append(sh_n)
                for rk, rv in extract_prompt_required_memo_recipients(tmd_text).items():
                    required_memo_recipients.setdefault(rk, rv)
                if tmd_zroot:
                    require_zip_root = True
                for zm in tmd_zmembers:
                    if zm.lower() not in {e.lower() for e in expected_zip_members}:
                        expected_zip_members.append(zm)
                for zp_pat in tmd_zpats:
                    pk = (zp_pat.get("prefix", ""), zp_pat.get("ext", ""))
                    if pk not in {(p.get("prefix", ""), p.get("ext", "")) for p in expected_zip_patterns}:
                        expected_zip_patterns.append(zp_pat)
                for d in _extract_requested_output_dirs(tmd_text):
                    if d not in requested_output_dirs:
                        requested_output_dirs.append(d)
                for f_item in _extract_requested_output_files(tmd_text):
                    full_f = (
                        f_item
                        if f_item.startswith("/") or Path(f_item).is_absolute() or not base_dir
                        else f"{base_dir}/{f_item.lstrip('./')}"
                    )
                    if full_f not in requested_outputs:
                        requested_outputs.append(full_f)
                requested_outputs = _dedupe_output_paths(requested_outputs)

        # Theorems 84 & 85: General O(M) Cross-Channel Entity Provenance Graph Digest (<=450 tokens, zero task hardcoding)
        if os.environ.get("PLE_CODER_PROVENANCE_GRAPH", "1") != "0":
            dossier_n_files = (
                int(dossier.get("file_count") or len(dossier.get("files") or []))
                if isinstance(dossier, dict)
                else 0
            )
            if mcp_clients or dossier_n_files >= 25:
                try:
                    tmd_blob = str(dossier.get("task_md") or "") if isinstance(dossier, dict) else ""
                    prov_digest = await build_turn0_provenance_digest(
                        bridge=bridge,
                        workdir=task.workdir,
                        instruction_and_task_md=f"{task.instruction}\n{tmd_blob}",
                        mcp_clients=mcp_clients,
                        mcp_tool_cache=mcp_tool_cache,
                    )
                    if prov_digest:
                        initial_payload["provenance_graph_digest"] = prov_digest
                except Exception:
                    pass

        sys_prompt = SYSTEM_PROMPT
        if disable_skill_tree:
            sys_prompt = re.sub(
                r"SKILL TREE PROTOCOL \(IMPORTANT\):.*?(?=Available actions:)",
                (
                    "ENGINEERING EXECUTION PROTOCOL (NO-TREE ABLATION BASELINE):\n"
                    "- Solve the engineering task using run_command, read_file, write_file, inspect_visual, provenance_search, and MCP tools.\n"
                    "- Do NOT call tree_inspect, leaf_run, or crystallize_leaf (Skill Tree disabled for controlled ablation).\n"
                    "- Verify all hard constraints and populate all required deliverables cleanly before calling finish.\n\n"
                ),
                SYSTEM_PROMPT,
                flags=re.DOTALL,
            )
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": sys_prompt},
            {
                "role": "user",
                "content": json.dumps(initial_payload, indent=2),
            },
        ]

        summary = "Reached max_steps without explicit finish."
        status = "max_steps"
        hard_finish_blocks = 0
        soft_finish_blocks = 0
        max_hard_blocks = max(12, self.max_steps // 2)  # Zero-FP hard gates (missing/0B/unmodified)
        max_soft_blocks = 6  # Theorem 22 / Corollary 22.1 soft gate budget G* = 6
        enforce_post_write_audit = (
            self.require_post_write_audit
            if self.require_post_write_audit is not None
            else (not isinstance(bridge, LocalWorkspaceBridge) and bool(dossier))
        )
        last_deliverable_write_step = 0
        last_verify_step = 0
        post_write_audit_prompted = False
        mcp_called_count = 0
        mcp_audit_prompted = False
        highres_fullpage_visuals: list[str] = []
        cropped_visual_views = 0
        visual_zoom_audit_prompted = False
        seen_visual_keys: dict[tuple[str, int, tuple[float, ...] | None], int] = {}

        is_tight_tpm = "gemma" in getattr(self.llm, "model", "").lower()
        comp_keep = 2 if is_tight_tpm else 8
        comp_max_old = 240 if is_tight_tpm else 600
        env_epoch = os.environ.get("PLE_CODER_COMPACTION_EPOCH", "").strip()
        if env_epoch.isdigit() and int(env_epoch) >= 1:
            comp_epoch = int(env_epoch)
        else:
            # Theorem 92: Scale-invariant EOQ optimal epoch E* = sqrt(2 * 0.90 * 8 / 0.10) = 12
            comp_epoch = 1 if is_tight_tpm else 12
        dedup_reads = os.environ.get("PLE_CODER_DEDUP_READS", "1").strip() != "0"
        dedup_cmds = os.environ.get("PLE_CODER_DEDUP_CMDS", "1").strip() != "0"
        transpile_py_cmds = os.environ.get("PLE_CODER_TRANSPILE_PY", "1").strip() != "0"
        allow_parallel_batch = os.environ.get("PLE_CODER_PARALLEL_BATCH", "1").strip() != "0"
        flex_dispatch = os.environ.get("PLE_CODER_FLEX_DISPATCH", "1").strip() != "0"
        try:
            _na_params = inspect.signature(self.llm.next_actions).parameters
            _llm_accepts_effort = ("reasoning_effort" in _na_params) or any(
                p.kind == inspect.Parameter.VAR_KEYWORD for p in _na_params.values()
            )
        except Exception:
            _llm_accepts_effort = False
        dts_monitor = TrajectoryTelemetryMonitor(
            model=getattr(self.llm, "model", "unknown"),
            timeout_sec=float(getattr(task.limits, "agent_timeout_sec", 0) or 0),
        )
        last_action_name = ""
        last_action_ok = True
        last_finish_blocked = False
        last_provenance_hit = False
        workspace_strata = _extract_workspace_strata(dossier)
        dossier_drawings = (
            [str(d.get("path") or "") for d in (dossier.get("drawing_sheets") or []) if isinstance(d, dict) and d.get("path")]
            if isinstance(dossier, dict)
            else []
        )
        enforce_stratum_gate = (
            self.enforce_stratum_coverage
            if self.enforce_stratum_coverage is not None
            else (not isinstance(bridge, LocalWorkspaceBridge) and os.environ.get("PLE_CODER_ANTI_SATISFICE", "1").strip() != "0")
        )
        stratum_coverage_prompted = False
        register_breadth_prompted = False
        file_read_history: dict[str, dict[str, Any]] = {}
        workspace_write_epoch = 0
        readonly_cmd_cache: dict[tuple[str, int], dict[str, Any]] = {}
        _read_only_batch_actions = frozenset({"tree_inspect", "read_file", "provenance_search", "mcp_list_tools"})

        async def _execute_single_action(
            action: AgentAction,
            step_idx: int,
            cur_obs_idx: int,
            cur_cutoff: int,
        ) -> tuple[bool, str, dict[str, Any], dict[str, Any] | None]:
            """Execute one AgentAction. Returns (is_finished, finish_summary, obs_dict, optional_image_block)."""
            nonlocal hard_finish_blocks, soft_finish_blocks, last_deliverable_write_step, last_verify_step
            nonlocal post_write_audit_prompted, mcp_called_count, mcp_audit_prompted
            nonlocal cropped_visual_views, visual_zoom_audit_prompted, requested_outputs, workspace_write_epoch
            nonlocal stratum_coverage_prompted, register_breadth_prompted, require_zip_root, min_xlsx_rows

            if action.action == "finish":
                candidate_summary = str(action.args.get("summary", "Completed."))
                missing_outputs: list[str] = []
                empty_output_dirs: list[str] = []
                hard_audit_issues: list[str] = []
                soft_audit_issues: list[str] = []
                deferral_detected = False

                if step_idx < self.max_steps:
                    if soft_finish_blocks < max_soft_blocks and _has_deferral_language(candidate_summary):
                        deferral_detected = True
                    if hard_finish_blocks < max_hard_blocks:
                        for rel_path in requested_outputs:
                            try:
                                data = await bridge.read_file(rel_path)
                                if len(data) == 0:
                                    missing_outputs.append(f"{rel_path} (empty)")
                            except Exception:
                                missing_outputs.append(rel_path)
                        for out_dir in requested_output_dirs:
                            try:
                                chk = await bridge.run_command(
                                    f"find {shlex.quote(out_dir)} -maxdepth 3 -type f -not -name '.*' 2>/dev/null | head -n 5"
                                )
                                if chk.exit_code == 0 and not chk.stdout.strip():
                                    empty_output_dirs.append(out_dir)
                            except Exception:
                                pass
                        zip_targets = [p for p in requested_outputs if p.lower().endswith(".zip")]
                        if zip_targets or requested_output_dirs:
                            b_audit = _compute_budget_status(step_idx, self.max_steps)
                            allow_reg_breadth = (
                                not register_breadth_prompted
                                and b_audit["remaining"] > b_audit["reserve_steps"]
                            )
                            all_issues = await _audit_archive_and_templates_via_bridge(
                                bridge=bridge,
                                zip_paths=zip_targets,
                                output_dirs=requested_output_dirs,
                                inspected_refs=inspected_refs,
                                expected_zip_members=expected_zip_members,
                                expected_zip_patterns=expected_zip_patterns,
                                require_zip_root=require_zip_root,
                                allow_soft_register_breadth=allow_reg_breadth,
                                min_xlsx_rows=min_xlsx_rows,
                                expected_xlsx_sheets=expected_xlsx_sheets,
                            )
                            for iss in all_issues:
                                if iss.startswith("register breadth warning"):
                                    if soft_finish_blocks < max_soft_blocks and not register_breadth_prompted:
                                        register_breadth_prompted = True
                                        soft_audit_issues.append(iss)
                                elif iss.startswith(("insufficient project input coverage", "constraint assertion warning:")):
                                    if soft_finish_blocks < max_soft_blocks:
                                        soft_audit_issues.append(iss)
                                else:
                                    hard_audit_issues.append(iss)
                        ifc_targets = [p for p in requested_outputs if p.lower().endswith(".ifc")]
                        if ifc_targets:
                            ifc_issues = await _audit_ifc_deliverables_via_bridge(bridge, ifc_targets)
                            hard_audit_issues.extend(ifc_issues)
                        # Theorem 114: Standalone DOCX template-section & memo recipient preservation check
                        docx_targets = [p for p in requested_outputs if p.lower().endswith(".docx")]
                        if docx_targets and required_memo_recipients:
                            for dp_out in docx_targets[:2]:
                                try:
                                    out_raw = await bridge.read_file(dp_out)
                                    if out_raw.startswith(b"PK\x03\x04"):
                                        docx_iss = audit_docx_template_preservation(
                                            template_bytes=None,
                                            output_bytes=out_raw,
                                            required_recipients=required_memo_recipients,
                                        )
                                        if docx_iss and soft_finish_blocks < max_soft_blocks:
                                            soft_audit_issues.extend(docx_iss)
                                except Exception:
                                    pass
                    # Theorem 73: Enforce independent post-write self-verification before finish
                    if (
                        enforce_post_write_audit
                        and not post_write_audit_prompted
                        and soft_finish_blocks < max_soft_blocks
                        and last_deliverable_write_step > 0
                        and last_verify_step < last_deliverable_write_step
                        and not missing_outputs
                        and not empty_output_dirs
                        and not hard_audit_issues
                    ):
                        post_write_audit_prompted = True
                        soft_audit_issues.append(
                            "post-write self-verification required before finish: run a Python verification script "
                            "(or verify.safety_gate_checker / verify.physics_conservation_checker) on your final "
                            "deliverables to verify (1) zero blank/None cells in every template sheet, (2) every "
                            "computed demand <= capacity with zero spec self-contradictions, and (3) every project "
                            "circuit/zone/scenario is covered"
                        )
                    # Theorem 78: Zero-count visual verification gate if high-res drawings were viewed only at full-page scale
                    if (
                        highres_fullpage_visuals
                        and cropped_visual_views == 0
                        and not visual_zoom_audit_prompted
                        and soft_finish_blocks < max_soft_blocks
                        and _ZERO_COUNT_VISUAL_RE.search(candidate_summary or "")
                    ):
                        visual_zoom_audit_prompted = True
                        soft_audit_issues.append(
                            f"high-resolution drawing(s) {highres_fullpage_visuals[:4]} were viewed only at downscaled "
                            "full-page scale (0 zoomed tiles) yet summary reports zero detected items/devices; re-inspect "
                            "dense plans with inspect_visual(..., tile='2x2:1'..'2x2:4') before concluding zero quantities"
                        )
                    # Cross-channel provenance audit: remind once if MCP servers exist but no mcp_call was invoked
                    if (
                        not isinstance(bridge, LocalWorkspaceBridge)
                        and mcp_clients
                        and mcp_called_count == 0
                        and not mcp_audit_prompted
                        and soft_finish_blocks < max_soft_blocks
                    ):
                        mcp_audit_prompted = True
                        soft_audit_issues.append(
                            f"project MCP server(s) {sorted(mcp_clients)} had 0 mcp_call queries; invoke email/RFI/"
                            "project-register MCP tools from mcp_tool_catalog to check for chain-of-custody, "
                            "borrow-source, routing, or revision-date discrepancies before finalizing"
                        )
                    # Theorems 98 & 100: Budget-gated Anti-Satisficing Stratified Coverage Gate (left wall of Dual-Horizon Sandwich)
                    b_now = _compute_budget_status(step_idx, self.max_steps)
                    if (
                        enforce_stratum_gate
                        and not stratum_coverage_prompted
                        and len(workspace_strata) >= 4
                        and b_now["remaining"] > b_now["reserve_steps"]
                        and soft_finish_blocks < max_soft_blocks
                        and not missing_outputs
                        and not empty_output_dirs
                        and not hard_audit_issues
                    ):
                        cov_dirs, uncov_dirs = _evaluate_stratum_coverage(workspace_strata, inspected_refs)
                        d_target = min(len(workspace_strata), math.ceil(0.65 * len(workspace_strata)))
                        refs_blob = "\n".join(inspected_refs).replace("\\", "/").lower()
                        uninspected_dwgs = [
                            dp for dp in dossier_drawings if Path(dp).name.lower() not in refs_blob
                        ]
                        dwg_gap = bool(dossier_drawings) and len(uninspected_dwgs) == len(dossier_drawings)
                        if len(cov_dirs) < d_target or dwg_gap:
                            stratum_coverage_prompted = True
                            uncov_preview = [
                                f"{d} ({', '.join(workspace_strata[d][:2])})" for d in uncov_dirs[:5]
                            ]
                            dwg_note = (
                                f" Also inspect unviewed drawing sheet(s) {uninspected_dwgs[:3]} via inspect_visual(tile='title_block') "
                                "to verify revision dates and details."
                                if dwg_gap
                                else ""
                            )
                            soft_audit_issues.append(
                                f"anti-satisficing coverage check (Theorem 98): only {len(cov_dirs)}/{len(workspace_strata)} "
                                f"project directories inspected with {b_now['remaining']} turns remaining before synthesis reserve; "
                                f"audit uninspected project directories {uncov_preview} for cross-document contradictions, lab/spec "
                                f"discrepancies, or transmittal routing issues before finalizing.{dwg_note}"
                            )
                has_hard = bool(missing_outputs or empty_output_dirs or hard_audit_issues)
                has_soft = bool(soft_audit_issues or deferral_detected)
                if has_hard or has_soft:
                    if has_hard:
                        hard_finish_blocks += 1
                    if has_soft:
                        soft_finish_blocks += 1
                    reasons: list[str] = []
                    if missing_outputs:
                        reasons.append(f"missing/empty deliverable file(s): {missing_outputs}")
                    if empty_output_dirs:
                        reasons.append(f"output directory(ies) contain 0 files: {empty_output_dirs}")
                    if hard_audit_issues or soft_audit_issues:
                        reasons.append(f"archive/template-parity audit issues: {hard_audit_issues + soft_audit_issues}")
                    if deferral_detected:
                        reasons.append(
                            "summary admitted incomplete/deferred work ('further iterations / next steps / remaining deliverables')"
                        )
                    obs = {
                        "ok": False,
                        "error": (
                            "Pre-finish deliverable gate blocked premature finish: "
                            + "; ".join(reasons)
                            + ". Complete all engineering calculations, populate all required template "
                            "deliverables/sheets, package any required archive (e.g., submission.zip), "
                            "and verify before calling finish."
                        ),
                    }
                    trace.steps.append(ToolStep(step_idx=step_idx, action="finish", ok=False))
                    return False, "", obs, None
                trace.steps.append(ToolStep(step_idx=step_idx, action="finish", ok=True))
                return True, candidate_summary, {"ok": True}, None

            if action.action == "tree_inspect":
                node_id = str(action.args.get("node_id", task_registry.tree.root_id))
                try:
                    view, tok_cost = task_registry.inspect_node(node_id)
                    trace.record_node(node_id, tokens_added=tok_cost)
                    obs = {"ok": True, "view": view, "tokens_added": tok_cost}
                    trace.steps.append(
                        ToolStep(
                            step_idx=step_idx,
                            action="tree_inspect",
                            target=node_id,
                            ok=True,
                            tree_tokens_added=tok_cost,
                        )
                    )
                except Exception as exc:
                    obs = {"ok": False, "error": str(exc)}
                    trace.steps.append(
                        ToolStep(step_idx=step_idx, action="tree_inspect", target=node_id, ok=False)
                    )
                return False, "", obs, None

            if action.action == "leaf_run":
                leaf_id = str(
                    action.args.get("leaf_id")
                    or action.args.get("node_id")
                    or action.args.get("id")
                    or action.args.get("leaf")
                    or action.args.get("name")
                    or ""
                ).strip()
                if isinstance(action.args.get("leaf_args"), dict):
                    leaf_args = dict(action.args["leaf_args"])
                elif isinstance(action.args.get("args"), dict):
                    leaf_args = dict(action.args["args"])
                else:
                    leaf_args = {
                        k: v
                        for k, v in action.args.items()
                        if k not in ("leaf_id", "node_id", "id", "leaf", "name", "leaf_args", "args")
                    }
                for path_key in ("file_path", "root_dir"):
                    if path_key in leaf_args and isinstance(leaf_args[path_key], str):
                        raw_p = leaf_args[path_key]
                        p = Path(raw_p)
                        if not raw_p.startswith("/") and not p.is_absolute():
                            if task.workdir.startswith("/"):
                                leaf_args[path_key] = f"{task.workdir.rstrip('/')}/{raw_p.lstrip('./')}"
                            else:
                                leaf_args[path_key] = str((Path(task.workdir) / p).resolve())

                res = None
                if (
                    leaf_id == "shared.workspace_manifest"
                    and isinstance(leaf_args.get("root_dir"), str)
                    and not Path(leaf_args["root_dir"]).exists()
                ):
                    remote_root = str(leaf_args["root_dir"])
                    max_entries = int(leaf_args.get("max_entries", 500))
                    cmd = (
                        f"find {shlex.quote(remote_root)} -type f -printf '%s\\t%p\\n' 2>/dev/null "
                        f"| head -n {max_entries}"
                    )
                    chk = await bridge.run_command(cmd)
                    if chk.exit_code == 0 and chk.stdout.strip():
                        entries: list[dict[str, object]] = []
                        ext_hist: dict[str, int] = {}
                        total_b = 0
                        for line in chk.stdout.strip().splitlines():
                            parts = line.split("\t", 1)
                            if len(parts) != 2:
                                continue
                            sz = int(parts[0]) if parts[0].isdigit() else 0
                            fpath = parts[1].strip()
                            ext = Path(fpath).suffix.lower() or "<none>"
                            ext_hist[ext] = ext_hist.get(ext, 0) + 1
                            total_b += sz
                            entries.append({"path": fpath, "bytes": sz, "ext": ext})
                        from ple_coder.tree.registry import LeafExecutionResult

                        res = LeafExecutionResult(
                            leaf_id=leaf_id,
                            ok=True,
                            output={
                                "root_dir": remote_root,
                                "file_count": len(entries),
                                "total_bytes": total_b,
                                "extension_histogram": ext_hist,
                                "entries": entries,
                                "bridge_dispatched": True,
                            },
                        )
                elif (
                    leaf_id == "shared.project_requirements_miner"
                    and isinstance(leaf_args.get("root_dir"), str)
                    and not Path(leaf_args["root_dir"]).exists()
                ):
                    remote_root = str(leaf_args["root_dir"])
                    max_reqs = int(leaf_args.get("max_requirements", 120))
                    py_miner = (
                        "import json, os, re, subprocess, unicodedata, zipfile, xml.etree.ElementTree as ET\n"
                        f"root_dir = {remote_root!r}\n"
                        f"max_reqs = {max_reqs!r}\n"
                        "NORM_RE = re.compile(r'\\b(?:shall|must|required|minimum|maximum|not\\s+exceed|at\\s+least|no\\s+less\\s+than|no\\s+more\\s+than|allowable|prohibited|mandatory|limit|code|asce|aisc|aci|nec|ashrae|sdi|aisi|astm|nfpa|ibc|ieee|ul|osha|gsa|nist|cti|smacna|amca)\\b|<=|>=|≤|≥', re.I)\n"
                        "DEONTIC_RE = re.compile(r'\\b(?:shall|must|required|not\\s+exceed|at\\s+least|no\\s+less\\s+than|no\\s+more\\s+than|minimum|maximum|allowable|prohibited|mandatory)\\b|<=|>=|≤|≥', re.I)\n"
                        "NUM_RE = re.compile(r'\\b\\d+(?:\\.\\d+)?\\s*(?:psf|plf|kip|kips|ksi|psi|mpa|kpa|kn|mm|cm|m|ft|in|gpm|cfm|hp|kw|kva|mw|v|a|hz|btu|ton|tons|lb|lbs|kg|fps|m/s|ft/s|sf|cf|deg|°f|°c|%|ppm|mg/l|hr|hrs|min|sec|yr|yrs|years|mph|awg|kcmil)?\\b', re.I)\n"
                        "CLAUSE_RE = re.compile(r'(?:(?:section|clause|article|table|figure|item|req|rule|§)\\s*[A-Za-z0-9][A-Za-z0-9._-]{0,14}|\\b[REH]-?\\d{2,3}[a-z]?\\b|\\b\\d+\\.\\d+(?:\\.\\d+){0,2}\\b|\\b(?:ASCE|AISC|ACI|NEC|ASHRAE|SDI|AISI|ASTM|NFPA|IBC|IEEE|UL|OSHA|GSA|NIST|CTI)\\s*[A-Z0-9.-]{1,12})', re.I)\n"
                        "SUP_RE = re.compile(r'(?:superseded|obsolete|cancell?ed|\\bvoid\\b|do_not_use|for_reference_only)', re.I)\n"
                        "SUP_HEAD_RE = re.compile(r'(?:status\\s*:\\s*(?:superseded|cancell?ed|obsolete)|^\\s*[*#\\[]*\\s*(?:superseded|cancell?ed|obsolete|do\\s+not\\s+use)\\b)', re.I | re.M)\n"
                        "HI_DIRS = {'standards', 'specs', 'criteria', 'library', 'water', 'economics', 'addenda', 'codes', 'regulations', 'site', 'correspondence', 'project'}\n"
                        "SKIP_DIRS = {'output', 'templates', '__pycache__', '.git', 'node_modules'}\n"
                        "files_scanned = []\n"
                        "superseded_files = []\n"
                        "per_doc = {}\n"
                        "seen = set()\n"
                        "raw_chars = 0\n"
                        "per_doc_cap = max(24, max_reqs)\n"
                        "def score_ln(s, rel):\n"
                        "  sc = (3 if DEONTIC_RE.search(s) else 0) + (2 if NUM_RE.search(s) else 0) + (2 if CLAUSE_RE.search(s) else 0)\n"
                        "  if {p.lower() for p in rel.split('/')[:-1]} & HI_DIRS:\n"
                        "    sc += 1\n"
                        "  return sc\n"
                        "def add_lines(rel, loc, text):\n"
                        "  global raw_chars\n"
                        "  nt = unicodedata.normalize('NFKC', text)\n"
                        "  raw_chars += len(nt)\n"
                        "  bucket = per_doc.setdefault(rel, [])\n"
                        "  bn = os.path.basename(rel)\n"
                        "  for l_i, ln in enumerate(nt.splitlines()):\n"
                        "    s = ' '.join(ln.strip().split())\n"
                        "    if len(s) < 16 or len(s) > 360:\n"
                        "      continue\n"
                        "    if NORM_RE.search(s) and (NUM_RE.search(s) or 'shall' in s.lower() or 'must' in s.lower()):\n"
                        "      key = re.sub(r'\\W+', '', s.lower())[:90]\n"
                        "      if key not in seen:\n"
                        "        seen.add(key)\n"
                        "        nums = list(dict.fromkeys(m.group(0).strip() for m in NUM_RE.finditer(s)))[:6]\n"
                        "        clauses = list(dict.fromkeys(m.group(0).strip() for m in CLAUSE_RE.finditer(s)))[:4]\n"
                        "        sc = score_ln(s, rel)\n"
                        "        bucket.append((sc, l_i, {'source': rel, 'filename': bn, 'location': loc, 'clauses': clauses, 'numeric_tokens': nums, 'density_score': sc, 'text': s[:260]}))\n"
                        "  if len(bucket) > per_doc_cap:\n"
                        "    bucket.sort(key=lambda t: (-t[0], t[1]))\n"
                        "    del bucket[per_doc_cap:]\n"
                        "YEAR_ED_RE = re.compile(r'(?:^|[_\\-\\s.])(19\\d{2}|20\\d{2})(?:$|[_\\-\\s.])')\n"
                        "REV_ED_RE = re.compile(r'(?:^|[_\\-\\s.])(?:rev(?:ision)?\\.?\\s*([0-9]+|[A-Za-z])|v(\\d+(?:\\.\\d+)?)|r(\\d+))(?:$|[_\\-\\s.])', re.I)\n"
                        "AG_STD_RE = re.compile(r'^[a-z]{2,4}[_\\-\\s]+(\\d+[-_]\\d+(?:[-_]\\d+)?)', re.I)\n"
                        "NEG_AUTH_RE = re.compile(r'(?:retained\\s+(?:in\\s+the\\s+project\\s+library\\s+)?for\\s+reference\\s+only|do\\s+not\\s+cite(?:\\s+it)?\\s+as\\s+authority|not\\s+adopted|has\\s+been\\s+(?:cancelled|superseded)|is\\s+(?:cancelled|superseded|obsolete|non-governing|for\\s+reference\\s+only)|(?:^|\\n)\\s*cancelled\\b|\\bcancelled\\s+edition\\b|\\bfor\\s+reference\\s+only\\b)', re.I)\n"
                        "REP_BY_RE = re.compile(r'(?:superseded|replaced)\\s+by\\s+([A-Za-z0-9_.\\- ]{3,60})', re.I)\n"
                        "all_cands = []\n"
                        "ver_groups = {}\n"
                        "for dp, dirs, fns in os.walk(root_dir):\n"
                        "  dirs[:] = sorted(d for d in dirs if not d.startswith('.') and d.lower() not in SKIP_DIRS)\n"
                        "  for fn in sorted(fns):\n"
                        "    if fn.startswith('.'):\n"
                        "      continue\n"
                        "    fp = os.path.join(dp, fn)\n"
                        "    rel = os.path.relpath(fp, root_dir).replace('\\\\', '/')\n"
                        "    all_cands.append((fp, rel, fn, fn.lower()))\n"
                        "    st_p, ex_p = os.path.splitext(fn.lower())\n"
                        "    if ex_p in ('.pdf', '.dxf', '.docx', '.doc', '.md', '.txt'):\n"
                        "      ym = list(YEAR_ED_RE.finditer(st_p))\n"
                        "      rm = list(REV_ED_RE.finditer(st_p))\n"
                        "      if ym or rm:\n"
                        "        yv = int(ym[-1].group(1)) if ym else 0\n"
                        "        rmaj, rmin = 0, 0\n"
                        "        if rm:\n"
                        "          g1, g2, g3 = rm[-1].group(1), rm[-1].group(2), rm[-1].group(3)\n"
                        "          if g1: rmaj = int(g1) if g1.isdigit() else (ord(g1.upper()) - ord('A') + 1)\n"
                        "          elif g2: ps = g2.split('.'); rmaj = int(ps[0]); rmin = int(ps[1]) if len(ps) > 1 and ps[1].isdigit() else 0\n"
                        "          elif g3: rmaj = int(g3)\n"
                        "        can = re.sub(r'[^a-z0-9]+', '_', AG_STD_RE.sub(r'\\1', REV_ED_RE.sub('_', YEAR_ED_RE.sub('_', st_p)))).strip('_')\n"
                        "        if len(can) >= 6:\n"
                        "          ver_groups.setdefault((can, ex_p), []).append(((yv, rmaj, rmin), rel))\n"
                        "ver_dom = set()\n"
                        "for _gk, vlist in ver_groups.items():\n"
                        "  if len(vlist) >= 2:\n"
                        "    yrs = [x[0][0] for x in vlist]\n"
                        "    rvs = [(x[0][1], x[0][2]) for x in vlist]\n"
                        "    if (all(y > 0 for y in yrs) and len(set(yrs)) >= 2) or (all(r > (0, 0) for r in rvs) and len(set(rvs)) >= 2):\n"
                        "      mx = max(x[0] for x in vlist)\n"
                        "      for ed, r_i in vlist:\n"
                        "        if ed < mx:\n"
                        "          ver_dom.add(r_i)\n"
                        "criteria_blobs = []\n"
                        "loaded_docs = []\n"
                        "for fp, rel, fn, low in all_cands:\n"
                        "  if SUP_RE.search(rel) or rel in ver_dom:\n"
                        "    superseded_files.append(rel)\n"
                        "    continue\n"
                        "  try:\n"
                        "    if low.endswith(('.txt', '.md', '.csv', '.tsv', '.json', '.yaml', '.yml')):\n"
                        "      body = open(fp, 'r', encoding='utf-8', errors='replace').read()[:80000]\n"
                        "      if SUP_HEAD_RE.search(body[:800]):\n"
                        "        superseded_files.append(rel)\n"
                        "        continue\n"
                        "      if any(k in low for k in ('criteria', 'memo', 'dc-', 'ec-', 'basis', 'spec', 'task.md', 'addend')):\n"
                        "        criteria_blobs.append((rel, body))\n"
                        "      loaded_docs.append((rel, 'text', body))\n"
                        "    elif low.endswith('.pdf'):\n"
                        "      p = subprocess.run(['pdftotext', fp, '-'], capture_output=True, text=True, timeout=15)\n"
                        "      txt = p.stdout if p.returncode == 0 else ''\n"
                        "      if not txt:\n"
                        "        try:\n"
                        "          import pypdf\n"
                        "          r = pypdf.PdfReader(fp)\n"
                        "          txt = '\\n'.join(pg.extract_text() or '' for pg in r.pages[:40])\n"
                        "        except Exception:\n"
                        "          pass\n"
                        "      if txt and SUP_HEAD_RE.search(txt[:800]):\n"
                        "        superseded_files.append(rel)\n"
                        "        continue\n"
                        "      if txt:\n"
                        "        loaded_docs.append((rel, 'pdf', txt[:120000]))\n"
                        "    elif low.endswith('.docx'):\n"
                        "      with zipfile.ZipFile(fp) as z:\n"
                        "        rxml = ET.fromstring(z.read('word/document.xml'))\n"
                        "        b_el = next((c for c in rxml if c.tag.endswith('}body')), rxml)\n"
                        "        dl = []\n"
                        "        for ch in b_el:\n"
                        "          tg = ch.tag.rsplit('}', 1)[-1]\n"
                        "          if tg == 'p':\n"
                        "            pt = ' '.join(''.join(ch.itertext()).split())\n"
                        "            if pt: dl.append(pt)\n"
                        "          elif tg == 'tbl':\n"
                        "            for tr in ch:\n"
                        "              if tr.tag.rsplit('}', 1)[-1] != 'tr': continue\n"
                        "              cs = [' '.join(' '.join(''.join(p.itertext()).split()) for p in tc.iter() if p.tag.rsplit('}', 1)[-1] == 'p').strip() for tc in tr if tc.tag.rsplit('}', 1)[-1] == 'tc']\n"
                        "              cs = [c for c in cs if c]\n"
                        "              if cs: dl.append(' | '.join(cs))\n"
                        "        txt = '\\n'.join(dl)\n"
                        "      if SUP_HEAD_RE.search(txt[:800]):\n"
                        "        superseded_files.append(rel)\n"
                        "        continue\n"
                        "      if any(k in low for k in ('criteria', 'memo', 'dc-', 'ec-', 'basis', 'spec', 'addend')):\n"
                        "        criteria_blobs.append((rel, txt[:100000]))\n"
                        "      loaded_docs.append((rel, 'docx', txt[:100000]))\n"
                        "    elif low.endswith('.xlsx'):\n"
                        "      try:\n"
                        "        import openpyxl\n"
                        "        wb = openpyxl.load_workbook(fp, data_only=True)\n"
                        "        for sn in wb.sheetnames[:15]:\n"
                        "          lines = [' | '.join(str(c).strip() for c in r if c is not None and str(c).strip() != '') for r in wb[sn].iter_rows(max_row=80, values_only=True)]\n"
                        "          loaded_docs.append((rel, f'sheet:{sn}', '\\n'.join(l for l in lines if l)))\n"
                        "      except Exception:\n"
                        "        pass\n"
                        "  except Exception:\n"
                        "    pass\n"
                        "prose_q = set()\n"
                        "for src_rel, cbody in criteria_blobs:\n"
                        "  for mneg in NEG_AUTH_RE.finditer(cbody):\n"
                        "    win_n = re.sub(r'[_\\-\\s]+', ' ', cbody[max(0, mneg.start() - 240):min(len(cbody), mneg.end() + 45)].lower())\n"
                        "    prot_sp = [re.sub(r'[_\\-\\s]+', ' ', rm.group(1).lower()) for rm in REP_BY_RE.finditer(win_n)]\n"
                        "    for _fp, r_src, _fn, fn_low in all_cands:\n"
                        "      if r_src == src_rel:\n"
                        "        continue\n"
                        "      st_p = os.path.splitext(fn_low)[0]\n"
                        "      dkeys = [fn_low]\n"
                        "      mc = re.search(r'([a-z]{2,5}[_\\-\\s]\\d+[-_]\\d+(?:[-_]\\d+)?)', st_p)\n"
                        "      if mc: dkeys.append(re.sub(r'[_\\-]+', ' ', mc.group(1)))\n"
                        "      mcsi = re.search(r'(?:^|[^0-9])(\\d{2})[_\\-\\s](\\d{2})[_\\-\\s](\\d{2})(?:$|[^0-9])', st_p)\n"
                        "      if mcsi: dkeys.append(f'{mcsi.group(1)} {mcsi.group(2)} {mcsi.group(3)}')\n"
                        "      for dk in dkeys:\n"
                        "        dkn = re.sub(r'[_\\-\\s]+', ' ', dk).strip()\n"
                        "        if len(dkn) < 6 or dkn not in win_n: continue\n"
                        "        if any(dkn in ps for ps in prot_sp):\n"
                        "          pre_r = win_n.split('superseded by')[0].split('replaced by')[0]\n"
                        "          if dkn not in pre_r: continue\n"
                        "        if re.fullmatch(r'\\d{2} \\d{2} \\d{2}', dkn) and 'excerpt' in win_n and 'excerpt' not in fn_low: continue\n"
                        "        prose_q.add(r_src)\n"
                        "        break\n"
                        "for pq in sorted(prose_q):\n"
                        "  if pq not in superseded_files:\n"
                        "    superseded_files.append(pq)\n"
                        "seen_sc = set()\n"
                        "for rel, loc, body in loaded_docs:\n"
                        "  if rel in prose_q:\n"
                        "    continue\n"
                        "  if rel not in seen_sc:\n"
                        "    seen_sc.add(rel)\n"
                        "    files_scanned.append(rel)\n"
                        "  add_lines(rel, loc, body)\n"
                        "active_docs = [r for r in sorted(per_doc) if per_doc[r]]\n"
                        "n_act = len(active_docs)\n"
                        "reqs = []\n"
                        "surplus = []\n"
                        "if n_act > 0:\n"
                        "  floor_q = 1 if n_act > max_reqs else max(1, min(max(2, max_reqs // max(1, 2 * n_act)), max_reqs))\n"
                        "  for r in active_docs:\n"
                        "    b = sorted(per_doc[r], key=lambda t: (-t[0], t[1]))\n"
                        "    for _, _, rec in b[:floor_q]:\n"
                        "      if len(reqs) < max_reqs:\n"
                        "        reqs.append(rec)\n"
                        "    for sc, idx, rec in b[floor_q:]:\n"
                        "      surplus.append((sc, r, idx, rec))\n"
                        "  surplus.sort(key=lambda t: (-t[0], t[1], t[2]))\n"
                        "  for _, _, _, rec in surplus:\n"
                        "    if len(reqs) >= max_reqs:\n"
                        "      break\n"
                        "    reqs.append(rec)\n"
                        "pfc = {}\n"
                        "for rec in reqs:\n"
                        "  bn = rec.get('filename') or os.path.basename(rec.get('source') or '')\n"
                        "  pfc[bn] = pfc.get(bn, 0) + 1\n"
                        "out_chars = sum(len(r['text']) for r in reqs) or 1\n"
                        "print(json.dumps({'root_dir': root_dir, 'files_scanned': files_scanned, 'superseded_files_skipped': superseded_files, 'total_governing_files_with_reqs': n_act, 'per_file_counts': pfc, 'stratified_fair_share': True, 'requirement_count': len(reqs), 'compression_ratio': round(raw_chars / out_chars, 2), 'requirements': reqs, 'bridge_dispatched': True}))\n"
                    )
                    chk = await bridge.run_command(f"python3 -c {shlex.quote(py_miner)}")
                    if chk.exit_code == 0 and chk.stdout.strip():
                        try:
                            mined_out = json.loads(chk.stdout.strip().splitlines()[-1])
                            for sf in mined_out.get("files_scanned", []):
                                inspected_refs.append(str(sf))
                            from ple_coder.tree.registry import LeafExecutionResult

                            res = LeafExecutionResult(
                                leaf_id=leaf_id,
                                ok=True,
                                output=mined_out,
                            )
                        except Exception:
                            res = None
                elif (
                    isinstance(leaf_args.get("file_path"), str)
                    and not Path(leaf_args["file_path"]).exists()
                ):
                    remote_fp = str(leaf_args["file_path"])
                    try:
                        remote_bytes = await bridge.read_file(remote_fp)
                        with tempfile.TemporaryDirectory() as tmp_stage:
                            staged_path = Path(tmp_stage) / (Path(remote_fp).name or "remote_file")
                            staged_path.write_bytes(remote_bytes)
                            staged_args = dict(leaf_args)
                            staged_args["file_path"] = str(staged_path)
                            res = task_registry.run_leaf(leaf_id, staged_args)
                    except Exception:
                        res = None

                if res is None:
                    res = task_registry.run_leaf(leaf_id, leaf_args)
                if res.ok and leaf_id.startswith("verify."):
                    last_verify_step = step_idx
                if leaf_id:
                    trace.record_leaf(leaf_id, contract_error=res.contract_error)
                elif res.contract_error:
                    trace.contract_errors += 1
                obs = {
                    "ok": res.ok,
                    "leaf_id": res.leaf_id,
                    "output": res.output,
                    "error": res.error,
                    "contract_error": res.contract_error,
                }
                trace.steps.append(
                    ToolStep(
                        step_idx=step_idx,
                        action="leaf_run",
                        target=leaf_id,
                        ok=res.ok,
                        contract_error=res.contract_error,
                    )
                )
                return False, "", obs, None

            if action.action == "crystallize_leaf":
                raw_leaf_id = str(action.args.get("leaf_id", "custom_leaf"))
                code = str(action.args.get("code", ""))
                try:
                    raw_contract = action.args.get("contract")
                    if raw_contract is not None and not isinstance(raw_contract, dict):
                        raise TypeError("contract must be a dict with 'params' list")
                    contract = LeafContract.from_dict(raw_contract)
                    raw_tests = action.args.get("verification_tests", [])
                    if not isinstance(raw_tests, list) or any(not isinstance(t, dict) for t in raw_tests):
                        raise TypeError(
                            "verification_tests must be a list of dicts: "
                            '[{"name": "...", "args": {...}, "expected_values": {...}}]'
                        )
                    vtests = [VerificationTestCase.from_dict(t) for t in raw_tests]
                    c_res = self.crystallizer.crystallize_and_mount(
                        registry=task_registry,
                        leaf_id=raw_leaf_id,
                        title=str(action.args.get("title", raw_leaf_id)),
                        summary=str(action.args.get("summary", "Task-local crystallized leaf.")),
                        source_code=code,
                        contract=contract,
                        verification_tests=vtests,
                        expected_calls=int(action.args.get("expected_calls", 10)),
                        remaining_budget_sec=float(
                            action.args.get("remaining_budget_sec", task.limits.agent_timeout_sec)
                        ),
                    )
                    if c_res.ok:
                        trace.record_script(f"crystallized/{c_res.leaf_id}.py", code)
                    obs = {
                        "ok": c_res.ok,
                        "leaf_id": c_res.leaf_id,
                        "tests_passed": c_res.tests_passed,
                        "tests_total": c_res.tests_total,
                        "error": c_res.error,
                        "decision_reason": c_res.decision.reason,
                    }
                    trace.steps.append(
                        ToolStep(
                            step_idx=step_idx,
                            action="crystallize_leaf",
                            target=c_res.leaf_id,
                            ok=c_res.ok,
                        )
                    )
                except Exception as exc:
                    obs = {
                        "ok": False,
                        "leaf_id": raw_leaf_id,
                        "error": f"Invalid crystallize_leaf arguments: {exc}",
                    }
                    trace.steps.append(
                        ToolStep(
                            step_idx=step_idx,
                            action="crystallize_leaf",
                            target=raw_leaf_id,
                            ok=False,
                            contract_error=True,
                        )
                    )
                return False, "", obs, None

            if action.action == "run_command":
                cmd = str(action.args.get("command") or "").strip()
                if not cmd:
                    obs = {"ok": False, "error": "run_command requires a non-empty 'command' string."}
                    trace.steps.append(ToolStep(step_idx=step_idx, action="run_command", target="", ok=False))
                else:
                    inspected_refs.append(cmd)
                    is_ro_cmd = _is_pure_readonly_shell_cmd(cmd)
                    norm_cmd = " ".join(cmd.split())
                    if dedup_cmds and is_ro_cmd:
                        prev_ro = readonly_cmd_cache.get((norm_cmd, workspace_write_epoch))
                        if prev_ro is not None and prev_ro["obs_idx"] >= cur_cutoff:
                            prev_ro["hits"] += 1
                            obs = {
                                "ok": True,
                                "exit_code": 0,
                                "deduplicated_readonly_cmd": True,
                                "already_ran_at_step": prev_ro["step_idx"],
                                "stdout_preview": prev_ro["stdout_preview"],
                                "note": (
                                    f"Identical read-only command already ran at step {prev_ro['step_idx']} "
                                    "with zero filesystem writes since (Theorem 95b). Reuse prior output in context."
                                ),
                            }
                            trace.steps.append(ToolStep(step_idx=step_idx, action="run_command", target=cmd, ok=True))
                            return False, "", obs, None

                    exec_cmd = cmd
                    was_transpiled = False
                    if transpile_py_cmds:
                        exec_cmd, was_transpiled = _transpile_broken_python_inline_cmd(cmd, force_try=False)
                    try:
                        exec_res = await bridge.run_command(exec_cmd)
                        # Theorem 95(a): 1-shot in-flight recovery if bash still returned exit_code=2 on python3 -c
                        if (
                            transpile_py_cmds
                            and not was_transpiled
                            and exec_res.exit_code == 2
                            and _PY_INLINE_CMD_RE.match(cmd)
                            and "syntax error" in (exec_res.stderr or "").lower()
                        ):
                            retry_cmd, did_fix = _transpile_broken_python_inline_cmd(cmd, force_try=True)
                            if did_fix:
                                exec_res = await bridge.run_command(retry_cmd)
                                was_transpiled = True
                        ok = exec_res.exit_code == 0
                        if not is_ro_cmd:
                            workspace_write_epoch += 1
                        cmd_low = cmd.lower()
                        if ok:
                            if any(tok in cmd_low for tok in ("submission.zip", "/output/", "zipfile", ".save(", "to_csv(", "to_excel(")):
                                last_deliverable_write_step = step_idx
                            if any(tok in cmd_low for tok in ("verify", "audit", "assert ", "check_", "test_", "validate")):
                                last_verify_step = step_idx
                        out_cap = min(int(task.limits.max_output_bytes or 20_000), 16_000)
                        out_txt, out_distilled = _distill_large_observation(exec_res.stdout, max_chars=out_cap)
                        err_txt, err_distilled = _distill_large_observation(exec_res.stderr, max_chars=min(out_cap, 8_000))
                        obs = {
                            "ok": ok,
                            "exit_code": exec_res.exit_code,
                            "stdout": out_txt,
                            "stderr": err_txt,
                        }
                        if out_distilled or err_distilled:
                            obs["distilled_head_tail"] = True
                        if was_transpiled:
                            obs["shell_quote_transpiled"] = True
                        if dedup_cmds and is_ro_cmd and ok:
                            readonly_cmd_cache[(norm_cmd, workspace_write_epoch)] = {
                                "step_idx": step_idx,
                                "obs_idx": cur_obs_idx,
                                "hits": 1,
                                "stdout_preview": out_txt[:260],
                            }
                        trace.steps.append(ToolStep(step_idx=step_idx, action="run_command", target=cmd, ok=ok))
                    except TimeoutError:
                        raise
                    except Exception as exc:
                        obs = {"ok": False, "error": f"run_command error: {exc}"}
                        trace.steps.append(ToolStep(step_idx=step_idx, action="run_command", target=cmd, ok=False))
                return False, "", obs, None

            if action.action == "read_file":
                path = str(
                    action.args.get("path")
                    or action.args.get("file_path")
                    or action.args.get("filename")
                    or ""
                ).strip()
                if not path:
                    obs = {"ok": False, "error": "read_file requires a non-empty 'path' string."}
                    trace.steps.append(ToolStep(step_idx=step_idx, action="read_file", target="", ok=False))
                    return False, "", obs, None
                norm_p = path.replace("\\", "/").strip()
                inspected_refs.append(path)
                try:
                    raw = await bridge.read_file(path)
                    digest = hashlib.sha256(raw).hexdigest()
                    prev = file_read_history.get(norm_p)
                    is_task_md = Path(path).name.lower() == "task.md"
                    still_verbatim = prev is not None and (prev["obs_idx"] >= cur_cutoff or is_task_md)
                    if dedup_reads and prev is not None and prev["sha256"] == digest and (still_verbatim or prev["read_count"] >= 2):
                        prev["read_count"] += 1
                        obs = {
                            "ok": True,
                            "path": path,
                            "deduplicated_unchanged_read": True,
                            "sha256_prefix": digest[:12],
                            "raw_bytes": len(raw),
                            "already_read_at_step": prev["step_idx"],
                            "read_count": prev["read_count"],
                            "still_verbatim_in_context": still_verbatim,
                            "numeric_facts": prev.get("numeric_facts", [])[:12],
                            "note": (
                                f"File {Path(path).name} is byte-identical (SHA-256 unchanged) to step {prev['step_idx']} "
                                "and already loaded in context; full re-extraction omitted (Theorem 93). "
                                "Use existing context or run a targeted Python query if you need specific lines/cells."
                            ),
                        }
                        trace.steps.append(ToolStep(step_idx=step_idx, action="read_file", target=path, ok=True))
                        return False, "", obs, None

                    if _is_binary_bytes(raw):
                        obs = await _extract_binary_via_bridge(bridge, path, raw)
                        body_txt = str(obs.get("content") or "")
                    else:
                        content = raw.decode("utf-8", errors="replace")
                        body_txt = content
                        # Theorem 23 & Theorems 108/112/114: dynamically harvest deliverable specs from task.md
                        if is_task_md:
                            base_dir = path.rsplit("/", 1)[0] if "/" in path else ""
                            rm_zmembers, rm_zpats, rm_zroot = _extract_expected_zip_spec(content)
                            min_xlsx_rows = max(min_xlsx_rows, extract_prompt_workbook_row_floors(content))
                            for sh_n in extract_prompt_required_xlsx_sheets(content):
                                if sh_n.lower() not in {x.lower() for x in expected_xlsx_sheets}:
                                    expected_xlsx_sheets.append(sh_n)
                            for rk, rv in extract_prompt_required_memo_recipients(content).items():
                                required_memo_recipients.setdefault(rk, rv)
                            if rm_zroot:
                                require_zip_root = True
                            for zm in rm_zmembers:
                                if zm.lower() not in {e.lower() for e in expected_zip_members}:
                                    expected_zip_members.append(zm)
                            for zp_pat in rm_zpats:
                                pk = (zp_pat.get("prefix", ""), zp_pat.get("ext", ""))
                                if pk not in {(p.get("prefix", ""), p.get("ext", "")) for p in expected_zip_patterns}:
                                    expected_zip_patterns.append(zp_pat)
                            for d in _extract_requested_output_dirs(content):
                                if d not in requested_output_dirs:
                                    requested_output_dirs.append(d)
                            for f_item in _extract_requested_output_files(content):
                                full_f = (
                                    f_item
                                    if f_item.startswith("/") or not base_dir
                                    else f"{base_dir}/{f_item.lstrip('./')}"
                                )
                                if full_f not in requested_outputs:
                                    requested_outputs.append(full_f)
                            requested_outputs = _dedupe_output_paths(requested_outputs)
                        # Theorem 96: Heavy-tail Pareto observation distillation on unbounded plain-text reads
                        read_cap = 28_000 if is_task_md else 16_000
                        shown_content, was_distilled = _distill_large_observation(content, max_chars=read_cap)
                        obs = {"ok": True, "path": path, "content": shown_content}
                        if was_distilled:
                            obs["raw_bytes"] = len(raw)
                            obs["distilled_head_tail"] = True
                    if dedup_reads and norm_p:
                        prev_cnt = prev["read_count"] if (prev is not None and prev["sha256"] == digest) else 0
                        file_read_history[norm_p] = {
                            "sha256": digest,
                            "step_idx": step_idx,
                            "obs_idx": cur_obs_idx,
                            "read_count": prev_cnt + 1,
                            "numeric_facts": _extract_numeric_fact_lines(body_txt, max_lines=12),
                        }
                    trace.steps.append(ToolStep(step_idx=step_idx, action="read_file", target=path, ok=True))
                except Exception as exc:
                    obs = {"ok": False, "path": path, "error": str(exc)}
                    trace.steps.append(ToolStep(step_idx=step_idx, action="read_file", target=path, ok=False))
                return False, "", obs, None

            if action.action == "write_file":
                path = str(
                    action.args.get("path")
                    or action.args.get("file_path")
                    or action.args.get("filename")
                    or ""
                ).strip()
                content = str(action.args.get("content", ""))
                if not path:
                    obs = {"ok": False, "error": "write_file requires a non-empty 'path' string."}
                    trace.steps.append(ToolStep(step_idx=step_idx, action="write_file", target="", ok=False))
                    return False, "", obs, None
                ext_low = Path(path).suffix.lower()
                if ext_low in {".docx", ".xlsx", ".xls", ".pdf", ".zip", ".pptx", ".png", ".jpg", ".jpeg", ".webp"}:
                    obs = {
                        "ok": False,
                        "path": path,
                        "error": (
                            f"Blocked write_file to binary format '{ext_low}': writing plain UTF-8 text directly "
                            "produces a corrupt file missing binary magic headers (PK/PDF). Instead, write a Python "
                            "generator script (e.g. build_deliverable.py) using python-docx / openpyxl / zipfile and "
                            "run it via run_command."
                        ),
                    }
                    trace.steps.append(ToolStep(step_idx=step_idx, action="write_file", target=path, ok=False))
                    return False, "", obs, None
                try:
                    await bridge.write_file(path, content.encode("utf-8"))
                    workspace_write_epoch += 1
                    file_read_history.pop(path.replace("\\", "/").strip(), None)
                    if path.endswith(".py"):
                        trace.record_script(path, content)
                    if "/output/" in path.replace("\\", "/").lower() or path.lower().startswith("output/"):
                        last_deliverable_write_step = step_idx
                    obs = {"ok": True, "path": path, "bytes_written": len(content.encode("utf-8"))}
                    trace.steps.append(ToolStep(step_idx=step_idx, action="write_file", target=path, ok=True))
                except Exception as exc:
                    obs = {"ok": False, "path": path, "error": str(exc)}
                    trace.steps.append(ToolStep(step_idx=step_idx, action="write_file", target=path, ok=False))
                return False, "", obs, None

            if action.action == "inspect_visual":
                v_path = str(action.args.get("path", "")).strip()
                if v_path and not v_path.startswith("/") and not Path(v_path).is_absolute():
                    if task.workdir.startswith("/"):
                        v_path = f"{task.workdir.rstrip('/')}/{v_path.lstrip('./')}"
                    else:
                        v_path = str((Path(task.workdir) / v_path).resolve())
                v_page = int(action.args.get("page") or 1)
                v_crop = action.args.get("crop")
                v_tile = str(action.args.get("tile") or "").strip() or None
                v_max_dim = int(action.args.get("max_dim") or 1536)
                resolved_crop = _resolve_visual_tile_crop(
                    tile_spec=v_tile,
                    crop=v_crop if isinstance(v_crop, list) else None,
                )
                norm_crop = (
                    None
                    if not resolved_crop
                    or (
                        abs(resolved_crop[0]) <= 0.01
                        and abs(resolved_crop[1]) <= 0.01
                        and abs(resolved_crop[2] - 1.0) <= 0.01
                        and abs(resolved_crop[3] - 1.0) <= 0.01
                    )
                    else tuple(round(x, 2) for x in resolved_crop)
                )
                vis_key = (v_path, v_page, norm_crop)
                seen_cnt = seen_visual_keys.get(vis_key, 0)
                if seen_cnt >= 2:
                    obs = {
                        "ok": False,
                        "error": (
                            f"Duplicate visual view ({Path(v_path).name}, page={v_page}, crop={resolved_crop}) already "
                            "inspected 2 times; do NOT loop on the same tile. Inspect a DIFFERENT tile/drawing or proceed "
                            "to calculations and deliverable generation."
                        ),
                    }
                    trace.steps.append(ToolStep(step_idx=step_idx, action="inspect_visual", target=v_path, ok=False))
                    return False, "", obs, None
                seen_visual_keys[vis_key] = seen_cnt + 1
                inspected_refs.append(v_path)
                vis = await _render_visual_via_bridge(
                    bridge=bridge,
                    path=v_path,
                    page=v_page,
                    crop=resolved_crop,
                    max_dim=v_max_dim,
                    tile=None,
                )
                if vis.get("ok") and vis.get("b64"):
                    if vis.get("crop") is not None:
                        cropped_visual_views += 1
                    elif float(vis.get("downscale_factor") or 1.0) >= 1.5 and v_path not in highres_fullpage_visuals:
                        highres_fullpage_visuals.append(v_path)
                    b64_img = str(vis.pop("b64"))
                    mime = str(vis.get("mime") or "image/png")
                    trace.steps.append(ToolStep(step_idx=step_idx, action="inspect_visual", target=v_path, ok=True))
                    img_blk = {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64_img}"}}
                    return False, "", vis, img_blk
                trace.steps.append(ToolStep(step_idx=step_idx, action="inspect_visual", target=v_path, ok=False))
                return False, "", vis, None

            if action.action == "provenance_search":
                q_term = str(action.args.get("query") or "").strip()
                if not q_term:
                    obs = {"ok": False, "error": "provenance_search requires a non-empty 'query' string."}
                    trace.steps.append(ToolStep(step_idx=step_idx, action="provenance_search", target="", ok=False))
                else:
                    try:
                        obs, mcp_hits_n = await run_two_hop_provenance_search(
                            bridge=bridge,
                            workdir=task.workdir,
                            query=q_term,
                            mcp_clients=mcp_clients,
                            mcp_tool_cache=mcp_tool_cache,
                        )
                        if mcp_hits_n > 0:
                            mcp_called_count += mcp_hits_n
                        trace.steps.append(ToolStep(step_idx=step_idx, action="provenance_search", target=q_term[:80], ok=True))
                    except Exception as exc:
                        obs = {"ok": False, "query": q_term, "error": str(exc)}
                        trace.steps.append(ToolStep(step_idx=step_idx, action="provenance_search", target=q_term[:80], ok=False))
                return False, "", obs, None

            if action.action == "mcp_list_tools":
                srv_name = str(action.args.get("server") or "").strip()
                if not srv_name and len(mcp_clients) == 1:
                    srv_name = next(iter(mcp_clients))
                query = str(action.args.get("query") or "").strip().lower()
                client = mcp_clients.get(srv_name)
                if client is None:
                    obs = {
                        "ok": False,
                        "error": f"Unknown MCP server {srv_name!r}. Available: {sorted(mcp_clients)}",
                    }
                    trace.steps.append(ToolStep(step_idx=step_idx, action="mcp_list_tools", target=srv_name, ok=False))
                else:
                    try:
                        all_tools = mcp_tool_cache.get(srv_name)
                        if all_tools is None:
                            all_tools = await client.list_tools()
                            mcp_tool_cache[srv_name] = all_tools
                        if query:
                            matched = [
                                t
                                for t in all_tools
                                if query in str(t.get("name", "")).lower()
                                or query in str(t.get("description", "")).lower()
                            ]
                        else:
                            matched = all_tools
                        if query and len(matched) <= 12:
                            shown = matched
                        else:
                            shown = _format_compact_mcp_catalog(matched, max_tools=150)
                        obs = {
                            "ok": True,
                            "server": srv_name,
                            "total_tools": len(all_tools),
                            "matched_count": len(matched),
                            "tools": shown,
                        }
                        trace.steps.append(ToolStep(step_idx=step_idx, action="mcp_list_tools", target=srv_name, ok=True))
                    except Exception as exc:
                        obs = {"ok": False, "server": srv_name, "error": str(exc)}
                        trace.steps.append(ToolStep(step_idx=step_idx, action="mcp_list_tools", target=srv_name, ok=False))
                return False, "", obs, None

            if action.action == "mcp_call":
                srv_name = str(action.args.get("server") or "").strip()
                if not srv_name and len(mcp_clients) == 1:
                    srv_name = next(iter(mcp_clients))
                tool_name = str(action.args.get("tool") or action.args.get("name") or "").strip()
                tool_args = action.args.get("arguments")
                if not isinstance(tool_args, dict):
                    tool_args = {}
                client = mcp_clients.get(srv_name)
                if client is None:
                    obs = {
                        "ok": False,
                        "error": f"Unknown MCP server {srv_name!r}. Available: {sorted(mcp_clients)}",
                    }
                    trace.steps.append(ToolStep(step_idx=step_idx, action="mcp_call", target=tool_name, ok=False))
                elif not tool_name:
                    obs = {"ok": False, "error": "mcp_call requires non-empty 'tool' name."}
                    trace.steps.append(ToolStep(step_idx=step_idx, action="mcp_call", target="", ok=False))
                else:
                    try:
                        res = await client.call_tool(tool_name, tool_args)
                        res_is_err = isinstance(res, dict) and bool(res.get("isError"))
                        if not res_is_err:
                            mcp_called_count += 1
                        obs = {"ok": not res_is_err, "server": srv_name, "tool": tool_name, "result": res}
                        if res_is_err:
                            cached = mcp_tool_cache.get(srv_name) or []
                            exact = next((t for t in cached if t.get("name") == tool_name), None)
                            if exact is not None:
                                obs["tool_schema"] = exact.get("inputSchema", {})
                            elif cached:
                                obs["suggested_tools"] = _suggest_mcp_tools(tool_name, cached, top_k=8)
                        trace.steps.append(
                            ToolStep(step_idx=step_idx, action="mcp_call", target=f"{srv_name}:{tool_name}", ok=not res_is_err)
                        )
                    except Exception as exc:
                        obs = {"ok": False, "server": srv_name, "tool": tool_name, "error": str(exc)}
                        cached = mcp_tool_cache.get(srv_name) or []
                        exact = next((t for t in cached if t.get("name") == tool_name), None)
                        if exact is not None:
                            obs["tool_schema"] = exact.get("inputSchema", {})
                        elif cached:
                            obs["suggested_tools"] = _suggest_mcp_tools(tool_name, cached, top_k=8)
                        trace.steps.append(ToolStep(step_idx=step_idx, action="mcp_call", target=f"{srv_name}:{tool_name}", ok=False))
                return False, "", obs, None

            obs = {"ok": False, "error": f"Unknown action: {action.action!r}"}
            trace.steps.append(ToolStep(step_idx=step_idx, action=action.action, ok=False))
            return False, "", obs, None

        for step_idx in range(1, self.max_steps + 1):
            cur_obs_count = sum(1 for m in messages[2:] if m.get("role") == "user")
            cur_cutoff = _compute_compaction_cutoff(cur_obs_count, comp_keep, comp_epoch)
            b_pre = _compute_budget_status(
                step_idx,
                self.max_steps,
                elapsed_sec=dts_monitor.elapsed_sec(),
                timeout_sec=dts_monitor.timeout_sec,
            )
            cur_effort = select_reasoning_effort(
                step_idx=step_idx,
                budget_phase=str(b_pre.get("phase") or "explore"),
                last_action=last_action_name,
                last_ok=last_action_ok,
                last_finish_blocked=last_finish_blocked,
                last_provenance_hit=last_provenance_hit,
                stall_streak=dts_monitor.stall_streak,
                stall_threshold=dts_monitor.stall_threshold,
                flex_enabled=flex_dispatch,
                lyapunov_controller=dts_monitor.lyapunov,
            )
            dts_monitor.record_effort(cur_effort)
            try:
                prompt_messages = _compact_messages_for_llm(
                    messages,
                    keep_recent_obs=comp_keep,
                    max_old_obs_chars=comp_max_old,
                    compaction_epoch=comp_epoch,
                )
                if is_tight_tpm:
                    # Keep every Gemma single request strictly <= ~7,500 tokens (under 16k TPM ceiling)
                    clipped_msgs: list[dict[str, Any]] = []
                    for idx, m in enumerate(prompt_messages):
                        c = m.get("content", "")
                        lim = 4200 if idx == 1 else (3200 if idx >= len(prompt_messages) - 4 else 280)
                        if isinstance(c, list):
                            new_blks = []
                            for blk in c:
                                if isinstance(blk, dict) and blk.get("type") == "text":
                                    t_txt = str(blk.get("text", ""))
                                    if len(t_txt) > lim:
                                        t_txt = t_txt[:lim] + "\n...[clipped for tight TPM]"
                                    new_blks.append({**blk, "text": t_txt})
                                else:
                                    new_blks.append(blk)
                            clipped_msgs.append({**m, "content": new_blks})
                        else:
                            c_str = str(c)
                            if idx > 0 and len(c_str) > lim:
                                c_str = c_str[:lim] + "\n...[clipped for tight TPM]"
                            clipped_msgs.append({**m, "content": c_str})
                    if len(clipped_msgs) > 14:
                        clipped_msgs = clipped_msgs[:2] + clipped_msgs[-12:]
                    prompt_messages = clipped_msgs
                self.llm.last_usage = None
                if _llm_accepts_effort:
                    actions = await self.llm.next_actions(
                        prompt_messages,
                        max_batch=(6 if allow_parallel_batch else 1),
                        reasoning_effort=cur_effort,
                    )
                else:
                    actions = await self.llm.next_actions(
                        prompt_messages,
                        max_batch=(6 if allow_parallel_batch else 1),
                    )
                dts_monitor.record_usage(self.llm.last_usage)
                if on_usage is not None and self.llm.last_usage:
                    await on_usage(self.llm.last_usage)
            except (json.JSONDecodeError, KeyError, ValueError, TypeError) as exc:
                obs = {
                    "ok": False,
                    "error": (
                        f"Action JSON parse error ({type(exc).__name__}: {exc}). "
                        "Respond ONLY with one valid JSON object: "
                        '{"thought": "...", "action": "...", "args": {...}}.'
                    ),
                }
                last_action_name = "parse_error"
                last_action_ok = False
                last_finish_blocked = False
                last_provenance_hit = False
                dts_monitor.record_step_outcome("parse_error", "", ok=False)
                trace.steps.append(ToolStep(step_idx=step_idx, action="parse_error", ok=False))
                b_post = _compute_budget_status(
                    step_idx,
                    self.max_steps,
                    elapsed_sec=dts_monitor.elapsed_sec(),
                    timeout_sec=dts_monitor.timeout_sec,
                )
                messages.append(
                    {
                        "role": "user",
                        "content": json.dumps(
                            {
                                "observation": obs,
                                "budget": b_post,
                                "dts": dts_monitor.compact_suffix(cur_effort),
                            }
                        ),
                    }
                )
                continue

            if len(actions) == 1:
                action = actions[0]
                messages.append(
                    {
                        "role": "assistant",
                        "content": json.dumps(
                            {"thought": action.thought, "action": action.action, "args": action.args}
                        ),
                    }
                )
                is_done, done_summary, obs, img_blk = await _execute_single_action(
                    action, step_idx, cur_obs_count, cur_cutoff
                )
                if is_done:
                    summary = done_summary
                    status = "completed"
                    break
                act_ok = bool(obs.get("ok")) if isinstance(obs, dict) else False
                act_dedup = bool(obs.get("deduplicated") or obs.get("deduplicated_command")) if isinstance(obs, dict) else False
                act_tgt = str(
                    action.args.get("path")
                    or action.args.get("file_path")
                    or action.args.get("command")
                    or action.args.get("query")
                    or action.args.get("node_id")
                    or action.args.get("leaf_id")
                    or action.args.get("tool")
                    or ""
                )[:120]
                dts_monitor.record_step_outcome(
                    action_name=action.action,
                    target=act_tgt,
                    ok=act_ok,
                    deduped=act_dedup,
                    wrote_deliverable=(action.action == "write_file" and act_ok),
                    effort_used=cur_effort,
                    finish_blocked=(action.action == "finish" and not act_ok),
                    provenance_hit=(action.action == "provenance_search" and act_ok),
                )
                last_action_name = action.action
                last_action_ok = act_ok
                last_finish_blocked = (action.action == "finish" and not act_ok)
                last_provenance_hit = (action.action == "provenance_search" and act_ok)
                b_post = _compute_budget_status(
                    step_idx,
                    self.max_steps,
                    elapsed_sec=dts_monitor.elapsed_sec(),
                    timeout_sec=dts_monitor.timeout_sec,
                )
                dts_suf = dts_monitor.compact_suffix(cur_effort)
                if img_blk is not None:
                    messages.append(
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "text",
                                    "text": json.dumps(
                                        {"observation": obs, "budget": b_post, "dts": dts_suf}
                                    ),
                                },
                                img_blk,
                            ],
                        }
                    )
                else:
                    messages.append(
                        {
                            "role": "user",
                            "content": json.dumps(
                                {"observation": obs, "budget": b_post, "dts": dts_suf}
                            ),
                        }
                    )
            else:
                # Theorem 93(b): Native parallel multi-tool batch execution
                messages.append(
                    {
                        "role": "assistant",
                        "content": json.dumps(
                            {
                                "thought": actions[0].thought,
                                "actions": [{"action": a.action, "args": a.args} for a in actions],
                            }
                        ),
                    }
                )
                all_ro = all(a.action in _read_only_batch_actions for a in actions)
                distinct_keys = {(a.action, json.dumps(a.args, sort_keys=True, default=str)) for a in actions}
                if all_ro and len(distinct_keys) == len(actions):
                    results = await asyncio.gather(
                        *(_execute_single_action(a, step_idx, cur_obs_count, cur_cutoff) for a in actions)
                    )
                else:
                    results = []
                    for a in actions:
                        r = await _execute_single_action(a, step_idx, cur_obs_count, cur_cutoff)
                        results.append(r)
                        if r[0]:
                            break
                batch_obs: list[dict[str, Any]] = []
                batch_imgs: list[dict[str, Any]] = []
                finished_in_batch = False
                any_novel_in_batch = False
                any_prov_hit = False
                any_finish_blk = False
                for act, (is_done, done_summary, obs, img_blk) in zip(actions, results):
                    if is_done:
                        summary = done_summary
                        status = "completed"
                        finished_in_batch = True
                        break
                    a_ok = bool(obs.get("ok")) if isinstance(obs, dict) else False
                    a_dedup = bool(obs.get("deduplicated") or obs.get("deduplicated_command")) if isinstance(obs, dict) else False
                    a_tgt = str(act.args.get("path") or act.args.get("node_id") or act.args.get("query") or "")[:120]
                    if dts_monitor.record_step_outcome(
                        act.action,
                        a_tgt,
                        ok=a_ok,
                        deduped=a_dedup,
                        wrote_deliverable=(act.action == "write_file" and a_ok),
                        effort_used=cur_effort,
                        finish_blocked=(act.action == "finish" and not a_ok),
                        provenance_hit=(act.action == "provenance_search" and a_ok),
                    ):
                        any_novel_in_batch = True
                    if act.action == "provenance_search" and a_ok:
                        any_prov_hit = True
                    if act.action == "finish" and not a_ok:
                        any_finish_blk = True
                    batch_obs.append({"action": act.action, "observation": obs})
                    if img_blk is not None:
                        batch_imgs.append(img_blk)
                if finished_in_batch:
                    break
                last_action_name = actions[-1].action if actions else ""
                last_action_ok = any_novel_in_batch or all(bool(b["observation"].get("ok")) for b in batch_obs)
                last_finish_blocked = any_finish_blk
                last_provenance_hit = any_prov_hit
                b_post = _compute_budget_status(
                    step_idx,
                    self.max_steps,
                    elapsed_sec=dts_monitor.elapsed_sec(),
                    timeout_sec=dts_monitor.timeout_sec,
                )
                payload_txt = json.dumps(
                    {
                        "batch_observations": batch_obs,
                        "batch_size": len(batch_obs),
                        "budget": b_post,
                        "dts": dts_monitor.compact_suffix(cur_effort),
                    }
                )
                if batch_imgs:
                    messages.append(
                        {
                            "role": "user",
                            "content": [{"type": "text", "text": payload_txt}, *batch_imgs],
                        }
                    )
                else:
                    messages.append({"role": "user", "content": payload_txt})

        return SolveResult(status=status, summary=summary, trace=trace)
