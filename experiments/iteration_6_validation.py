"""Iteration 6 Empirical Validation Suite for PLE-Coder.

Empirically tests Predictions P19, P20, and P21 derived from Theorems 18, 19, and 20 in
`theory/iteration_6_economic_descent_and_disambiguation.md`.

Run directly via:
    py experiments/iteration_6_validation.py
"""

from __future__ import annotations

import csv
import random
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ple_coder.leaves.structural.beam_bending import run as run_beam
from ple_coder.leaves.verify.catalog_pareto_optimizer import (
    binary_search_catalog,
    short_circuit_catalog_search,
)
from ple_coder.sleep.guardrail_distiller import GuardrailDistiller
from ple_coder.sleep.theory_metrics import (
    evaluate_escalation_portfolio,
    hallucination_blind_overhead,
    hallucination_disambig_overhead,
    monotone_binary_search_queries,
)
from ple_coder.sleep.trace import EpisodeTrace, ToolStep
from ple_coder.tree.registry import SkillTreeRegistry

TREE_PATH = REPO_ROOT / "ple_coder" / "leaves" / "tree.json"
STANDARDS_DIR = REPO_ROOT / "data" / "engineering_standards"


# ---------------------------------------------------------------------------
# Experiment 6A: Theorem 18 / P19 — Non-Monotone Real AISC Catalog Optimality
# ---------------------------------------------------------------------------

def run_experiment_6a_non_monotone_aisc_catalog() -> dict[str, object]:
    """Demonstrate Theorem 18.2 on REAL AISC W-shapes: binary search misses W21x62, short-circuit hits 1.000."""
    with (STANDARDS_DIR / "aisc_w_shapes.csv").open("r", encoding="utf-8") as fh:
        aisc_rows = list(csv.DictReader(fh))

    # Deflection-governed 30 ft span, 2.0 kip/ft uniform load, L/360, A36 (24 ksi):
    # W21x62 (62 lb/ft, Ix=1330) PASSES while heavier W12x65 (65 lb/ft, Ix=533) FAILS!
    span_m = 30.0 * 0.3048
    w_nm = 2.0 * (4448.2216152605 / 0.3048)
    allow_pa = 24.0 * 6_894_757.293168

    def is_safe_aisc(row: dict[str, str]) -> bool:
        out = run_beam(
            {
                "span_m": span_m,
                "uniform_load_n_per_m": w_nm,
                "section_modulus_m3": float(row["sx_in3"]) * (0.0254 ** 3),
                "moment_of_inertia_m4": float(row["ix_in4"]) * (0.0254 ** 4),
                "youngs_modulus_pa": 200e9,
                "allowable_stress_pa": allow_pa,
                "deflection_limit_ratio": 360.0,
            }
        )
        return bool(out["all_checks_passed"])

    # On real AISC shapes W16x36..W24x104 (11 shapes), midpoint index 5 is W12x65 (Ix=533 -> FAILS),
    # causing binary search to discard the lighter, stiffer W21x62 (index 4, Ix=1330 -> PASSES)!
    subset = aisc_rows[2:]
    sc_opt, sc_evals = short_circuit_catalog_search(
        subset, cost_fn=lambda r: float(r["weight_lb_ft"]), safety_fn=is_safe_aisc
    )
    bs_opt, bs_evals = binary_search_catalog(
        subset, cost_fn=lambda r: float(r["weight_lb_ft"]), safety_fn=is_safe_aisc
    )

    assert sc_opt is not None and bs_opt is not None
    sc_wt = float(sc_opt["weight_lb_ft"])
    bs_wt = float(bs_opt["weight_lb_ft"])

    # Also invoke the real verify.catalog_pareto_optimizer leaf end-to-end
    reg = SkillTreeRegistry.from_file(TREE_PATH)
    leaf_res = reg.run_leaf(
        "verify.catalog_pareto_optimizer",
        {
            "candidates": [
                {
                    "label": r["designation"],
                    "cost": float(r["weight_lb_ft"]),
                    "safe": is_safe_aisc(r),
                }
                for r in aisc_rows
            ]
        },
    )
    assert leaf_res.ok and leaf_res.output is not None

    return {
        "short_circuit_choice": sc_opt["designation"],
        "short_circuit_weight_lb_ft": sc_wt,
        "short_circuit_evals": sc_evals,
        "binary_search_choice": bs_opt["designation"],
        "binary_search_weight_lb_ft": bs_wt,
        "binary_search_evals": bs_evals,
        "binary_search_utility": sc_wt / bs_wt,
        "short_circuit_utility": 1.0,
        "leaf_optimal_label": leaf_res.output["optimal_label"],
        "leaf_candidates_checked": leaf_res.output["candidates_checked"],
        "monotone_bs_bound": monotone_binary_search_queries(len(aisc_rows)),
    }


# ---------------------------------------------------------------------------
# Experiment 6B: Theorem 19 / P20 — Top-3 Disambiguation & Zero Root Pollution
# ---------------------------------------------------------------------------

