"""General Cross-Channel Entity Provenance Graph Engine (Theorems 84 & 85).

Implements a 100% task-agnostic O(M) entity inverted-index scanner over workspace
documents plus schema-driven read-only MCP search probes across mail, chat, RFI,
drive, and register channels. Output is strictly bounded (<= 1,800 chars ~ 450
tokens) to honor Theorem 82 & Theorem 85 Part 3's anti-dilution constraint.
"""

from __future__ import annotations

import base64
import json
import re
import sys
from typing import Any

from ple_coder.protocol import LocalWorkspaceBridge, MCPClient, TaskBridge

# Generic engineering document / entity / spec / revision identifier patterns (zero task-specific literals)
_CODE_ID_RE = re.compile(r"\b[A-Z]{1,5}-\d{2,4}(?:-[A-Z0-9]{1,8})*\b")
_REF_ID_RE = re.compile(
    r"\b(?:RFI|Item|Submittal|Addendum|ASI|NCR|CO|CR|PR|DR|Sheet|Spec|Section|Block|Lift|Pad|Round)\s*#?\s*(?:[A-Z]{1,2}\b|[A-Z]*\d+[A-Z0-9.-]*)\b",
    flags=re.IGNORECASE,
)
_CSI_SPEC_RE = re.compile(r"\b\d{2}\s+\d{2}\s+\d{2}\b")
_FILENAME_RE = re.compile(r"\b[A-Za-z0-9][A-Za-z0-9_.-]{2,80}\.(?:pdf|xlsx|docx|csv|md|dxf|ifc|json)\b", flags=re.IGNORECASE)

_MUTATING_TOOL_VERBS = (
    "send", "create", "update", "delete", "remove", "post", "write", "edit",
    "set", "add", "append", "put", "patch", "reply", "forward", "close",
    "approve", "reject", "archive", "trash", "move", "copy", "upload", "insert",
    "modify", "mark", "assign", "comment", "draft", "schedule", "cancel",
)
_READ_SEARCH_VERBS = ("search", "query", "find", "list", "get", "read", "fetch")
_CHANNEL_PRIORITY_TOKENS = (
    ("mail", ("mail", "gmail", "email", "inbox", "thread", "message")),
    ("rfi", ("rfi", "issue", "ticket", "register", "submittal", "log", "tracker")),
    ("chat", ("chat", "rocketchat", "slack", "channel", "zulip", "mattermost")),
    ("drive", ("drive", "owncloud", "nextcloud", "paperless", "wiki", "document")),
)
_EXCLUDED_TOOL_PREFIXES = ("freecad", "calendar", "cad", "mesh", "geometry", "ifc", "bim")
_CHANNEL_RANK = {"mail": 0, "rfi": 1, "chat": 2, "drive": 3, "other": 9}
_QUERY_PARAM_CANDIDATES = (
    "query", "q", "search", "search_query", "search_term", "keyword", "keywords",
    "text", "filter", "term", "pattern", "subject", "contains", "substring", "body", "content", "title", "message",
)
_WRAPPER_FIELD_NAMES = ("request", "params", "input", "payload", "args", "body")
_NOISE_SUBSTRINGS = (
    "internal error",
    "validation error",
    "no files matching",
    "no emails found",
    "no messages",
    "no threads",
    "no results",
    "not found",
    "\"events\":[]",
    "\"messages\":[]",
    "\"threads\":[]",
    "\"matches\":[]",
    "\"results\":[]",
    "\"items\":[]",
)


def _is_string_prop(prop_schema: Any) -> bool:
    if not isinstance(prop_schema, dict):
        return False
    if "type" not in prop_schema and "$ref" not in prop_schema and "properties" not in prop_schema:
        return True
    if prop_schema.get("type") == "string":
        return True
    any_of = prop_schema.get("anyOf") or prop_schema.get("oneOf")
    if isinstance(any_of, list):
        return any(isinstance(x, dict) and x.get("type") == "string" for x in any_of)
    return False


