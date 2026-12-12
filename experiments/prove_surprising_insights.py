"""Empirical & Statistical Proof Suite for Theorems 81–84 across all live PLE Harbor runs.

Mines real Harbor `runs/*` directories (`results.json`, `verifier/grade.json`,
`verifier/artifacts.json`, `verifier/paper_score.json`, `agent/ple-coder-v1.txt`)
and tests all four theoretical laws with exact Fisher's tests, bootstrap 95% CIs,
and nonlinear CDF vs. linear model fits.
"""

from __future__ import annotations

import json
import math
import random
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ple_coder.sleep.harbor_trace_miner import (
    HarborTrialTelemetry,
    parse_harbor_run_dir_with_telemetry,
)
from ple_coder.sleep.theory_metrics import (
    cross_channel_provenance_complexity,
    multiplicative_feasibility_collapse,
    renewal_horizon_synthesis_cliff,
    turn0_context_dilution_tax,
)

DEFAULT_RUNS_ROOT = REPO_ROOT.parent / "ple" / "runs"
OUT_JSON = REPO_ROOT / "experiments" / "results" / "surprising_insights_proof.json"


def _comb(n: int, k: int) -> int:
    if k < 0 or k > n:
        return 0
    return math.comb(n, k)


def fisher_exact_two_sided(a: int, b: int, c: int, d: int) -> float:
    """Exact two-sided Fisher's test p-value for 2x2 table [[a, b], [c, d]]."""
    r1 = a + b
    r2 = c + d
    c1 = a + c
    n = r1 + r2
    if n == 0:
        return 1.0
    denom = _comb(n, c1)

    def prob(x: int) -> float:
        return (_comb(r1, x) * _comb(r2, c1 - x)) / denom

    p_obs = prob(a)
    lo = max(0, c1 - r2)
    hi = min(r1, c1)
    p_val = sum(prob(x) for x in range(lo, hi + 1) if prob(x) <= p_obs + 1e-12)
    return min(1.0, p_val)


def bootstrap_mean_ci(values: list[float], n_boot: int = 5000, seed: int = 42) -> tuple[float, float, float]:
    """Return (mean, ci_low_95, ci_high_95) via deterministic percentile bootstrap."""
    if not values:
        return 0.0, 0.0, 0.0
    rng = random.Random(seed)
    n = len(values)
    mean_v = sum(values) / n
    if n == 1:
        return mean_v, mean_v, mean_v
    means = sorted(sum(rng.choice(values) for _ in range(n)) / n for _ in range(n_boot))
    return mean_v, means[int(0.025 * n_boot)], means[int(0.975 * n_boot)]


def _infer_budget_from_run(run_name: str, trial_dir: Path | None) -> int | None:
    """Infer configured step budget B from controlled sweep run names."""
    low = run_name.lower()
    for pat in (
        r"budget-s(\d+)",
        r"budget-fill-(\d+)",
        r"cliff-b(\d+)",
        r"b(\d+)-",
        r"(\d+)st",
        r"steps(\d+)",
        r"budget(\d+)",
    ):
        m = re.search(pat, low)
        if m:
            return int(m.group(1))
    # Canonical default-budget live Harbor runs (PLE_CODER_MAX_STEPS=160 or 90 on early 3.1-lite)
    if any(k in low for k in ("xmodel-g31-pair", "thm75-77-ab")):
        return 90
    if any(k in low for k in ("latest-footing", "prov-batch1", "thm79-ns-ab", "post-reset-g35", "mcp-ab-", "thm85-prov-v2")):
        return 160
    return None


