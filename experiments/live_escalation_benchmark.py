"""Live 12-Task, 6-Domain Multi-Model Escalation Benchmark for PLE-Coder (Theorem 20).

Executes 2 real-standards engineering tasks per domain (12 tasks total across Structural/AISC,
Electrical/NEC, Mechanical/ASHRAE+DXF, Civil/ASCE-Manning, OOD Geotechnical/Terzaghi, and
OOD Thermal Envelope):
  1. Tier 1 (fast/cheap): `gemini-3.1-flash-lite` runs all 12 tasks.
  2. Sleep Phase: `SleepEngine` + `GuardrailDistiller` backpropagates credit, mines OOD
     crystallized abstractions & leaf chains, and distills budgeted guardrails from failures.
  3. Tier 2 (strong): `gemini-3.5-flash` (with the evolved tree!) runs ONLY on tasks where
     the deterministic verifier detected S_x = 0.
  4. Saves PLE-compliant run artifacts into `artifacts/live_escalation_report.json` and
     `artifacts/evolved_tree.json`.

Usage:
    py experiments/live_escalation_benchmark.py
    py experiments/live_escalation_benchmark.py --per-domain 2 --tier1 gemini-3.1-flash-lite --tier2 gemini-3.5-flash
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiments.engineering_corpus import build_engineering_corpus
from ple_coder.harness.llm_client import FallbackLLMClient, build_llm_client_from_env, get_env_var
from ple_coder.harness.runner import DevSuiteRunner, EngineeringTaskSpec, EscalatingDevSuiteRunner, SuiteRunReport
from ple_coder.sleep.guardrail_distiller import GuardrailDistiller
from ple_coder.sleep.sleep_engine import SleepEngine, SleepReport
from ple_coder.tree.registry import SkillTreeRegistry
from ple_coder.tree.schema import SkillTree

TREE_PATH = REPO_ROOT / "ple_coder" / "leaves" / "tree.json"
ARTIFACTS_DIR = REPO_ROOT / "artifacts"


def select_balanced_tasks(all_tasks: list[EngineeringTaskSpec], per_domain: int = 2) -> list[EngineeringTaskSpec]:
    buckets: dict[str, list[EngineeringTaskSpec]] = {}
    for t in all_tasks:
        lst = buckets.setdefault(t.discipline, [])
        if len(lst) < per_domain:
            lst.append(t)
    ordered: list[EngineeringTaskSpec] = []
    for dom in ("structural", "electrical", "mechanical", "civil", "geotechnical", "thermal"):
        ordered.extend(buckets.get(dom, []))
    return ordered


def run_live_escalation(
    per_domain: int = 2,
    tier1_model: str = "gemini-3.1-flash-lite",
    tier2_model: str = "gemini-3-flash-preview",
    tier2_fallbacks: list[str] | None = None,
    max_steps_tier1: int = 16,
    max_steps_tier2: int = 18,
    save_artifacts: bool = True,
) -> dict[str, Any]:
    if not (get_env_var("GEMINI_API_KEY") or get_env_var("GOOGLE_API_KEY")):
        raise SystemExit("GEMINI_API_KEY is required to run the live multi-model escalation benchmark.")

    t1_shared_client = build_llm_client_from_env(model_override=tier1_model)
    if hasattr(t1_shared_client, "min_request_interval_sec"):
        t1_shared_client.min_request_interval_sec = 3.5

    t2_chain_names = [tier2_model] + [m for m in (tier2_fallbacks or []) if m and m != tier2_model]
    t2_clients = []
    for m in t2_chain_names:
        c = build_llm_client_from_env(model_override=m)
        if hasattr(c, "min_request_interval_sec"):
            c.min_request_interval_sec = 4.0
        if hasattr(c, "thinking_level") and m.startswith("gemma-4"):
            c.thinking_level = "MINIMAL"
        t2_clients.append(c)
    t2_fallback_client = FallbackLLMClient(t2_clients, verbose=True)

    t_start = time.perf_counter()
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        bundle = build_engineering_corpus(tmp_path / "tier1")
        selected = select_balanced_tasks(bundle.tasks, per_domain=per_domain)

        reg = SkillTreeRegistry.from_file(TREE_PATH)
        runner = EscalatingDevSuiteRunner(
            registry=reg,
            tier1_llm_factory=lambda _s: t1_shared_client,
            tier2_llm_factory=lambda _s: t2_fallback_client,
            tier1_model_name=tier1_model,
            tier2_model_name=tier2_model,
            tier1_relative_cost=1.0,
            tier2_relative_cost=10.0,
            sleep_engine=SleepEngine(complexity_scale=1e-4),
            guardrail_distiller=GuardrailDistiller(max_lesson_tokens_per_node=80),
            max_steps_tier1=max_steps_tier1,
            max_steps_tier2=max_steps_tier2,
            verbose=True,
        )

        def build_fresh_retry(failed_ids: list[str]) -> list[EngineeringTaskSpec]:
            b2 = build_engineering_corpus(tmp_path / "tier2")
            return [t for t in b2.tasks if t.task_id in failed_ids]

        def save_tier1_checkpoint(t1_rep: SuiteRunReport, evolved: SkillTree, s_rep: SleepReport) -> None:
            if not save_artifacts:
                return
            ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
            ckpt = {
                "tier1_model": tier1_model,
                "tier1_safety_pass_rate": round(t1_rep.safety_pass_rate, 4),
                "tier1_mean_reward": round(t1_rep.mean_reward, 4),
                "sleep_guardrails_injected": (
                    s_rep.guardrail_result.total_injected if s_rep.guardrail_result else 0
                ),
                "tier1_per_task": [
                    {
                        "task_id": o.task_id,
                        "discipline": o.discipline,
                        "steps": len(o.trace.steps),
                        "safe": o.safety_gate_passed,
                        "reward": round(o.reward, 4),
                        "leaves": o.invoked_leaves,
                    }
                    for o in t1_rep.outcomes
                ],
            }
            (ARTIFACTS_DIR / "tier1_checkpoint.json").write_text(
                json.dumps(ckpt, indent=2), encoding="utf-8"
            )
            SkillTreeRegistry(evolved).save(ARTIFACTS_DIR / "evolved_tree.json")

        rep = runner.run(
            selected,
            fresh_task_builder=build_fresh_retry,
            on_tier1_complete=save_tier1_checkpoint,
        )

    elapsed = time.perf_counter() - t_start
    summary: dict[str, Any] = {
        "tier1_model": rep.tier1_model,
        "tier2_model": rep.tier2_model,
        "tier2_models_used": list(t2_fallback_client.models_used),
        "total_tasks": rep.total_tasks,
        "elapsed_sec": round(elapsed, 2),
        "tier1_safety_pass_rate": round(rep.tier1_safety_pass_rate, 4),
        "tier1_mean_reward": round(rep.tier1_mean_reward, 4),
        "escalated_task_ids": rep.escalated_task_ids,
        "escalation_rate": round(rep.escalation_rate, 4),
        "final_safety_pass_rate": round(rep.final_safety_pass_rate, 4),
        "final_mean_reward": round(rep.final_mean_reward, 4),
        "reward_lift_from_escalation": round(rep.final_mean_reward - rep.tier1_mean_reward, 4),
        "estimated_cost_savings_vs_tier2_pct": round(rep.estimated_cost_savings_vs_tier2_pct, 2),
        "final_by_discipline": {k: round(v, 4) for k, v in rep.final_by_discipline.items()},
        "sleep_guardrails_injected": rep.sleep_guardrails_injected,
        "sleep_ood_abstractions_mined": [
            {
                "name": c.function_name,
                "occurrences": c.occurrences,
                "passes_m_star": c.passes_m_star,
                "delta_dl_bits": round(c.estimated_delta_dl_bits, 1),
            }
            for c in rep.sleep_report.abstraction_candidates
        ],
        "sleep_top_chains": [
            {"chain": list(c.chain), "occurrences": c.occurrences}
            for c in rep.sleep_report.chain_candidates[:5]
        ],
        "tier1_per_task": [
            {
                "task_id": o.task_id,
                "discipline": o.discipline,
                "steps": len(o.trace.steps),
                "safe": o.safety_gate_passed,
                "reward": round(o.reward, 4),
                "leaves": o.invoked_leaves,
                "contract_errors": o.trace.contract_errors,
            }
            for o in rep.tier1_outcomes
        ],
        "tier2_per_task": [
            {
                "task_id": o.task_id,
                "discipline": o.discipline,
                "steps": len(o.trace.steps),
                "safe": o.safety_gate_passed,
                "reward": round(o.reward, 4),
                "leaves": o.invoked_leaves,
                "contract_errors": o.trace.contract_errors,
            }
            for o in rep.tier2_outcomes
        ],
    }

    if save_artifacts:
        ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
        (ARTIFACTS_DIR / "live_escalation_report.json").write_text(
            json.dumps(summary, indent=2), encoding="utf-8"
        )
        SkillTreeRegistry(rep.evolved_tree).save(ARTIFACTS_DIR / "evolved_tree.json")

    return summary


def resume_tier2_from_checkpoint(
    checkpoint_path: Path,
    evolved_tree_path: Path,
    per_domain: int = 2,
    tier2_model: str = "gemma-4-26b-a4b-it",
    tier2_fallbacks: list[str] | None = None,
    max_steps_tier2: int = 18,
    save_artifacts: bool = True,
) -> dict[str, Any]:
    """Resume Tier-2 escalation directly from a saved Tier-1 checkpoint + evolved tree."""
    ckpt = json.loads(checkpoint_path.read_text(encoding="utf-8"))
    t1_per_task: list[dict[str, Any]] = ckpt["tier1_per_task"]
    failed_ids = [t["task_id"] for t in t1_per_task if not t["safe"]]
    tier1_model = ckpt["tier1_model"]

    t2_chain_names = [tier2_model] + [m for m in (tier2_fallbacks or []) if m and m != tier2_model]
    t2_clients = []
    for m in t2_chain_names:
        c = build_llm_client_from_env(model_override=m)
        if hasattr(c, "min_request_interval_sec"):
            c.min_request_interval_sec = 4.0
        if hasattr(c, "thinking_level") and m.startswith("gemma-4"):
            c.thinking_level = "MINIMAL"
        t2_clients.append(c)
    t2_fallback_client = FallbackLLMClient(t2_clients, verbose=True)

    t_start = time.perf_counter()
    evolved_reg = SkillTreeRegistry.from_file(evolved_tree_path)
    t2_outcomes_data: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory() as tmp:
        b2 = build_engineering_corpus(Path(tmp) / "tier2")
        retry_tasks = [t for t in select_balanced_tasks(b2.tasks, per_domain=per_domain) if t.task_id in failed_ids]
        print(
            f"  [RESUME TIER 2 -> {tier2_model}] Running {len(retry_tasks)}/{len(t1_per_task)} "
            f"escalated tasks with {ckpt.get('sleep_guardrails_injected', 0)} distilled guardrail(s): {failed_ids}",
            flush=True,
        )
        t2_runner = DevSuiteRunner(
            registry=evolved_reg,
            llm_factory=lambda _s: t2_fallback_client,
            sleep_engine=SleepEngine(complexity_scale=1e-4),
            max_steps=max_steps_tier2,
        )
        t2_runner.verbose = True
        t2_report = t2_runner.run_suite(retry_tasks)
        for o in t2_report.outcomes:
            t2_outcomes_data.append(
                {
                    "task_id": o.task_id,
                    "discipline": o.discipline,
                    "steps": len(o.trace.steps),
                    "safe": o.safety_gate_passed,
                    "reward": round(o.reward, 4),
                    "leaves": o.invoked_leaves,
                    "contract_errors": o.trace.contract_errors,
                }
            )
        final_tree = t2_report.evolved_tree

    final_map = {t["task_id"]: dict(t) for t in t1_per_task}
    for o2 in t2_outcomes_data:
        if o2["reward"] >= final_map[o2["task_id"]]["reward"]:
            final_map[o2["task_id"]] = o2

    n = max(1, len(t1_per_task))
    finals = [final_map[t["task_id"]] for t in t1_per_task]
    final_safe = sum(1.0 for x in finals if x["safe"]) / n
    final_reward = sum(x["reward"] for x in finals) / n
    t1_safe = float(ckpt["tier1_safety_pass_rate"])
    t1_reward = float(ckpt["tier1_mean_reward"])
    esc_rate = len(failed_ids) / n
    portfolio_cost = n * 1.0 + len(failed_ids) * 10.0
    savings_pct = 100.0 * (n * 10.0 - portfolio_cost) / max(1e-9, n * 10.0)

    by_disc: dict[str, list[float]] = {}
    for x in finals:
        by_disc.setdefault(x["discipline"], []).append(x["reward"])
    disc_means = {k: round(sum(v) / len(v), 4) for k, v in sorted(by_disc.items())}

    summary: dict[str, Any] = {
        "tier1_model": tier1_model,
        "tier2_model": tier2_model,
        "tier2_models_used": list(t2_fallback_client.models_used),
        "resumed_from_checkpoint": str(checkpoint_path),
        "total_tasks": n,
        "tier2_elapsed_sec": round(time.perf_counter() - t_start, 2),
        "tier1_safety_pass_rate": round(t1_safe, 4),
        "tier1_mean_reward": round(t1_reward, 4),
        "escalated_task_ids": failed_ids,
        "escalation_rate": round(esc_rate, 4),
        "final_safety_pass_rate": round(final_safe, 4),
        "final_mean_reward": round(final_reward, 4),
        "reward_lift_from_escalation": round(final_reward - t1_reward, 4),
        "estimated_cost_savings_vs_tier2_pct": round(savings_pct, 2),
        "final_by_discipline": disc_means,
        "sleep_guardrails_injected": int(ckpt.get("sleep_guardrails_injected", 0)),
        "tier1_per_task": t1_per_task,
        "tier2_per_task": t2_outcomes_data,
    }
    if save_artifacts:
        ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
        (ARTIFACTS_DIR / "live_escalation_report.json").write_text(
            json.dumps(summary, indent=2), encoding="utf-8"
        )
        SkillTreeRegistry(final_tree).save(ARTIFACTS_DIR / "evolved_tree.json")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Live 12-Task Multi-Model Escalation Benchmark")
    parser.add_argument("--per-domain", type=int, default=2, help="Tasks per each of the 6 domains (default 2 -> 12 tasks)")
    parser.add_argument("--tier1", type=str, default="gemini-3.1-flash-lite")
    parser.add_argument("--tier2", type=str, default="gemini-3-flash-preview")
    parser.add_argument(
        "--tier2-fallbacks",
        type=str,
        default="gemma-4-26b-a4b-it,gemini-3.1-flash-lite",
        help="Comma-separated Tier-2 fallback models if primary hits daily quota",
    )
    parser.add_argument("--resume-tier1", type=str, default="", help="Path to tier1_checkpoint.json to resume Tier 2 only")
    parser.add_argument("--max-steps-t1", type=int, default=16)
    parser.add_argument("--max-steps-t2", type=int, default=18)
    args = parser.parse_args()
    fallbacks = [m.strip() for m in args.tier2_fallbacks.split(",") if m.strip()]

    print("=" * 76)
    print(f"PLE-Coder Live Multi-Model Escalation Benchmark ({args.per_domain * 6} tasks, 6 domains)")
    print(f"  Tier 1 (Fast):   {args.tier1}")
    print(f"  Tier 2 (Strong): {args.tier2} (fallbacks: {fallbacks}; escalated ONLY on S_x = 0)")
    print("=" * 76, flush=True)

    if args.resume_tier1:
        summary = resume_tier2_from_checkpoint(
            checkpoint_path=Path(args.resume_tier1),
            evolved_tree_path=ARTIFACTS_DIR / "evolved_tree.json",
            per_domain=args.per_domain,
            tier2_model=args.tier2,
            tier2_fallbacks=fallbacks,
            max_steps_tier2=args.max_steps_t2,
            save_artifacts=True,
        )
    else:
        summary = run_live_escalation(
            per_domain=args.per_domain,
            tier1_model=args.tier1,
            tier2_model=args.tier2,
            tier2_fallbacks=fallbacks,
            max_steps_tier1=args.max_steps_t1,
            max_steps_tier2=args.max_steps_t2,
            save_artifacts=True,
        )
    print("\n" + json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
