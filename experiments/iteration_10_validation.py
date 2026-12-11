"""Iteration 10 Empirical Validation for Theorems 30-32 (Predictions P31-P33).

Validates:
- P31 (Theorem 30): 60-turn sliding-window compaction cuts cumulative input tokens by > 65%.
- P32 (Theorem 31): 10,000-trial Monte Carlo TPM window crash rate (28s ~ 53.3% vs 71s = 0.0%).
- P33 (Theorem 32): Sustainable turn horizon under 250k TPM cap expands by > 4x with compaction.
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
    sliding_window_compaction_tokens,
    sustainable_turn_horizon,
    tpm_window_crash_prob,
)


def run_validation(seed: int = 202610) -> dict[str, object]:
    rng = random.Random(seed)

    # P31: Theorem 30 — 60-turn PLE episode compaction
    comp = sliding_window_compaction_tokens(
        turns=60,
        base_tokens=1500.0,
        pinned_tokens=2000.0,
        mean_obs_tokens=2200.0,
        window_w=8,
        compacted_obs_tokens=150.0,
    )
    p31_ok = comp["pct_saved"] > 65.0

    # P32: Theorem 31 — 10,000-trial Monte Carlo sliding TPM window (P = 60s)
    old_delays = (4.0, 8.0, 16.0)        # 28s total
    new_delays = (3.0, 6.0, 12.0, 20.0, 30.0)  # 71s total
    th_old = tpm_window_crash_prob(old_delays, window_sec=60.0)
    th_new = tpm_window_crash_prob(new_delays, window_sec=60.0)

    n_trials = 10_000
    old_crashes = 0
    new_crashes = 0
    for _ in range(n_trials):
        residual_expiry = rng.uniform(0.0, 60.0)
        if sum(old_delays) < residual_expiry:
            old_crashes += 1
        if sum(new_delays) < residual_expiry:
            new_crashes += 1
    emp_old = old_crashes / n_trials
    emp_new = new_crashes / n_trials
    p32_err = abs(emp_old - th_old)
    p32_ok = p32_err <= 0.015 and emp_new == 0.0 and th_new == 0.0

    # P33: Theorem 32 — Sustainable turn horizon under 250k TPM cap (5s/turn -> 20,833 tok/turn)
    hor = sustainable_turn_horizon(
        tpm_cap=250_000.0,
        turn_latency_sec=5.0,
        base_tokens=3500.0,
        mean_obs_tokens=1600.0,
        window_w=6,
        compacted_obs_tokens=150.0,
    )
    p33_ok = hor["horizon_expansion_ratio"] >= 4.0 and hor["t_crit_compacted"] >= 50.0

    return {
        "P31_sliding_window_compaction": {
            "passed": p31_ok,
            **{k: round(v, 2) for k, v in comp.items()},
        },
        "P32_tpm_backoff_survival": {
            "passed": p32_ok,
            "analytic_old_28s_crash": round(th_old, 4),
            "empirical_old_28s_crash": round(emp_old, 4),
            "abs_err": round(p32_err, 4),
            "analytic_new_71s_crash": round(th_new, 4),
            "empirical_new_71s_crash": round(emp_new, 4),
        },
        "P33_sustainable_turn_horizon": {
            "passed": p33_ok,
            **{k: round(v, 2) for k, v in hor.items()},
        },
    }


if __name__ == "__main__":
    summary = run_validation()
    print(json.dumps(summary, indent=2))
    if not all(v["passed"] for v in summary.values()):
        sys.exit(1)
