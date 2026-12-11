"""Closed-Loop Official PLE Harbor Wake -> Sleep Trace Miner (Theorem 39).

Ingests real Harbor `runs/*` directories (`results.json` + `agent/ple-coder-v1.txt` +
`verifier/test-stdout.txt`), converts them into canonical `EpisodeTrace` records, and runs
`SleepEngine` + `GuardrailDistiller` to evolve the Skill Tree directly from real PLE trials.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from ple_coder.sleep.guardrail_distiller import GuardrailDistiller
from ple_coder.sleep.sleep_engine import SleepEngine, SleepReport
from ple_coder.sleep.trace import EpisodeTrace, ToolStep
from ple_coder.tree.schema import SkillTree

_REQ_LINE_RE = re.compile(r"^(exec|read_file|write_file|http)\s+(\{.*?\})\s*->\s*(.*)$")


def parse_harbor_run_dir(run_dir: Path) -> list[EpisodeTrace]:
    """Parse a single Harbor `eval/run.py` output folder into EpisodeTrace objects."""
    res_path = run_dir / "results.json"
    if not res_path.is_file():
        return []
    data = json.loads(res_path.read_text(encoding="utf-8"))
    traces: list[EpisodeTrace] = []
    for task_entry in data.get("tasks", []):
        task_id = str(task_entry.get("id", "unknown"))
        score = float(task_entry.get("score") or 0.0)
        trial_rel = str(task_entry.get("trial") or "")
        trial_dir = run_dir / trial_rel if trial_rel else None

        valid_flag = False
        if trial_dir and (trial_dir / "verifier" / "test-stdout.txt").is_file():
            raw_ver = (trial_dir / "verifier" / "test-stdout.txt").read_text(encoding="utf-8", errors="replace").strip()
            try:
                v_json = json.loads(raw_ver.splitlines()[-1])
                valid_flag = float(v_json.get("valid") or 0.0) >= 1.0
            except Exception:
                valid_flag = score > 0.0
        else:
            valid_flag = score > 0.0

        trace = EpisodeTrace(
            session=f"harbor-{run_dir.name}-{task_id}",
            task_id=task_id,
            instruction=f"Official PLE Harbor task: {task_id}",
            safety_gate_passed=bool(valid_flag and score > 0.0),
            economic_utility=score,
        )
        trace.record_node("root", tokens_added=120)

        log_path = trial_dir / "agent" / "ple-coder-v1.txt" if trial_dir else None
        if log_path and log_path.is_file():
            step_idx = 0
            for raw_line in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
                m = _REQ_LINE_RE.match(raw_line.strip())
                if not m:
                    continue
                step_idx += 1
                kind, payload_txt, resp_txt = m.group(1), m.group(2), m.group(3)
                ok = ("exit_code=0" in resp_txt) or ('"ok": true' in resp_txt) or (kind == "read_file" and "error:" not in resp_txt)
                contract_err = ("unmodified template copy rejected" in resp_txt) or ("corrupt/" in resp_txt) or ("0-byte stub" in resp_txt)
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
