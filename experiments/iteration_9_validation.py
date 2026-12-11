"""Iteration 9 Empirical Validation for Theorems 27-29 (Predictions P28-P30).

Validates:
- P28 (Theorem 27): 10,000-trial Monte Carlo anti-shortcut gate lift matches exact theory within +-0.015.
- P29 (Theorem 28): 10,000-trial Monte Carlo hypergeometric critical-input coverage matches exact theory.
- P30 (Theorem 29): Multi-stage reliability scaling & skill-tree offload multipliers match exact p^(-s).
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
    anti_shortcut_gate_lift,
    hypergeometric_all_critical_prob,
    pipeline_reliability_with_skill_offload,
)


def run_validation(seed: int = 202609) -> dict[str, object]:
    rng = random.Random(seed)
    n_trials = 10_000

    # P28: Theorem 27 — Anti-shortcut gate Monte Carlo validation
    theta, alpha, mu_real = 0.60, 0.90, 0.75
    t27 = anti_shortcut_gate_lift(theta, alpha, mu_real)
    r0_sum = 0.0
    r1_sum = 0.0
    for _ in range(n_trials):
        hacked = rng.random() < theta
        r0_sum += 0.0 if hacked else mu_real
        still_hacked = hacked and (rng.random() >= alpha)
        r1_sum += 0.0 if still_hacked else mu_real
    emp_lift = (r1_sum - r0_sum) / n_trials
    p28_err = abs(emp_lift - t27["expected_lift"])
    p28_ok = p28_err <= 0.015 and emp_lift >= 0.39

    # P29: Theorem 28 — Hypergeometric critical-input coverage (N=6, K=3)
    n_in, k_crit = 6, 3
    cov_by_m: dict[int, dict[str, float]] = {}
    max_cov_err = 0.0
    crit_set = {0, 1, 2}
    for m in (1, 3, 4, 6):
        analytic = hypergeometric_all_critical_prob(n_in, k_crit, m)
        hits = 0
        for _ in range(n_trials):
            picked = set(rng.sample(range(n_in), m))
            if crit_set.issubset(picked):
                hits += 1
        emp = hits / n_trials
        err = abs(emp - analytic)
        max_cov_err = max(max_cov_err, err)
        cov_by_m[m] = {"analytic": round(analytic, 4), "empirical": round(emp, 4), "abs_err": round(err, 4)}
    p29_ok = max_cov_err <= 0.015 and cov_by_m[1]["empirical"] == 0.0 and cov_by_m[6]["empirical"] == 1.0

    # P30: Theorem 29 — Pipeline skill-offload reliability scaling (H=5, s=2)
    lite = pipeline_reliability_with_skill_offload(0.55, total_stages=5, deterministic_stages=2)
    frontier = pipeline_reliability_with_skill_offload(0.90, total_stages=5, deterministic_stages=2)
    p30_ok = (
        abs(lite["offload_multiplier"] - (0.55 ** -2)) < 1e-9
        and frontier["offloaded_reliability"] > 0.72
        and frontier["offloaded_reliability"] > 4.0 * lite["offloaded_reliability"]
    )

    return {
        "P28_anti_shortcut_gate_lift": {
            "passed": p28_ok,
            "analytic_lift": round(t27["expected_lift"], 4),
            "empirical_lift": round(emp_lift, 4),
            "abs_err": round(p28_err, 4),
        },
        "P29_hypergeometric_input_coverage": {
            "passed": p29_ok,
            "max_abs_err": round(max_cov_err, 4),
            "by_files_read_m": cov_by_m,
        },
        "P30_pipeline_skill_offload_scaling": {
            "passed": p30_ok,
            "lite_p055_baseline": round(lite["baseline_reliability"], 4),
            "lite_p055_offload_s2": round(lite["offloaded_reliability"], 4),
            "lite_multiplier": round(lite["offload_multiplier"], 3),
            "frontier_p090_baseline": round(frontier["baseline_reliability"], 4),
            "frontier_p090_offload_s2": round(frontier["offloaded_reliability"], 4),
        },
    }


if __name__ == "__main__":
    summary = run_validation()
    print(json.dumps(summary, indent=2))
    if not all(v["passed"] for v in summary.values()):
        sys.exit(1)
