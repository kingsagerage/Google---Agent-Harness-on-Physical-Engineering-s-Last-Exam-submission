"""Iteration 8 Empirical Validation for Theorems 24-26 (Predictions P25-P27).

Validates:
- P25 (Theorem 24): 10,000-trial Monte Carlo packaging-gate lift matches exact analytic formula within +-0.015.
- P26 (Theorem 25): Template-parity unachieved-score lower bound shrinks monotonically as templates & sheets populate.
- P27 (Theorem 26): Anti-deferral gate strictly lifts conditional expected reward when p_resume > delta_def.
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
    anti_deferral_gate_gain,
    packaging_gate_expected_lift,
    template_parity_unachieved_bound,
)


def run_validation(seed: int = 202608) -> dict[str, object]:
    rng = random.Random(seed)

    # P25: Theorem 24 — 10,000 Monte Carlo packaging-gate trials
    q_bar = 0.78
    p_pkg = 0.45
    alpha = 0.95
    theory_pkg = packaging_gate_expected_lift(q_bar, p_pkg, alpha)

    n_trials = 10_000
    r0_sum = 0.0
    r1_sum = 0.0
    for _ in range(n_trials):
        omitted = rng.random() < p_pkg
        r0_sum += 0.0 if omitted else q_bar
        still_omitted = omitted and (rng.random() >= alpha)
        r1_sum += 0.0 if still_omitted else q_bar
    emp_before = r0_sum / n_trials
    emp_after = r1_sum / n_trials
    emp_lift = emp_after - emp_before
    err_lift = abs(emp_lift - theory_pkg["expected_lift"])
    p25_ok = err_lift <= 0.015 and emp_after > 1.5 * emp_before

    # P26: Theorem 25 — 3-template engineering workspace (30% lateral, 30% constraint, 20% dxf)
    weights = [0.30, 0.30, 0.20]
    # Iter 7 state: 1 of 9 sheets of 1 of 3 templates populated
    gap_iter7 = template_parity_unachieved_bound(weights, [True, False, False], [1.0 / 9.0, 0.0, 0.0])
    # Partial state: 2 templates present, half sheets populated
    gap_partial = template_parity_unachieved_bound(weights, [True, True, False], [0.5, 0.5, 0.0])
    # Full parity state: all 3 templates present & populated
    gap_full = template_parity_unachieved_bound(weights, [True, True, True], [1.0, 1.0, 1.0])
    p26_ok = gap_iter7 > gap_partial > gap_full == 0.0 and gap_iter7 >= 0.75

    # P27: Theorem 26 — Anti-deferral gate gain
    gain = anti_deferral_gate_gain(delta_def=0.05, p_resume=0.72, reward_given_complete=0.80)
    p27_ok = gain > 0.50

    return {
        "P25_packaging_gate_lift": {
            "passed": p25_ok,
            "analytic_before": round(theory_pkg["expected_before"], 4),
            "analytic_after": round(theory_pkg["expected_after"], 4),
            "analytic_lift": round(theory_pkg["expected_lift"], 4),
            "empirical_before": round(emp_before, 4),
            "empirical_after": round(emp_after, 4),
            "empirical_lift": round(emp_lift, 4),
            "abs_err": round(err_lift, 4),
            "score_multiplier": round(theory_pkg["score_multiplier"], 3),
        },
        "P26_template_parity_gap_reduction": {
            "passed": p26_ok,
            "unachieved_gap_iter7_state": round(gap_iter7, 4),
            "unachieved_gap_partial_state": round(gap_partial, 4),
            "unachieved_gap_full_parity": round(gap_full, 4),
        },
        "P27_anti_deferral_gate_gain": {
            "passed": p27_ok,
            "expected_conditional_reward_gain": round(gain, 4),
        },
    }


if __name__ == "__main__":
    summary = run_validation()
    print(json.dumps(summary, indent=2))
    if not all(v["passed"] for v in summary.values()):
        sys.exit(1)