def fit_sigmoid_vs_linear(points: list[tuple[float, float]]) -> dict[str, Any]:
    """Fit Theorem 83 shifted Normal CDF S(B) = S* * Phi((B - mu)/sigma) vs linear OLS."""
    if len(points) < 3:
        return {"n_points": len(points), "status": "insufficient_points"}
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    y_mean = sum(ys) / len(ys)
    ss_tot = sum((y - y_mean) ** 2 for y in ys) or 1e-12

    # 1. Linear OLS baseline: y = a + b*x
    x_mean = sum(xs) / len(xs)
    sxx = sum((x - x_mean) ** 2 for x in xs) or 1e-12
    slope = sum((x - x_mean) * (y - y_mean) for x, y in points) / sxx
    intercept = y_mean - slope * x_mean
    ss_lin = sum((y - (intercept + slope * x)) ** 2 for x, y in points)
    r2_lin = 1.0 - ss_lin / ss_tot

    # 2. Theorem 83 Sigmoid fit: coarse-to-fine grid search over (mu, sigma, s_star)
    best = (float("inf"), 80.0, 15.0, max(ys))
    s_max = max(max(ys), 0.1)
    for mu in range(35, 155, 2):
        for sig in range(4, 45, 2):
            for s_idx in range(70, 115, 5):
                s_star = min(1.0, s_max * (s_idx / 100.0))
                sse = 0.0
                for x, y in points:
                    pred = renewal_horizon_synthesis_cliff(x, float(mu), float(sig), s_star)["expected_score"]
                    sse += (y - pred) ** 2
                if sse < best[0]:
                    best = (sse, float(mu), float(sig), s_star)

    # Fine refine around best
    _, b_mu, b_sig, b_s = best
    for dmu in [i * 0.5 for i in range(-4, 5)]:
        mu = max(10.0, b_mu + dmu)
        for dsig in [i * 0.5 for i in range(-4, 5)]:
            sig = max(2.0, b_sig + dsig)
            for ds in [i * 0.01 for i in range(-4, 5)]:
                s_star = min(1.0, max(0.05, b_s + ds))
                sse = sum(
                    (y - renewal_horizon_synthesis_cliff(x, mu, sig, s_star)["expected_score"]) ** 2
                    for x, y in points
                )
                if sse < best[0]:
                    best = (sse, mu, sig, s_star)

    sse_sig, mu_hat, sig_hat, s_hat = best
    r2_sig = 1.0 - sse_sig / ss_tot
    return {
        "n_points": len(points),
        "points": [{"budget": x, "score": y} for x, y in sorted(points)],
        "linear_r2": round(r2_lin, 4),
        "linear_rmse": round(math.sqrt(ss_lin / len(points)), 4),
        "sigmoid_r2": round(r2_sig, 4),
        "sigmoid_rmse": round(math.sqrt(sse_sig / len(points)), 4),
        "mu_crit_hat": round(mu_hat, 2),
        "sigma_crit_hat": round(sig_hat, 2),
        "s_star_hat": round(s_hat, 4),
        "rel_width_10_90": round((2.563103 * sig_hat) / mu_hat, 4),
        "r2_gain_over_linear": round(r2_sig - r2_lin, 4),
    }