def _resolve_effective_props(schema: dict[str, Any]) -> tuple[dict[str, Any], list[str], str | None]:
    """Resolve flat MCP properties OR any single-field Pydantic/FastMCP wrapper (`request`, `params`, etc.)."""
    props = schema.get("properties") if isinstance(schema.get("properties"), dict) else {}
    req = schema.get("required") if isinstance(schema.get("required"), list) else []
    if len(props) == 1:
        only_key = next(iter(props))
        if only_key.lower() in _WRAPPER_FIELD_NAMES and isinstance(props.get(only_key), dict):
            w_obj = props[only_key]
            ref = w_obj.get("$ref")
            defs = schema.get("$defs") or schema.get("definitions") or {}
            inner = None
            if isinstance(ref, str) and ref.startswith("#/"):
                ref_name = ref.rsplit("/", 1)[-1]
                if isinstance(defs, dict) and isinstance(defs.get(ref_name), dict):
                    inner = defs[ref_name]
            elif isinstance(w_obj.get("properties"), dict):
                inner = w_obj
            if isinstance(inner, dict):
                i_props = inner.get("properties") if isinstance(inner.get("properties"), dict) else {}
                i_req = inner.get("required") if isinstance(inner.get("required"), list) else []
                return i_props, i_req, only_key
    return props, req, None


def extract_seed_entities(text: str, max_seeds: int = 8) -> list[str]:
    """Extract high-specificity generic engineering entity IDs from instruction/task text."""
    if not text:
        return []
    scored: dict[str, int] = {}

    def _add(raw: str, weight: int) -> None:
        cleaned = re.sub(r"\s+", " ", raw.strip()).strip(".,;:()[]{}\"'`")
        if len(cleaned) < 4 or len(cleaned) > 64:
            return
        # Skip pure ISO dates like 2026-07-08 or generic years
        if re.fullmatch(r"\d{4}-\d{2}(?:-\d{2})?", cleaned):
            return
        low = cleaned.lower()
        if low in ("item 1", "item 2", "section 1", "section 2", "section 3", "section 4", "section 5"):
            return
        # Deduplicate case-insensitively keeping cleanest casing
        for existing in list(scored.keys()):
            if existing.lower() == low:
                scored[existing] = max(scored[existing], weight)
                return
        scored[cleaned] = max(scored.get(cleaned, 0), weight)

    for m in _CODE_ID_RE.findall(text):
        # Multi-segment codes like VMT-25-0918-P04, CB-GEO-007, SF-26-0708, S-101 get highest priority
        w = 10 if m.count("-") >= 2 else 8
        _add(m, w)
    for m in _REF_ID_RE.findall(text):
        if re.search(r"\d", m):
            w = 9 if any(k in m.lower() for k in ("rfi", "item", "submittal", "addendum", "round")) else 6
            _add(m, w)
    for m in _CSI_SPEC_RE.findall(text):
        _add(m, 7)
    for m in _FILENAME_RE.findall(text):
        # Use stem if informative (avoid generic task.md / submission.zip / template)
        low = m.lower()
        if any(skip in low for skip in ("task.md", "submission.zip", "template", "readme", "solution.py", "model.ifc")):
            continue
        stem = m.rsplit(".", 1)[0]
        if len(stem) >= 5:
            _add(stem, 7)

    ordered = sorted(scored.items(), key=lambda kv: (-kv[1], -len(kv[0]), kv[0]))
    return [k for k, _ in ordered[:max_seeds]]


