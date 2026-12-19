"""Closed-Loop Official PLE Harbor Wake -> Sleep Trace Miner (Theorems 39 & 80).

Ingests real Harbor `runs/*` directories (`results.json`, `verifier/grade.json`,
`verifier/artifacts.json`, `verifier/paper_score.json`, `verifier/test-stdout.txt`,
and `agent/ple-coder-v1.txt`), attributes each episode to its traversed Skill Tree
branches, computes bounded shaped rewards (Theorem 80), mines structured failure
classes, and runs `SleepEngine` + `GuardrailDistiller` to evolve the Skill Tree
strictly from real PLE trajectories under frozen model weights.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ple_coder.sleep.guardrail_distiller import GuardrailDistiller
from ple_coder.sleep.sleep_engine import SleepEngine, SleepReport
from ple_coder.sleep.trace import EpisodeTrace, ToolStep
from ple_coder.tree.schema import SkillTree

_REQ_LINE_RE = re.compile(r"^(exec|read_file|write_file|http)\s+(\{.*?\})\s*->\s*(.*)$")

_DISCIPLINE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "domains.civil": ("footing", "settlement", "compaction", "fill", "foundation", "site-model", "spillway", "shoring", "landscape", "frame-extension", "estimate"),
    "domains.structural": ("roof-deck", "diaphragm", "seismic", "wind", "eor-review", "beam", "shear"),
    "domains.mechanical": ("cooling", "flush", "heat-rejection", "mep-routing", "fire-", "les-mesh", "duct", "pipe"),
    "domains.electrical": ("cable", "conveyance", "device-takeoff", "division-26", "solar", "feeder", "backfeed", "permission-to-operate", "pre-application"),
}


@dataclass
class HarborTrialTelemetry:
    run_name: str
    task_id: str
    model: str
    score: float
    shaped_reward: float
    status: str
    seconds: int
    valid: bool
    parseable_rate: float | None
    register_recall: float | None
    register_precision: float | None
    objective_raw: float | None
    satisfied_count: int
    cited_count: int
    discipline_branch: str
    failure_tags: list[str] = field(default_factory=list)
    input_tokens: int = 0
    cache_tokens: int = 0
    output_tokens: int = 0


def _infer_discipline_branch(task_id: str) -> str:
    low = task_id.lower()
    for branch, kws in _DISCIPLINE_KEYWORDS.items():
        if any(kw in low for kw in kws):
            return branch
    return "domains"


def _parse_verifier_diagnostics(trial_dir: Path | None, score: float) -> dict[str, Any]:
    """Extract structured sub-metrics from verifier/grade.json, artifacts.json, paper_score.json, test-stdout.txt."""
    diag: dict[str, Any] = {
        "valid": score > 0.0,
        "parseable_rate": None,
        "register_recall": None,
        "register_precision": None,
        "objective_raw": None,
        "satisfied_count": 0,
        "cited_count": 0,
        "missed_provenance": False,
    }
    if trial_dir is None:
        return diag
    vdir = trial_dir / "verifier"
    if not vdir.is_dir():
        return diag

    # 1. test-stdout.txt
    ts_path = vdir / "test-stdout.txt"
    if ts_path.is_file():
        raw_ver = ts_path.read_text(encoding="utf-8", errors="replace").strip()
        if raw_ver:
            try:
                v_json = json.loads(raw_ver.splitlines()[-1])
                if "valid" in v_json:
                    diag["valid"] = float(v_json.get("valid") or 0.0) >= 1.0
            except Exception:
                pass

    # 2. grade.json
    g_path = vdir / "grade.json"
    if g_path.is_file():
        try:
            g = json.loads(g_path.read_text(encoding="utf-8"))
            if "valid" in g and g["valid"] is not None:
                diag["valid"] = float(g["valid"]) >= 1.0
            m = g.get("metrics") if isinstance(g.get("metrics"), dict) else {}
            if "valid" in m and m["valid"] is not None:
                diag["valid"] = float(m["valid"]) >= 1.0
            if "parseable_rate" in m and m["parseable_rate"] is not None:
                diag["parseable_rate"] = float(m["parseable_rate"])
            for rk in ("register_recall_hard", "register_recall_all"):
                if rk in m and m[rk] is not None:
                    diag["register_recall"] = float(m[rk])
                    break
            if "register_precision" in m and m["register_precision"] is not None:
                diag["register_precision"] = float(m["register_precision"])
            for ok_key in ("objective_raw", "mean_objective_prime", "mean_objective"):
                if ok_key in m and m[ok_key] is not None:
                    diag["objective_raw"] = max(float(diag["objective_raw"] or 0.0), float(m[ok_key]))
            # Rubric provenance check
            for gr in g.get("grades", []) if isinstance(g.get("grades"), list) else []:
                if not gr.get("passed"):
                    rsn = str(gr.get("reason") or "").lower()
                    if any(w in rsn for w in ("routed", "rfi", "revision", "stockpile", "borrow", "date")):
                        diag["missed_provenance"] = True
        except Exception:
            pass

    # 3. artifacts.json & paper_score.json (checks tasks)
    a_path = vdir / "artifacts.json"
    if a_path.is_file():
        try:
            art = json.loads(a_path.read_text(encoding="utf-8"))
            sat = art.get("satisfied") if isinstance(art.get("satisfied"), dict) else {}
            cit = art.get("cited") if isinstance(art.get("cited"), dict) else {}
            diag["satisfied_count"] = sum(1 for v in sat.values() if v)
            diag["cited_count"] = sum(1 for v in cit.values() if v)
            if cit:
                diag["register_recall"] = diag["cited_count"] / max(1, len(cit))
            obj = art.get("objective") if isinstance(art.get("objective"), dict) else {}
            if obj.get("O") is not None:
                diag["objective_raw"] = max(float(diag["objective_raw"] or 0.0), float(obj["O"]))
        except Exception:
            pass

    ps_path = vdir / "paper_score.json"
    if ps_path.is_file():
        try:
            ps = json.loads(ps_path.read_text(encoding="utf-8"))
            note = str(ps.get("note") or "")
            m_o = re.search(r"O'=([0-9.]+)", note)
            if m_o:
                diag["objective_raw"] = max(float(diag["objective_raw"] or 0.0), float(m_o.group(1)))
        except Exception:
            pass

    return diag


def parse_harbor_run_dir_with_telemetry(run_dir: Path) -> tuple[list[EpisodeTrace], list[HarborTrialTelemetry]]:
    """Parse a Harbor `eval/run.py` directory into both EpisodeTrace and rich HarborTrialTelemetry."""
    res_path = run_dir / "results.json"
    if not res_path.is_file():
        return [], []
    data = json.loads(res_path.read_text(encoding="utf-8"))
    model = str(data.get("model") or "unknown")
    traces: list[EpisodeTrace] = []
    telemetries: list[HarborTrialTelemetry] = []

    for task_entry in data.get("tasks", []):
        if task_entry.get("measured") is False and task_entry.get("seconds") is None:
            continue
        task_id = str(task_entry.get("id", "unknown"))
        score = float(task_entry.get("score") or 0.0)
        status = str(task_entry.get("status") or "unknown")
        seconds = int(task_entry.get("seconds") or 0)
        tok = task_entry.get("tokens") or {}
        in_tok = int(tok.get("input") or 0)
        cache_tok = int(tok.get("cache") or 0)
        out_tok = int(tok.get("output") or 0)
        trial_rel = str(task_entry.get("trial") or "")
        trial_dir = run_dir / trial_rel if trial_rel else None

        diag = _parse_verifier_diagnostics(trial_dir, score)
        valid_flag = bool(diag["valid"])
        r_frac = float(diag["register_recall"] or 0.0)
        o_raw = float(diag["objective_raw"] or 0.0)
        # Theorem 80 bounded shaped Sleep reward preserving near-miss signal
        shaped_reward = round(
            min(1.0, max(0.0, 0.70 * score + 0.30 * (0.40 * (1.0 if valid_flag else 0.0) + 0.30 * r_frac + 0.30 * o_raw))),
            6,
        )

        disc_branch = _infer_discipline_branch(task_id)
        tags: list[str] = []
        if (diag["satisfied_count"] > 0 and diag["cited_count"] == 0) or (
            diag["register_recall"] is not None and diag["register_recall"] < 0.20 and score < 0.1
        ):
            tags.append("REGISTER_CITATION_FORFEIT")
        if valid_flag and diag["parseable_rate"] is not None and diag["parseable_rate"] == 0.0:
            tags.append("SCHEMA_PARSEABILITY_COLLAPSE")
        if diag["missed_provenance"]:
            tags.append("CROSS_CHANNEL_PROVENANCE_GAP")
        if o_raw >= 0.50 and score < 0.10:
            tags.append("HARD_CONSTRAINT_CLIFF")
        if status == "ok" and score == 0.0 and out_tok < 6000 and not tags:
            tags.append("TURN_BUDGET_SYNTHESIS_CLIFF")
        if status != "ok":
            tags.append("QUOTA_OR_RUNTIME_EXIT")

        trace = EpisodeTrace(
            session=f"harbor-{run_dir.name}-{task_id}",
            task_id=task_id,
            instruction=f"Official PLE Harbor task: {task_id}",
            safety_gate_passed=bool(valid_flag and (score > 0.0 or shaped_reward >= 0.20)),
            economic_utility=max(score, shaped_reward),
        )
        # Theorem 80: Attribute trajectory across true traversed branches (root + shared + verify + discipline)
        trace.record_node("root", tokens_added=120)
        trace.record_node("shared", tokens_added=180)
        trace.record_node("verify", tokens_added=180)
        if disc_branch != "domains":
            trace.record_node("domains", tokens_added=140)
            trace.record_node(disc_branch, tokens_added=200)

        # Record synthetic diagnostic contract errors for structured failure-signature distillation
        if "REGISTER_CITATION_FORFEIT" in tags:
            trace.contract_errors += 1
            trace.steps.append(
                ToolStep(
                    step_idx=0,
                    action="leaf_run",
                    target="verify.register_completeness_checker",
                    ok=False,
                    contract_error=True,
                )
            )
        if "SCHEMA_PARSEABILITY_COLLAPSE" in tags:
            trace.contract_errors += 1
            trace.steps.append(
                ToolStep(
                    step_idx=0,
                    action="leaf_run",
                    target="shared.csv_schedule_auditor",
                    ok=False,
                    contract_error=True,
                )
            )

        log_path = trial_dir / "agent" / "ple-coder-v1.txt" if trial_dir else None
        if log_path and log_path.is_file():
            step_idx = len(trace.steps)
            for raw_line in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
                m = _REQ_LINE_RE.match(raw_line.strip())
                if not m:
                    continue
                step_idx += 1
                kind, payload_txt, resp_txt = m.group(1), m.group(2), m.group(3)
                ok = ("exit_code=0" in resp_txt) or ('"ok": true' in resp_txt) or (kind == "read_file" and "error:" not in resp_txt)
                contract_err = (
                    ("unmodified template copy rejected" in resp_txt)
                    or ("corrupt/" in resp_txt)
                    or ("0-byte stub" in resp_txt)
                    or ("template schema mismatch" in resp_txt)
                )
                action_map = {"exec": "run_command", "read_file": "read_file", "write_file": "write_file", "http": "mcp_call"}
                trace.steps.append(
                    ToolStep(
                        step_idx=step_idx,
                        action=action_map.get(kind, kind),
                        target=payload_txt[:120],
                        ok=ok,
                        contract_error=contract_err,
                    )
                )
                if contract_err:
                    trace.contract_errors += 1

        traces.append(trace)
        telemetries.append(
            HarborTrialTelemetry(
                run_name=run_dir.name,
                task_id=task_id,
                model=model,
                score=score,
                shaped_reward=shaped_reward,
                status=status,
                seconds=seconds,
                valid=valid_flag,
                parseable_rate=diag["parseable_rate"],
                register_recall=diag["register_recall"],
                register_precision=diag["register_precision"],
                objective_raw=diag["objective_raw"],
                satisfied_count=int(diag["satisfied_count"]),
                cited_count=int(diag["cited_count"]),
                discipline_branch=disc_branch,
                failure_tags=tags,
                input_tokens=in_tok,
                cache_tokens=cache_tok,
                output_tokens=out_tok,
            )
        )
    return traces, telemetries


def parse_harbor_run_dir(run_dir: Path) -> list[EpisodeTrace]:
    """Parse a single Harbor `eval/run.py` output folder into EpisodeTrace objects."""
    traces, _ = parse_harbor_run_dir_with_telemetry(run_dir)
    return traces


def mine_harbor_runs_and_sleep(
    tree: SkillTree,
    runs_root: Path,
    complexity_scale: float = 1e-4,
) -> tuple[SkillTree, SleepReport, list[EpisodeTrace]]:
    """Scan all Harbor run directories under `runs_root`, parse traces, and run Sleep distillation."""
    all_traces: list[EpisodeTrace] = []
    if runs_root.is_dir():
        for child in sorted(runs_root.iterdir()):
            if child.is_dir():
                all_traces.extend(parse_harbor_run_dir(child))
    engine = SleepEngine(complexity_scale=complexity_scale)
    distiller = GuardrailDistiller(max_lesson_tokens_per_node=80)
    evolved, report = engine.run_sleep_cycle(
        tree,
        all_traces,
        run_coherence_split=False,
        distill_guardrails=True,
        guardrail_distiller=distiller,
    )
    return evolved, report, all_traces


def mine_harbor_runs_with_analytics(
    tree: SkillTree,
    runs_root: Path,
    complexity_scale: float = 1e-4,
) -> tuple[SkillTree, SleepReport, list[EpisodeTrace], dict[str, Any]]:
    """Theorem 80: Full Empirical-Bayes offline Sleep training + structured multi-axis failure analytics."""
    all_traces: list[EpisodeTrace] = []
    all_tel: list[HarborTrialTelemetry] = []
    if runs_root.is_dir():
        for child in sorted(runs_root.iterdir()):
            if child.is_dir():
                tr, tel = parse_harbor_run_dir_with_telemetry(child)
                all_traces.extend(tr)
                all_tel.extend(tel)

    engine = SleepEngine(complexity_scale=complexity_scale)
    distiller = GuardrailDistiller(max_lesson_tokens_per_node=80)
    evolved, report = engine.run_sleep_cycle(
        tree,
        all_traces,
        run_coherence_split=False,
        distill_guardrails=True,
        guardrail_distiller=distiller,
    )

    tag_counts: dict[str, int] = {}
    branch_stats: dict[str, dict[str, Any]] = {}
    for t in all_tel:
        for tg in t.failure_tags:
            tag_counts[tg] = tag_counts.get(tg, 0) + 1
        bs = branch_stats.setdefault(t.discipline_branch, {"trials": 0, "ok": 0, "pos_score": 0, "mean_score": 0.0, "mean_shaped": 0.0, "max_score": 0.0})
        bs["trials"] += 1
        bs["ok"] += 1 if t.status == "ok" else 0
        bs["pos_score"] += 1 if t.score > 0.0 else 0
        bs["mean_score"] += t.score
        bs["mean_shaped"] += t.shaped_reward
        bs["max_score"] = max(bs["max_score"], t.score)

    for b, bs in branch_stats.items():
        n = max(1, bs["trials"])
        bs["mean_score"] = round(bs["mean_score"] / n, 4)
        bs["mean_shaped"] = round(bs["mean_shaped"] / n, 4)
        # Empirical-Bayes posterior mean (Theorem 80, Beta(1, 1) prior -> strength nu_0 = 2.0)
        bs["eb_posterior_mean"] = round((1.0 + bs["mean_shaped"] * n) / (2.0 + n), 4)

    analytics = {
        "total_trials": len(all_tel),
        "unique_tasks": sorted({t.task_id for t in all_tel}),
        "failure_tag_counts": dict(sorted(tag_counts.items(), key=lambda kv: (-kv[1], kv[0]))),
        "discipline_branch_stats": branch_stats,
        "sleep_distilled_guardrails": sum(len(node.guardrail_lessons) for node in evolved.nodes.values()),
        "evolved_node_visits": {
            nid: {"visits": node.stats.visits, "mean_reward": round(node.stats.mean_reward, 4), "guardrails": len(node.guardrail_lessons)}
            for nid, node in evolved.nodes.items()
            if node.stats.visits > 0 or node.guardrail_lessons
        },
    }
    return evolved, report, all_traces, analytics