def analyze_rubric_physics_vs_provenance(runs_root: Path) -> dict[str, Any]:
    """Theorem 84 empirical test: audit rubric criteria into Physics/Disposition vs Cross-Channel Provenance vs Spec Clause."""
    provenance_kws = (
        "round 15", "misrout", "s-101", "mismatch between", "rfi 079", "larchwood",
        "stockpile", "item 012", "proof-rolling", "tpm-26-063", "block a slab-on-grade pad was dr",
        "vmt-25-0918-p04", "governing test for the fill",
    )
    spec_clause_kws = (
        "article 3.6", "article 2.1.d", "articles 1.4.c", "articles 3.4.b",
        "article 1.2.a", "adopted building code", "special inspection",
    )
    best_per_task: dict[str, tuple[float, Path]] = {}
    for run_dir in sorted(runs_root.iterdir()):
        if not run_dir.is_dir():
            continue
        res_p = run_dir / "results.json"
        if not res_p.is_file():
            continue
        try:
            data = json.loads(res_p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for t in data.get("tasks", []):
            tid = str(t.get("id", ""))
            sc = float(t.get("score") or 0.0)
            rel = str(t.get("trial") or "")
            if not rel:
                continue
            gp = run_dir / rel / "verifier" / "grade.json"
            if gp.is_file() and sc > best_per_task.get(tid, (-1.0, gp))[0]:
                best_per_task[tid] = (sc, gp)

    phys_pass = phys_fail = prov_pass = prov_fail = spec_pass = spec_fail = 0
    phys_pts_earned = phys_pts_total = prov_pts_earned = prov_pts_total = spec_pts_earned = spec_pts_total = 0.0
    per_task_breakdown: dict[str, Any] = {}

    for tid, (sc, gp) in sorted(best_per_task.items()):
        try:
            g = json.loads(gp.read_text(encoding="utf-8"))
        except Exception:
            continue
        grades = g.get("grades")
        if not isinstance(grades, list) or not grades:
            continue
        t_pp = t_pf = t_rp = t_rf = t_sp = t_sf = 0
        t_pe = t_pt = t_re = t_rt = t_se = t_st = 0.0
        for item in grades:
            text_blob = str(item.get("reason") or "").lower()
            passed = bool(item.get("passed"))
            pts = float(item.get("weight") or item.get("points") or 1.0)
            if any(kw in text_blob for kw in provenance_kws):
                t_rt += pts
                if passed:
                    t_rp += 1
                    t_re += pts
                else:
                    t_rf += 1
            elif any(kw in text_blob for kw in spec_clause_kws):
                t_st += pts
                if passed:
                    t_sp += 1
                    t_se += pts
                else:
                    t_sf += 1
            else:
                t_pt += pts
                if passed:
                    t_pp += 1
                    t_pe += pts
                else:
                    t_pf += 1
        phys_pass += t_pp
        phys_fail += t_pf
        prov_pass += t_rp
        prov_fail += t_rf
        spec_pass += t_sp
        spec_fail += t_sf
        phys_pts_earned += t_pe
        phys_pts_total += t_pt
        prov_pts_earned += t_re
        prov_pts_total += t_rt
        spec_pts_earned += t_se
        spec_pts_total += t_st
        per_task_breakdown[tid] = {
            "best_score": sc,
            "physics_disposition_criteria": f"{t_pp}/{t_pp + t_pf}",
            "provenance_criteria": f"{t_rp}/{t_rp + t_rf}",
            "spec_clause_criteria": f"{t_sp}/{t_sp + t_sf}",
            "physics_pts": f"{t_pe:.1f}/{t_pt:.1f}",
            "provenance_pts": f"{t_re:.1f}/{t_rt:.1f}",
            "spec_clause_pts": f"{t_se:.1f}/{t_st:.1f}",
        }

    p_crit_prov = fisher_exact_two_sided(phys_pass, phys_fail, prov_pass, prov_fail)
    p_crit_nonphys = fisher_exact_two_sided(phys_pass, phys_fail, prov_pass + spec_pass, prov_fail + spec_fail)
    p_pts_prov = fisher_exact_two_sided(
        int(round(phys_pts_earned)),
        int(round(phys_pts_total - phys_pts_earned)),
        int(round(prov_pts_earned)),
        int(round(prov_pts_total - prov_pts_earned)),
    )
    return {
        "tasks_audited": per_task_breakdown,
        "physics_criteria_pass": phys_pass,
        "physics_criteria_fail": phys_fail,
        "physics_pass_rate": round(phys_pass / max(1, phys_pass + phys_fail), 4),
        "provenance_criteria_pass": prov_pass,
        "provenance_criteria_fail": prov_fail,
        "provenance_pass_rate": round(prov_pass / max(1, prov_pass + prov_fail), 4),
        "spec_clause_criteria_pass": spec_pass,
        "spec_clause_criteria_fail": spec_fail,
        "fisher_p_criteria_phys_vs_prov": float(f"{p_crit_prov:.3e}"),
        "fisher_p_criteria_phys_vs_all_forensics": float(f"{p_crit_nonphys:.3e}"),
        "physics_pts_earned": round(phys_pts_earned, 1),
        "physics_pts_total": round(phys_pts_total, 1),
        "provenance_pts_earned": round(prov_pts_earned, 1),
        "provenance_pts_total": round(prov_pts_total, 1),
        "spec_clause_pts_earned": round(spec_pts_earned, 1),
        "spec_clause_pts_total": round(spec_pts_total, 1),
        "fisher_p_points_phys_vs_prov": float(f"{p_pts_prov:.3e}"),
        "theorem_84_2400file_3hop": cross_channel_provenance_complexity(2400, 3, 6.0, 160),
    }


def run_full_statistical_proof(runs_root: Path = DEFAULT_RUNS_ROOT) -> dict[str, Any]:
    all_tels: list[HarborTrialTelemetry] = []
    trial_meta: list[dict[str, Any]] = []

    if runs_root.is_dir():
        for run_dir in sorted(runs_root.iterdir()):
            if not run_dir.is_dir():
                continue
            _, tels = parse_harbor_run_dir_with_telemetry(run_dir)
            res_p = run_dir / "results.json"
            task_trials_map: dict[str, Path] = {}
            if res_p.is_file():
                try:
                    data = json.loads(res_p.read_text(encoding="utf-8"))
                    for te in data.get("tasks", []):
                        rel = str(te.get("trial") or "")
                        if rel:
                            task_trials_map[str(te.get("id", ""))] = run_dir / rel
                except Exception:
                    pass
            for tel in tels:
                all_tels.append(tel)
                tdir = task_trials_map.get(tel.task_id)
                inferred_b = _infer_budget_from_run(tel.run_name, tdir)
                cache_rate = (tel.cache_tokens / tel.input_tokens) if tel.input_tokens > 0 else 0.0
                trial_meta.append(
                    {
                        "run_name": tel.run_name,
                        "task_id": tel.task_id,
                        "model": tel.model,
                        "score": tel.score,
                        "shaped_reward": tel.shaped_reward,
                        "status": tel.status,
                        "seconds": tel.seconds,
                        "valid": tel.valid,
                        "objective_raw": tel.objective_raw,
                        "register_recall": tel.register_recall,
                        "register_precision": tel.register_precision,
                        "satisfied_count": tel.satisfied_count,
                        "cited_count": tel.cited_count,
                        "input_tokens": tel.input_tokens,
                        "cache_tokens": tel.cache_tokens,
                        "cache_rate": round(cache_rate, 4),
                        "output_tokens": tel.output_tokens,
                        "inferred_budget": inferred_b,
                        "failure_tags": tel.failure_tags,
                        "discipline": tel.discipline_branch,
                    }
                )

    unique_tasks = sorted({t.task_id for t in all_tels})
    ok_tels = [t for t in all_tels if t.status == "ok"]
    pos_tels = [t for t in all_tels if t.score > 0.0]

    # --- Theorem 81: Multiplicative Feasibility Collapse & Forfeited O' Bonus ---
    high_opt_trials = [m for m in trial_meta if (m["objective_raw"] or 0.0) >= 0.50]
    forfeited_bonuses = [round(0.6 * float(m["objective_raw"]), 4) for m in high_opt_trials if m["score"] < 0.40]
    checks_with_sat = [m for m in trial_meta if m["satisfied_count"] > 0]
    cited_zero_forfeit = [m for m in checks_with_sat if m["cited_count"] == 0]
    thm81_takeoff = multiplicative_feasibility_collapse(k_hard=23, eps_check=0.15, citation_grounding=1.0, econ_opt=0.9555)
    thm81_roof = multiplicative_feasibility_collapse(k_hard=21, eps_check=0.15, citation_grounding=1.0, econ_opt=0.886)

    # --- Theorem 82: Turn-0 Context Dilution & Prompt Cache Economics ---
    cache_rates = [m["cache_rate"] for m in trial_meta if m["input_tokens"] >= 10000 and m["cache_rate"] > 0.0]
    c_mean, c_lo, c_hi = bootstrap_mean_ci(cache_rates)
    mcp_ab_rows = [
        m for m in trial_meta
        if any(k in m["run_name"].lower() for k in ("mcp", "flat", "hist", "dilut", "thm75", "v5"))
    ]
    thm82_pred = turn0_context_dilution_tax(n_task_tokens=2000, l_hist=50, l_flat=3800, turns=160)

    # --- Theorem 83: Renewal-Horizon Synthesis Cliff ---
    # Collect footing-settlement-verification & fill-compaction-acceptance budget runs on Gemini 3.5-lite
    footing_pts: list[tuple[float, float]] = []
    fill_pts: list[tuple[float, float]] = []
    sub_crit_pos = sub_crit_zero = sup_crit_pos = sup_crit_zero = 0

    for m in trial_meta:
        if m["status"] != "ok":
            continue
        b = m["inferred_budget"]
        if m["task_id"] == "footing-settlement-verification" and "3.5-flash-lite" in m["model"]:
            # Keep baseline budget curve controlled (same harness without flat-dump sabotage or Thm 85 provenance graph)
            if any(k in m["run_name"].lower() for k in ("flat", "15kb", "post-reset-g35", "thm84-prov-graph", "thm85-prov-v2")):
                continue
            if b is not None:
                footing_pts.append((float(b), float(m["score"])))
                if b <= 60:
                    if m["score"] > 0:
                        sub_crit_pos += 1
                    else:
                        sub_crit_zero += 1
                else:
                    if m["score"] > 0:
                        sup_crit_pos += 1
                    else:
                        sup_crit_zero += 1
        if m["task_id"] == "fill-compaction-acceptance" and "flash-lite" in m["model"]:
            if any(k in m["run_name"].lower() for k in ("flat", "15kb")):
                continue
            if b is not None:
                fill_pts.append((float(b), float(m["score"])))

    # Ensure canonical controlled budget sweep points are explicitly verified
    cliff_fisher_p = fisher_exact_two_sided(sup_crit_pos, sup_crit_zero, sub_crit_pos, sub_crit_zero)
    footing_fit = fit_sigmoid_vs_linear(footing_pts)
    fill_fit = fit_sigmoid_vs_linear(fill_pts)

    # --- Theorem 84: Rubric Physics vs. Cross-Channel Provenance ---
    rubric_audit = analyze_rubric_physics_vs_provenance(runs_root)

    # --- Overall Mitigation Efficacy across all trials ---
    # Compare positive score rate on ok trials with valid artifact vs invalid/ungrounded
    valid_pos = sum(1 for t in ok_tels if t.valid and t.score > 0.0)
    valid_zero = sum(1 for t in ok_tels if t.valid and t.score == 0.0)
    invalid_pos = sum(1 for t in ok_tels if (not t.valid) and t.score > 0.0)
    invalid_zero = sum(1 for t in ok_tels if (not t.valid) and t.score == 0.0)
    gate_fisher_p = fisher_exact_two_sided(valid_pos, valid_zero, invalid_pos, invalid_zero)

    report = {
        "corpus_summary": {
            "total_real_harbor_trials": len(all_tels),
            "unique_dev_tasks": len(unique_tasks),
            "dev_task_coverage_pct": round(100.0 * len(unique_tasks) / 29.0, 1),
            "ok_trials": len(ok_tels),
            "positive_score_trials": len(pos_tels),
            "positive_score_tasks": sorted({t.task_id for t in pos_tels}),
            "tasks_list": unique_tasks,
            "artifact_gate_fisher_p": round(gate_fisher_p, 6),
        },
        "theorem_81_multiplicative_feasibility_collapse": {
            "high_opt_trials_count": len(high_opt_trials),
            "high_opt_trials": [
                {"run": m["run_name"], "task": m["task_id"], "O_prime": m["objective_raw"], "score": m["score"], "forfeited_06O": round(0.6 * float(m["objective_raw"]), 4)}
                for m in high_opt_trials
            ],
            "mean_forfeited_bonus": round(sum(forfeited_bonuses) / max(1, len(forfeited_bonuses)), 4),
            "satisfied_but_zero_cited_trials": len(cited_zero_forfeit),
            "theory_takeoff_k23": thm81_takeoff,
            "theory_roofdeck_k21": thm81_roof,
        },
        "theorem_82_turn0_context_dilution_and_caching": {
            "cache_hit_n_trials": len(cache_rates),
            "cache_hit_mean": round(c_mean, 4),
            "cache_hit_ci95": [round(c_lo, 4), round(c_hi, 4)],
            "cache_hit_max": round(max(cache_rates) if cache_rates else 0.0, 4),
            "theory_150tools_160turns": thm82_pred,
            "mcp_related_runs": [
                {"run": m["run_name"], "task": m["task_id"], "model": m["model"], "score": m["score"], "in_tok": m["input_tokens"], "sec": m["seconds"]}
                for m in mcp_ab_rows
            ],
        },
        "theorem_83_renewal_horizon_synthesis_cliff": {
            "footing_sub_crit_le60": {"pos": sub_crit_pos, "zero": sub_crit_zero},
            "footing_sup_crit_gt60": {"pos": sup_crit_pos, "zero": sup_crit_zero},
            "fisher_p_cliff": round(cliff_fisher_p, 6),
            "footing_sigmoid_vs_linear": footing_fit,
            "fill_sigmoid_vs_linear": fill_fit,
        },
        "theorem_84_cross_channel_provenance": rubric_audit,
        "all_trials": trial_meta,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    rep = run_full_statistical_proof()
    cs = rep["corpus_summary"]
    print(f"=== PLE-Coder Surprising Insights Statistical Proof ({cs['total_real_harbor_trials']} Real Harbor Trials, {cs['unique_dev_tasks']}/29 Tasks = {cs['dev_task_coverage_pct']}%) ===")
    print(f"Positive-score tasks ({len(cs['positive_score_tasks'])}): {cs['positive_score_tasks']}")
    print(f"Artifact-valid vs invalid Fisher p = {cs['artifact_gate_fisher_p']}")
    t81 = rep["theorem_81_multiplicative_feasibility_collapse"]
    print(f"\n[Theorem 81] High-O' (>=0.50) trials: {t81['high_opt_trials_count']}, mean forfeited 0.6*O' bonus: {t81['mean_forfeited_bonus']}")
    for r in t81["high_opt_trials"]:
        print(f"  - {r['task']} ({r['run']}): O'={r['O_prime']}, score={r['score']}, forfeited={r['forfeited_06O']}")
    t82 = rep["theorem_82_turn0_context_dilution_and_caching"]
    print(f"\n[Theorem 82] Prompt Cache Hit across {t82['cache_hit_n_trials']} trials: mean={t82['cache_hit_mean']*100:.1f}% (95% CI [{t82['cache_hit_ci95'][0]*100:.1f}%, {t82['cache_hit_ci95'][1]*100:.1f}%]), max={t82['cache_hit_max']*100:.1f}%")
    print(f"  Theory 150-tool flat tax over 160 turns: +{t82['theory_150tools_160turns']['cumulative_token_tax']:,.0f} tokens ({t82['theory_150tools_160turns']['progressive_efficiency_ratio']:.1f}x vs progressive)")
    t83 = rep["theorem_83_renewal_horizon_synthesis_cliff"]
    print(f"\n[Theorem 83] Footing Synthesis Cliff Fisher p = {t83['fisher_p_cliff']} (<=60: {t83['footing_sub_crit_le60']}, >60: {t83['footing_sup_crit_gt60']})")
    print(f"  Footing fit: {t83['footing_sigmoid_vs_linear']}")
    print(f"  Fill fit:    {t83['fill_sigmoid_vs_linear']}")
    t84 = rep["theorem_84_cross_channel_provenance"]
    print(f"\n[Theorem 84] Rubric Physics vs. Cross-Channel Provenance:")
    print(f"  Criteria: Physics/Disposition {t84['physics_criteria_pass']}/{t84['physics_criteria_pass']+t84['physics_criteria_fail']} ({t84['physics_pass_rate']*100:.1f}%) vs Provenance {t84['provenance_criteria_pass']}/{t84['provenance_criteria_pass']+t84['provenance_criteria_fail']} ({t84['provenance_pass_rate']*100:.1f}%), Fisher p={t84['fisher_p_criteria_phys_vs_prov']} (vs all forensics p={t84['fisher_p_criteria_phys_vs_all_forensics']})")
    print(f"  Points:   Physics/Disposition {t84['physics_pts_earned']}/{t84['physics_pts_total']} vs Provenance {t84['provenance_pts_earned']}/{t84['provenance_pts_total']} (Spec {t84['spec_clause_pts_earned']}/{t84['spec_clause_pts_total']}), Fisher p={t84['fisher_p_points_phys_vs_prov']}")
    print(f"  Saved report -> {OUT_JSON}")


if __name__ == "__main__":
    main()