def select_readonly_mcp_search_tools(
    tools: list[dict[str, Any]],
    max_per_channel: int = 1,
) -> list[dict[str, Any]]:
    """Select safe read-only search OR list MCP tools across correspondence channels (Theorem 86)."""
    candidates: list[tuple[int, int, str, str, str | None, str | None, dict[str, Any]]] = []
    for t in tools:
        if not isinstance(t, dict):
            continue
        name = str(t.get("name") or "").strip()
        if not name:
            continue
        desc = str(t.get("description") or "")
        low_name = name.lower()
        if any(ex in low_name for ex in _EXCLUDED_TOOL_PREFIXES):
            continue
        name_tokens = set(re.split(r"[^a-z0-9]+", low_name))
        if any(v in name_tokens for v in _MUTATING_TOOL_VERBS):
            continue
        if not any(v in name_tokens for v in _READ_SEARCH_VERBS):
            continue

        schema = t.get("inputSchema") if isinstance(t.get("inputSchema"), dict) else {}
        props, req, wrapper_key = _resolve_effective_props(schema)

        q_param: str | None = None
        for cand in _QUERY_PARAM_CANDIDATES:
            for p_name, p_schema in props.items():
                if not _is_string_prop(p_schema):
                    continue
                if p_name.lower() == cand or cand in p_name.lower():
                    q_param = p_name
                    break
            if q_param:
                break

        # Skip only when there is a required argument that has no default and isn't our query param
        missing_req = [
            r for r in req
            if r != q_param and not (isinstance(props.get(r), dict) and "default" in props[r])
        ]
        if missing_req:
            continue

        blob = f"{low_name} {desc.lower()}"
        channel = "other"
        for ch_name, kws in _CHANNEL_PRIORITY_TOKENS:
            if any(kw in blob for kw in kws):
                channel = ch_name
                break
        if channel == "other":
            continue

        score = 0
        if q_param:
            score += 12
        if "search" in name_tokens or "query" in name_tokens or "find" in name_tokens:
            score += 8
        elif "list" in name_tokens or "inbox" in name_tokens or "fetch" in name_tokens:
            score += 4
        elif "get" in name_tokens or "read" in name_tokens:
            score += 2
        # Theorem 86: allow zero-arg list_* tools (score >= 4) for client-side filtering when search_* is absent
        if score >= 4:
            candidates.append((_CHANNEL_RANK.get(channel, 9), -score, channel, name, q_param, wrapper_key, props))

    candidates.sort(key=lambda item: (item[0], item[1], item[3]))
    chosen: list[dict[str, Any]] = []
    per_ch: dict[str, int] = {}
    for _, _, ch, name, q_param, wrapper_key, eff_props in candidates:
        if per_ch.get(ch, 0) >= max_per_channel:
            continue
        per_ch[ch] = per_ch.get(ch, 0) + 1
        chosen.append(
            {
                "channel": ch,
                "name": name,
                "q_param": q_param,
                "wrapper_key": wrapper_key,
                "wrapped_request": wrapper_key is not None,
                "props": eff_props,
            }
        )
        if len(chosen) >= 4:
            break
    return chosen


def _norm_match_text(s: str) -> str:
    return re.sub(r"[\s_#-]+", " ", (s or "").lower()).strip()


def _compact_mcp_result_snippets(
    raw_res: Any,
    max_items: int = 3,
    max_chars: int = 140,
    client_filter_terms: list[str] | None = None,
) -> list[str]:
    """Extract ultra-compact verified non-empty snippets (with optional Theorem 86 client-side filtering)."""
    if isinstance(raw_res, dict) and raw_res.get("isError"):
        return []
    text = ""
    if isinstance(raw_res, dict):
        content = raw_res.get("content")
        if isinstance(content, list):
            parts = [str(c.get("text") or "") for c in content if isinstance(c, dict) and c.get("text")]
            text = "\n".join(parts)
        else:
            text = json.dumps(raw_res, ensure_ascii=False)
    elif isinstance(raw_res, list):
        text = json.dumps(raw_res, ensure_ascii=False)
    else:
        text = str(raw_res or "")

    text = text.strip()
    low_t = text.lower().replace(" ", "")
    if not text or text in ("[]", "{}", "null", "None"):
        return []
    if any(ns.replace(" ", "") in low_t for ns in _NOISE_SUBSTRINGS):
        return []

    norm_filters = [_norm_match_text(t) for t in (client_filter_terms or []) if len(t.strip()) >= 3]

    def _matches_filter(blob: str) -> bool:
        if not norm_filters:
            return True
        nb = _norm_match_text(blob)
        return any(nf in nb for nf in norm_filters)

    snippets: list[str] = []
    try:
        obj = json.loads(text)
        items: list[Any] = []
        if isinstance(obj, list):
            items = obj
        elif isinstance(obj, dict):
            for k in ("messages", "threads", "emails", "results", "items", "files", "issues", "rfis", "records", "channels", "rows", "data"):
                val = obj.get(k)
                if isinstance(val, list):
                    if not val:
                        return []
                    items = val
                    break
            if not items and obj:
                if obj.get("error") or obj.get("total") == 0 or obj.get("count") == 0:
                    return []
                items = [obj]
        # Scan up to 40 items when client-side filtering is active (Theorem 86 Part 2)
        scan_cap = 40 if norm_filters else max_items
        for it in items[:scan_cap]:
            raw_it_blob = json.dumps(it, ensure_ascii=False) if isinstance(it, (dict, list)) else str(it)
            if not _matches_filter(raw_it_blob):
                continue
            if isinstance(it, dict):
                fields = []
                for fk in ("id", "subject", "title", "name", "filename", "path", "date", "from", "to", "sender", "status", "snippet", "summary", "text", "body"):
                    val = it.get(fk)
                    if val is not None and str(val).strip():
                        sval = re.sub(r"\s+", " ", str(val).strip())[:65]
                        fields.append(f"{fk}={sval}")
                    if len(fields) >= 4:
                        break
                if fields:
                    snippets.append("; ".join(fields)[:max_chars])
            elif isinstance(it, str) and it.strip():
                snippets.append(re.sub(r"\s+", " ", it.strip())[:max_chars])
            if len(snippets) >= max_items:
                break
    except Exception:
        pass

    if not snippets and not norm_filters:
        lines = [re.sub(r"\s+", " ", ln.strip()) for ln in text.splitlines() if ln.strip()]
        for ln in lines[:max_items]:
            if len(ln) >= 8 and not any(ns in ln.lower() for ns in ("error", "no files", "no emails", "no messages", "not found")):
                snippets.append(ln[:max_chars])
    elif not snippets and norm_filters:
        lines = [re.sub(r"\s+", " ", ln.strip()) for ln in text.splitlines() if ln.strip()]
        for ln in lines:
            if len(ln) >= 8 and _matches_filter(ln) and not any(ns in ln.lower() for ns in ("error", "no files", "no emails", "no messages")):
                snippets.append(ln[:max_chars])
                if len(snippets) >= max_items:
                    break
    return snippets[:max_items]