def run_experiment_6b_disambiguation_and_zero_pollution() -> dict[str, float]:
    reg = SkillTreeRegistry.from_file(TREE_PATH)
    hallucinated_queries = [
        ("hvac_duct_calc", "domains.mechanical.duct_pressure_drop"),
        ("beam_calc", "domains.structural.beam_bending"),
        ("pipe_manning", "domains.civil.manning_pipe_flow"),
        ("csv_audit", "shared.csv_schedule_auditor"),
        ("cad_clash_check", "shared.dxf_geometry_inspector"),
        ("nec_vdrop", "domains.electrical.voltage_drop"),
    ]

    hits = 0
    traces = []
    for idx, (guessed, expected_real) in enumerate(hallucinated_queries):
        res = reg.run_leaf(guessed, {})
        assert not res.ok and res.contract_error
        if expected_real in res.suggested_leaves:
            hits += 1
        tr = EpisodeTrace(session=f"hal-{idx}", task_id=f"hal-{idx}", instruction="Test hallucination")
        tr.steps.append(ToolStep(1, "leaf_run", target=guessed, ok=False, contract_error=True))
        tr.record_leaf(guessed, contract_error=True)
        tr.invoked_leaves.append("verify.safety_gate_checker")
        tr.safety_gate_passed = False
        traces.append(tr)

    q_hit_3 = hits / len(hallucinated_queries)
    distiller = GuardrailDistiller(max_lesson_tokens_per_node=80)
    evolved, _ = distiller.distill_and_inject(reg.tree, traces)
    root_lessons = evolved.get("root").guardrail_lessons
    bogus_mentions = sum(
        1 for l in root_lessons if any(g in l for g, _ in hallucinated_queries)
    )

    blind_oh = hallucination_blind_overhead(p_hal=0.25, d_rem=2.0)
    disambig_oh = hallucination_disambig_overhead(p_hal=0.25, d_rem=2.0, q_hit_k=q_hit_3)

    return {
        "top3_disambiguation_recall": q_hit_3,
        "root_lesson_count": float(len(root_lessons)),
        "bogus_leaf_name_pollution_count": float(bogus_mentions),
        "blind_recovery_overhead_steps": blind_oh,
        "disambig_recovery_overhead_steps": disambig_oh,
        "step_overhead_reduction_ratio": blind_oh / max(1e-9, disambig_oh),
    }


# ---------------------------------------------------------------------------
# Experiment 6C: Theorem 20 / P21a — Safety-Gated Escalation Portfolio
# ---------------------------------------------------------------------------

def run_experiment_6c_escalation_portfolio(n_trials: int = 20_000) -> dict[str, float]:
    # Calibrated directly to live gemini-3.1-flash-lite Round 0 pass rate (5/6 = 0.8333)
    p1, u1, c1 = 5.0 / 6.0, 0.94, 1.0
    p2, u2, c2 = 0.94, 0.97, 10.0
    analytic = evaluate_escalation_portfolio(p1, u1, c1, p2, u2, c2, det_recall=1.0)

    rng = random.Random(202606)
    safe_hits = 0
    total_reward = 0.0
    total_cost = 0.0
    for _ in range(n_trials):
        total_cost += c1
        if rng.random() < p1:
            safe_hits += 1
            total_reward += u1
        else:
            # Deterministic safety gate detects S_x=0 -> escalate to M2
            total_cost += c2
            if rng.random() < p2:
                safe_hits += 1
                total_reward += u2

    emp_safety = safe_hits / n_trials
    emp_reward = total_reward / n_trials
    emp_cost = total_cost / n_trials
    return {
        "analytic_safety_pass": analytic.expected_safety_pass_rate,
        "empirical_safety_pass": emp_safety,
        "analytic_reward": analytic.expected_reward,
        "empirical_reward": emp_reward,
        "analytic_cost": analytic.expected_cost,
        "empirical_cost": emp_cost,
        "cost_savings_vs_strong_pct": 100.0 * (c2 - emp_cost) / c2,
    }


def main() -> None:
    print("=" * 72)
    print("PLE-Coder Iteration 6 — Economic Descent, Disambiguation & Escalation")
    print("=" * 72)

    print("\n[Experiment 6A — Theorem 18 / P19: Non-Monotone Real AISC W-Shape Catalog]")
    res_6a = run_experiment_6a_non_monotone_aisc_catalog()
    for k, v in res_6a.items():
        print(f"  {k}: {v}")

    print("\n[Experiment 6B — Theorem 19 / P20: Top-3 Disambiguation & Zero Pollution]")
    res_6b = run_experiment_6b_disambiguation_and_zero_pollution()
    for k, v in res_6b.items():
        print(f"  {k}: {v:.4f}")

    print("\n[Experiment 6C — Theorem 20 / P21a: Safety-Gated Escalation Portfolio]")
    res_6c = run_experiment_6c_escalation_portfolio()
    for k, v in res_6c.items():
        print(f"  {k}: {v:.4f}")


if __name__ == "__main__":
    main()
