"""Iteration 7 Empirical Validation for Theorems 21-23 (Predictions P22-P24).

Validates:
- P22 (Theorem 21): Binary PDF/XLSX context-token savings (>= 60%) and optimal two-container dispatch.
- P23 (Theorem 22): 20,000-trial Monte Carlo stopping-time survival matches exact NegBin formula within +-1.5%.
- P24 (Theorem 23): Multi-deliverable checklist gating strictly lifts expected score and full-coverage probability.
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ple_coder.sleep.theory_metrics import (
    binary_modality_token_savings,
    deliverable_coverage_lift,
    optimal_gate_budget,
    premature_stop_survival_prob,
    should_dispatch_to_task_container,
)


def run_validation(seed: int = 202607) -> dict[str, object]:
    rng = random.Random(seed)

    # P22: Theorem 21 — real wind-diaphragm-shear PDF (16,488 B -> ~3,200 B text) & XLSX (6,108 B -> ~900 B rows)
    pdf_sav = binary_modality_token_savings(raw_bytes=16_488, struct_bytes=3_200, recovery_turns=2)
    xlsx_sav = binary_modality_token_savings(raw_bytes=6_108, struct_bytes=900, recovery_turns=1)
    dispatch_pdf = should_dispatch_to_task_container(raw_bytes=16_488, struct_bytes=3_200)
    dispatch_tiny = should_dispatch_to_task_container(raw_bytes=120, struct_bytes=100)
    p22_ok = (
        pdf_sav["pct_reduction"] >= 60.0
        and xlsx_sav["pct_reduction"] >= 60.0
        and dispatch_pdf is True
        and dispatch_tiny is False
    )

    # P23: Theorem 22 — 20,000 Monte Carlo episodes (L=12, q=0.15) across G in {0, 2, 3, 5}
    work_steps = 12
    stop_prob = 0.15
    n_trials = 20_000
    mc_results: dict[int, dict[str, float]] = {}
    max_abs_err = 0.0
    for g in (0, 2, 3, 5):
        analytic = premature_stop_survival_prob(work_steps, stop_prob, g)
        completed = 0
        for _ in range(n_trials):
            done_steps = 0
            blocks_used = 0
            while done_steps < work_steps:
                if rng.random() < stop_prob:
                    if blocks_used < g:
                        blocks_used += 1
                    else:
                        break
                else:
                    done_steps += 1
            if done_steps == work_steps:
                completed += 1
        emp = completed / n_trials
        err = abs(emp - analytic)
        max_abs_err = max(max_abs_err, err)
        mc_results[g] = {"analytic": round(analytic, 4), "empirical": round(emp, 4), "abs_err": round(err, 4)}

    g_star = optimal_gate_budget(work_steps, stop_prob, max_steps=80)
    p23_ok = (
        max_abs_err <= 0.015
        and mc_results[0]["empirical"] < 0.20
        and mc_results[5]["empirical"] >= 0.94
        and g_star >= 5
    )

    # P24: Theorem 23 — 4-deliverable engineering package checklist lift
    cov = deliverable_coverage_lift(
        weights=[0.30, 0.30, 0.20, 0.20],
        omit_probs=[0.25, 0.35, 0.40, 0.50],
        pass_given_written=[0.85, 0.80, 0.90, 0.85],
        recovery_alpha=0.90,
    )
    p24_ok = (
        cov["expected_score_lift"] > 0.25
        and cov["full_coverage_after"] > 4.0 * cov["full_coverage_before"]
    )

    return {
        "P22_binary_modality_and_dispatch": {
            "passed": p22_ok,
            "pdf_pct_reduction": round(pdf_sav["pct_reduction"], 2),
            "xlsx_pct_reduction": round(xlsx_sav["pct_reduction"], 2),
            "dispatch_pdf_to_task_container": dispatch_pdf,
            "dispatch_tiny_120B_to_task_container": dispatch_tiny,
        },
        "P23_premature_stop_gate_survival": {
            "passed": p23_ok,
            "work_steps": work_steps,
            "stop_prob": stop_prob,
            "optimal_gate_budget_G_star": g_star,
            "max_abs_err_vs_theory": round(max_abs_err, 4),
            "by_gate_budget": mc_results,
        },
        "P24_deliverable_checklist_lift": {
            "passed": p24_ok,
            **{k: round(v, 4) for k, v in cov.items()},
        },
    }


if __name__ == "__main__":
    summary = run_validation()
    print(json.dumps(summary, indent=2))
    if not all(v["passed"] for v in summary.values()):
        sys.exit(1)