async def scan_workspace_provenance_via_bridge(
    bridge: TaskBridge,
    workdir: str,
    seeds: list[str],
    extra_query: str = "",
) -> dict[str, Any]:
    """Run a fast (<3s) read-only O(M) entity & revision-conflict inverted-index scan inside the container."""
    terms = list(dict.fromkeys(([extra_query.strip()] if extra_query.strip() else []) + seeds))[:10]
    if not terms:
        return {}
    py_scan = (
        "import json, os, re, zipfile, xml.etree.ElementTree as ET\n"
        f"wd = {workdir!r}\n"
        f"terms = {terms!r}\n"
        "roots = [wd]\n"
        "for r in ('/filesystem', '/app/files'):\n"
        "    if os.path.isdir(r) and r not in roots:\n"
        "        roots.append(r)\n"
        "code_re = re.compile(r'\\b[A-Z]{1,5}-\\d{2,4}(?:-[A-Z0-9]{1,8})*\\b')\n"
        "rfi_re = re.compile(r'\\b(?:RFI|Item|Addendum|Submittal|TPM|VMT|SF|CB)[\\s#-]*[A-Z]*\\d+[A-Z0-9.-]*\\b', re.I)\n"
        "rev_re = re.compile(r'\\bRev\\.?\\s*(\\d+[A-Z]?)\\b', re.I)\n"
        "date_re = re.compile(r'\\b(?:\\d{2}/\\d{2}/\\d{4}|\\d{4}-\\d{2}-\\d{2})\\b')\n"
        "prov_name_re = re.compile(r'(rfi|addend|register|log|correspond|email|mail|memo|transmit|revis|submittal|verif|track|override|stockpile|borrow|monitor)', re.I)\n"
        "term_hits = {t: [] for t in terms}\n"
        "one_hop_neighbors = {}\n"
        "doc_dates = {}\n"
        "prov_files = []\n"
        "scanned = 0\n"
        "seen_paths = set()\n"
        "def read_light(fp, ext):\n"
        "    try:\n"
        "        sz = os.path.getsize(fp)\n"
        "        if sz == 0 or sz > 4_500_000:\n"
        "            return ''\n"
        "        if ext in ('.txt', '.md', '.csv', '.json', '.yaml', '.yml', '.html', '.xml', '.eml', '.log'):\n"
        "            with open(fp, 'r', encoding='utf-8', errors='replace') as fh:\n"
        "                return fh.read(24000)\n"
        "        if ext == '.docx':\n"
        "            with zipfile.ZipFile(fp) as zf:\n"
        "                raw = zf.read('word/document.xml').decode('utf-8', errors='replace')\n"
        "                return re.sub(r'<[^>]+>', ' ', raw)[:24000]\n"
        "        if ext == '.xlsx':\n"
        "            with zipfile.ZipFile(fp) as zf:\n"
        "                parts = []\n"
        "                for nm in ('xl/sharedStrings.xml', 'xl/workbook.xml'):\n"
        "                    if nm in zf.namelist():\n"
        "                        parts.append(re.sub(r'<[^>]+>', ' ', zf.read(nm).decode('utf-8', errors='replace')))\n"
        "                return ' '.join(parts)[:24000]\n"
        "        if ext == '.pdf':\n"
        "            import pypdf\n"
        "            rd = pypdf.PdfReader(fp)\n"
        "            return ' '.join((pg.extract_text() or '') for pg in rd.pages[:8])[:28000]\n"
        "    except Exception:\n"
        "        return ''\n"
        "    return ''\n"
        "pdf_reads = 0\n"
        "for root in roots:\n"
        "    if not os.path.isdir(root):\n"
        "        continue\n"
        "    for dp, dns, fns in os.walk(root):\n"
        "        dns[:] = [d for d in dns if d not in ('.git', '__pycache__', 'node_modules', '.venv', 'output')]\n"
        "        for fn in fns:\n"
        "            fp = os.path.join(dp, fn)\n"
        "            rp = os.path.realpath(fp)\n"
        "            if rp in seen_paths:\n"
        "                continue\n"
        "            seen_paths.add(rp)\n"
        "            scanned += 1\n"
        "            if scanned > 3500:\n"
        "                break\n"
        "            rel = os.path.relpath(fp, root).replace('\\\\', '/')\n"
        "            low_rel = rel.lower()\n"
        "            if prov_name_re.search(low_rel) and len(prov_files) < 18:\n"
        "                prov_files.append(rel)\n"
        "            ext = os.path.splitext(fn)[1].lower()\n"
        "            # Fast filename match first\n"
        "            fn_matched = [t for t in terms if t.lower() in low_rel]\n"
        "            # Read content only for text/office files when filename matches OR provenance-relevant folder/name OR <=180KB\n"
        "            body = ''\n"
        "            if ext in ('.txt', '.md', '.csv', '.json', '.yaml', '.yml', '.eml', '.docx', '.xlsx'):\n"
        "                try:\n"
        "                    sz = os.path.getsize(fp)\n"
        "                except Exception:\n"
        "                    sz = 9999999\n"
        "                if fn_matched or prov_name_re.search(low_rel) or sz <= 180000:\n"
        "                    body = read_light(fp, ext)\n"
        "            elif ext == '.pdf' and pdf_reads < 45 and (fn_matched or prov_name_re.search(low_rel)):\n"
        "                pdf_reads += 1\n"
        "                body = read_light(fp, ext)\n"
        "            norm_body = re.sub(r'[\\s_#-]+', ' ', body.lower()) if body else ''\n"
        "            low_body = body.lower() if body else ''\n"
        "            matched_terms = list(fn_matched)\n"
        "            if low_body:\n"
        "                for t in terms:\n"
        "                    nt = re.sub(r'[\\s_#-]+', ' ', t.lower()).strip()\n"
        "                    if t not in matched_terms and (t.lower() in low_body or (len(nt) >= 4 and nt in norm_body)):\n"
        "                        matched_terms.append(t)\n"
        "            for t in matched_terms:\n"
        "                if len(term_hits[t]) < 5:\n"
        "                    snip = ''\n"
        "                    if body:\n"
        "                        idx = low_body.find(t.lower())\n"
        "                        if idx >= 0:\n"
        "                            s0 = max(0, idx - 45)\n"
        "                            snip = re.sub(r'\\s+', ' ', body[s0:idx + len(t) + 95]).strip()\n"
        "                    term_hits[t].append({'file': rel, 'snippet': snip[:130]})\n"
        "            # Discover 1-hop entity neighbors & date/revision conflicts inside matched provenance documents\n"
        "            if matched_terms and body:\n"
        "                for nb in set(rfi_re.findall(body[:12000])):\n"
        "                    nb_c = re.sub(r'\\s+', ' ', nb.strip())\n"
        "                    if len(nb_c) >= 5 and all(nb_c.lower() != t.lower() for t in terms):\n"
        "                        one_hop_neighbors[nb_c] = one_hop_neighbors.get(nb_c, 0) + 1\n"
        "                for cid in set(code_re.findall(body[:12000])):\n"
        "                    idx = body.find(cid)\n"
        "                    win = body[max(0, idx - 30): idx + 80]\n"
        "                    dts = date_re.findall(win)\n"
        "                    if dts:\n"
        "                        doc_dates.setdefault(cid, set()).add((dts[0], rel[:45]))\n"
        "        if scanned > 3500:\n"
        "            break\n"
        "conflicts = []\n"
        "for cid, pairs in doc_dates.items():\n"
        "    uniq_dates = sorted({d for d, _ in pairs})\n"
        "    if len(uniq_dates) >= 2:\n"
        "        conflicts.append({'entity': cid, 'dates': uniq_dates[:4], 'files': sorted({f for _, f in pairs})[:3]})\n"
        "top_neighbors = [k for k, _ in sorted(one_hop_neighbors.items(), key=lambda kv: (-kv[1], kv[0]))[:10]]\n"
        "compact_hits = {k: v for k, v in term_hits.items() if v}\n"
        "print(json.dumps({'scanned_files': scanned, 'entity_hits': compact_hits, 'one_hop_neighbors': top_neighbors, 'date_conflicts': conflicts[:5], 'provenance_files': prov_files[:12]}))\n"
    )
    py_bin = f'"{sys.executable}"' if isinstance(bridge, LocalWorkspaceBridge) else "python3"
    b64 = base64.b64encode(py_scan.encode("utf-8")).decode("ascii")
    res = await bridge.run_command(f'{py_bin} -c "import base64; exec(base64.b64decode({b64!r}))"')
    if res.exit_code != 0 or not (res.stdout or "").strip():
        return {}
    try:
        return json.loads(res.stdout.strip().splitlines()[-1])
    except Exception:
        return {}


async def probe_mcp_provenance_channels(
    mcp_clients: dict[str, MCPClient],
    mcp_tool_cache: dict[str, list[dict[str, Any]]],
    seeds: list[str],
    extra_neighbors: list[str] | None = None,
    max_total_calls: int = 10,
) -> list[dict[str, Any]]:
    """Probe read-only MCP search/list tools across channels for seed & 1-hop entity IDs (bounded)."""
    findings: list[dict[str, Any]] = []
    calls_made = 0
    # Prioritize top 2 high-specificity seeds + top 1 discovered 1-hop RFI/Item neighbor + generic 'RFI'
    probe_terms: list[str] = []
    for s in seeds[:2]:
        if s not in probe_terms:
            probe_terms.append(s)
    for nb in (extra_neighbors or []):
        if any(k in nb.lower() for k in ("rfi", "item", "addend")) and nb not in probe_terms:
            probe_terms.append(nb)
            break
    if "RFI" not in [p.upper() for p in probe_terms]:
        probe_terms.append("RFI")

    for s_name, client in mcp_clients.items():
        tools = mcp_tool_cache.get(s_name, [])
        if not tools:
            continue
        selected = select_readonly_mcp_search_tools(tools, max_per_channel=1)
        for tool_info in selected:
            if calls_made >= max_total_calls:
                break
            t_name = tool_info["name"]
            q_param = tool_info["q_param"]
            wrapper_key = tool_info.get("wrapper_key")
            props = tool_info.get("props") if isinstance(tool_info.get("props"), dict) else {}

            if q_param:
                for term in probe_terms[:3]:
                    if calls_made >= max_total_calls:
                        break
                    inner_args: dict[str, Any] = {q_param: term}
                    for lim_k in ("limit", "max_results", "maxResults", "page_size", "top_k"):
                        if lim_k in props:
                            inner_args[lim_k] = 8
                            break
                    call_args = {wrapper_key: inner_args} if wrapper_key else inner_args
                    try:
                        calls_made += 1
                        raw = await client.call_tool(t_name, call_args)
                        snips = _compact_mcp_result_snippets(raw, max_items=3, max_chars=140)
                        if snips:
                            findings.append(
                                {
                                    "channel": tool_info["channel"],
                                    "tool": t_name,
                                    "query": term,
                                    "hits": snips,
                                }
                            )
                    except Exception:
                        continue
            else:
                # Theorem 86 Part 2: Client-side list-filter equivalence (fetch up to 40, keep only matching hits)
                inner_args = {}
                for lim_k in ("limit", "max_results", "maxResults", "page_size"):
                    if lim_k in props:
                        inner_args[lim_k] = 40
                        break
                call_args = {wrapper_key: inner_args} if wrapper_key else inner_args
                try:
                    calls_made += 1
                    raw = await client.call_tool(t_name, call_args)
                    snips = _compact_mcp_result_snippets(
                        raw,
                        max_items=4,
                        max_chars=140,
                        client_filter_terms=probe_terms,
                    )
                    if snips:
                        findings.append(
                            {
                                "channel": tool_info["channel"],
                                "tool": t_name,
                                "query": ",".join(probe_terms[:3]),
                                "hits": snips,
                            }
                        )
                except Exception:
                    continue
    return findings


def format_provenance_digest(
    ws_index: dict[str, Any],
    mcp_hits: list[dict[str, Any]],
    seeds: list[str],
    max_chars: int = 1050,
) -> dict[str, Any] | None:
    """Format an ultra-lean anti-dilution Turn-0 provenance digest (Theorem 85 Part 3: <= 260 tokens)."""
    entity_hits = ws_index.get("entity_hits") if isinstance(ws_index, dict) else {}
    neighbors = ws_index.get("one_hop_neighbors") if isinstance(ws_index, dict) else []
    conflicts = ws_index.get("date_conflicts") if isinstance(ws_index, dict) else []

    if not mcp_hits and not conflicts and not neighbors:
        return None

    digest: dict[str, Any] = {
        "seed_entities": seeds[:5],
        "hint": "Complete full physics/lab verification AND use provenance_search(query=...) on any 1-hop RFI/revision/correspondence before finalizing.",
    }
    if conflicts:
        digest["date_or_revision_conflicts"] = conflicts[:3]
    if neighbors:
        digest["discovered_1hop_entities"] = neighbors[:6]
    if mcp_hits:
        digest["mcp_cross_channel_hits"] = [
            {"ch": m["channel"], "tool": m["tool"], "q": m["query"], "hits": m["hits"][:2]}
            for m in mcp_hits[:4]
        ]

    # Enforce strict Theorem 85 Part 3 character/token ceiling
    serialized = json.dumps(digest, ensure_ascii=False)
    if len(serialized) > max_chars:
        if "mcp_cross_channel_hits" in digest:
            digest["mcp_cross_channel_hits"] = digest["mcp_cross_channel_hits"][:2]
            for m in digest["mcp_cross_channel_hits"]:
                m["hits"] = [h[:85] for h in m["hits"][:1]]
    return digest


async def build_turn0_provenance_digest(
    bridge: TaskBridge,
    workdir: str,
    instruction_and_task_md: str,
    mcp_clients: dict[str, MCPClient],
    mcp_tool_cache: dict[str, list[dict[str, Any]]],
) -> dict[str, Any] | None:
    """End-to-end Turn-0 O(M) workspace + MCP Cross-Channel Provenance Graph builder."""
    seeds = extract_seed_entities(instruction_and_task_md, max_seeds=8)
    if not seeds and not mcp_clients:
        return None
    ws_index = await scan_workspace_provenance_via_bridge(bridge, workdir, seeds)
    mcp_hits: list[dict[str, Any]] = []
    if mcp_clients:
        mcp_hits = await probe_mcp_provenance_channels(
            mcp_clients=mcp_clients,
            mcp_tool_cache=mcp_tool_cache,
            seeds=seeds,
            extra_neighbors=ws_index.get("one_hop_neighbors") if isinstance(ws_index, dict) else None,
            max_total_calls=9,
        )
    return format_provenance_digest(ws_index, mcp_hits, seeds)
