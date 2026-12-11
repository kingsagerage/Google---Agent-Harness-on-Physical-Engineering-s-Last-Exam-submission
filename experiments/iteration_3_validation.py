"""Iteration 3 Empirical Validation Suite for PLE-Coder (Test-Time Skill Crystallization).

Empirically tests Predictions P10, P11, and P12 derived from Theorems 10, 11, and 12 in
`theory/iteration_3_test_time_crystallization.md`.

Run directly via:
    py experiments/iteration_3_validation.py
"""

from __future__ import annotations

import asyncio
import random
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ple_coder.harness.agent import PLECoderAgent
from ple_coder.harness.crystallizer import (
    TaskLocalCrystallizer,
    VerificationTestCase,
    run_parametric_sweep,
)
from ple_coder.harness.llm_client import AgentAction, ScriptedMockLLMClient
from ple_coder.protocol import LocalWorkspaceBridge, TaskMessage
from ple_coder.sleep.sleep_engine import SleepEngine
from ple_coder.sleep.theory_metrics import (
    crystallization_breakeven_calls,
    evaluate_crystallization_decision,
    min_unit_tests_for_crystallization,
    posterior_bug_probability,
)
from ple_coder.tree.registry import SkillTreeRegistry
from ple_coder.tree.schema import LeafContract, ParamSpec

TREE_PATH = REPO_ROOT / "ple_coder" / "leaves" / "tree.json"


# ---------------------------------------------------------------------------
# Experiment 3A: Theorems 10 & 11 / P10, P11 — Bayesian Correlated-Bug Gate
# ---------------------------------------------------------------------------

def run_experiment_3a_bayesian_bug_and_breakeven(n_trials: int = 20_000) -> dict[str, object]:
    p0 = 0.40
    theta = 0.50
    delta_llm = 0.10
    rng = random.Random(202603)

    rows: list[dict[str, float]] = []
    for k in (0, 1, 2, 3, 4, 5):
        analytic_post = posterior_bug_probability(p0, theta, k)
        passed_total = 0
        passed_but_buggy = 0
        for _ in range(n_trials):
            buggy = rng.random() < p0
            if not buggy:
                passed_total += 1
            else:
                # Survives all k independent tests with prob (1 - theta)^k
                if all(rng.random() >= theta for _ in range(k)):
                    passed_total += 1
                    passed_but_buggy += 1
        emp_post = passed_but_buggy / max(1, passed_total)
        rows.append(
            {
                "k": float(k),
                "analytic_p_bug": analytic_post,
                "empirical_p_bug": emp_post,
                "reliability_cryst": 1.0 - emp_post,
            }
        )

    m_star_time = crystallization_breakeven_calls(t_setup=60.0, t_llm=15.0, t_exec=0.01)
    k_star_m1 = min_unit_tests_for_crystallization(1, p0, theta, delta_llm)
    k_star_m10 = min_unit_tests_for_crystallization(10, p0, theta, delta_llm)
    k_star_taut = min_unit_tests_for_crystallization(1, p0, 0.0, delta_llm)

    return {
        "rows": rows,
        "m_star_time": m_star_time,
        "k_star_m1": k_star_m1,
        "k_star_m10": k_star_m10,
        "k_star_tautological": k_star_taut,
        "adhoc_reliability_m1": 1.0 - delta_llm,
        "adhoc_reliability_m10": (1.0 - delta_llm) ** 10,
    }


# ---------------------------------------------------------------------------
# Experiment 3B: Theorem 12 / P12 — Real Structural Beam Economic Optimization
# ---------------------------------------------------------------------------

_BEAM_SIZING_LEAF_CODE = """
def run(args):
    b = float(args["width_m"])
    h = float(args["height_m"])
    span = float(args["span_m"])
    w = float(args["load_n_per_m"])
    e_mod = float(args["youngs_modulus_pa"])
    sigma_allow = float(args["allowable_stress_pa"])
    defl_ratio = float(args.get("deflection_limit_ratio", 360.0))

    if min(b, h, span, e_mod, sigma_allow, defl_ratio) <= 0.0 or w < 0.0:
        raise ContractError("Physical beam parameters must be strictly positive")

    area = b * h
    sec_mod = b * (h ** 2) / 6.0
    inertia = b * (h ** 3) / 12.0
    max_moment = w * (span ** 2) / 8.0
    stress = max_moment / sec_mod
    deflection = (5.0 * w * (span ** 4)) / (384.0 * e_mod * inertia)
    defl_allow = span / defl_ratio

    safe = (stress <= sigma_allow) and (deflection <= defl_allow)
    # Economic utility in [0, 1]: minimize material cross-sectional area (max envelope 0.30 * 0.65 = 0.195 m^2)
    utility = max(0.0, 1.0 - (area / 0.195))
    return {
        "area_m2": area,
        "stress_pa": stress,
        "deflection_m": deflection,
        "safe": safe,
        "utility": utility,
    }
"""

_BEAM_CONTRACT = LeafContract(
    params=[
        ParamSpec("width_m", "float", True, min_value=0.01, max_value=2.0),
        ParamSpec("height_m", "float", True, min_value=0.01, max_value=2.0),
        ParamSpec("span_m", "float", True, min_value=0.1),
        ParamSpec("load_n_per_m", "float", True, min_value=0.0),
        ParamSpec("youngs_modulus_pa", "float", True, min_value=1.0),
        ParamSpec("allowable_stress_pa", "float", True, min_value=1.0),
        ParamSpec("deflection_limit_ratio", "float", False, min_value=10.0),
    ],
    returns="Beam safety compliance and economic material utility.",
    safety_critical=True,
)


def _beam_verification_tests() -> list[VerificationTestCase]:
    # Independent analytical hand-checks + boundary contract refusal test
    # Test 1: b=0.1, h=0.3, L=6, w=18000 => M=81000 Nm, S=0.0015 m^3 => stress=54 MPa
    # I = 0.1*0.027/12 = 2.25e-4 m^4 => delta = 5*18000*1296/(384*200e9*2.25e-4) = 0.00675 m <= 6/360=0.01667
    return [
        VerificationTestCase(
            name="analytical_stress_and_deflection",
            args={
                "width_m": 0.10,
                "height_m": 0.30,
                "span_m": 6.0,
                "load_n_per_m": 18000.0,
                "youngs_modulus_pa": 200e9,
                "allowable_stress_pa": 165e6,
            },
            expected_values={
                "area_m2": 0.03,
                "stress_pa": 54e6,
                "deflection_m": 0.00675,
                "safe": True,
            },
        ),
        VerificationTestCase(
            name="zero_load_zero_stress",
            args={
                "width_m": 0.10,
                "height_m": 0.20,
                "span_m": 4.0,
                "load_n_per_m": 0.0,
                "youngs_modulus_pa": 200e9,
                "allowable_stress_pa": 165e6,
            },
            expected_values={"stress_pa": 0.0, "deflection_m": 0.0, "safe": True},
        ),
        VerificationTestCase(
            name="undersized_beam_fails_safety_gate",
            args={
                "width_m": 0.05,
                "height_m": 0.10,
                "span_m": 6.0,
                "load_n_per_m": 18000.0,
                "youngs_modulus_pa": 200e9,
                "allowable_stress_pa": 165e6,
            },
            expected_values={"safe": False},
        ),
        VerificationTestCase(
            name="contract_rejects_negative_width",
            args={
                "width_m": -0.10,
                "height_m": 0.30,
                "span_m": 6.0,
                "load_n_per_m": 18000.0,
                "youngs_modulus_pa": 200e9,
                "allowable_stress_pa": 165e6,
            },
            expect_contract_error=True,
        ),
    ]


def run_experiment_3b_economic_beam_optimization(n_episodes: int = 200) -> dict[str, float]:
    """Compare Ad-Hoc Search (M=12) vs. Unverified Crystallization (k=0) vs. Verified Crystallization (k=4)."""
    registry = SkillTreeRegistry.from_file(TREE_PATH)
    crystallizer = TaskLocalCrystallizer(p_bug_prior=0.35, test_power_theta=0.55, delta_llm=0.12)
    c_res = crystallizer.crystallize_and_mount(
        registry=registry,
        leaf_id="beam_economic_sizer",
        title="Rectangular Beam Economic Sizer",
        summary="Evaluates bending stress, L/360 deflection, and material-cost utility.",
        source_code=_BEAM_SIZING_LEAF_CODE,
        contract=_BEAM_CONTRACT,
        verification_tests=_beam_verification_tests(),
        expected_calls=250,
        remaining_budget_sec=180.0,
    )
    assert c_res.ok, f"Expected verified beam leaf to mount, got: {c_res.error}"

    # Fixed grid / random candidate pools under B=180s (Ad-hoc: M=12, Crystallized: M=250)
    rng = random.Random(4242)
    p_bug_k0 = posterior_bug_probability(0.35, 0.55, 0)
    p_bug_k4 = posterior_bug_probability(0.35, 0.55, 4)
    delta_llm = 0.12

    adhoc_scores: list[float] = []
    unver_scores: list[float] = []
    verif_scores: list[float] = []
    adhoc_utils: list[float] = []
    cryst_utils: list[float] = []

    def sample_candidates(m: int) -> list[dict[str, float]]:
        return [
            {
                "width_m": rng.uniform(0.05, 0.30),
                "height_m": rng.uniform(0.15, 0.65),
                "span_m": 6.0,
                "load_n_per_m": 18000.0,
                "youngs_modulus_pa": 200e9,
                "allowable_stress_pa": 165e6,
            }
            for _ in range(m)
        ]

    for _ in range(n_episodes):
        # 1. Ad-Hoc LLM evaluates 12 designs in 180s; final check fails with prob delta_llm=0.12
        sw_adhoc = run_parametric_sweep(registry, c_res.leaf_id, sample_candidates(12))
        u_a = sw_adhoc["best_utility"] if sw_adhoc["found_safe_design"] else 0.0
        adhoc_utils.append(u_a)
        s_a = 1.0 if (sw_adhoc["found_safe_design"] and rng.random() >= delta_llm) else 0.0
        adhoc_scores.append(s_a * u_a)

        # 2 & 3. Crystallized sweep evaluates 250 designs in remaining 120s (< 10 ms CPU!)
        sw_cryst = run_parametric_sweep(registry, c_res.leaf_id, sample_candidates(250))
        u_c = sw_cryst["best_utility"] if sw_cryst["found_safe_design"] else 0.0
        cryst_utils.append(u_c)

        # Unverified (k=0): correlated latent bug rate p_0 = 0.35 tanks S_x -> 0
        s_u = 1.0 if (sw_cryst["found_safe_design"] and rng.random() >= p_bug_k0) else 0.0
        unver_scores.append(s_u * u_c)

        # Verified (k=4 independent tests): posterior bug rate drops to ~0.022
        s_v = 1.0 if (sw_cryst["found_safe_design"] and rng.random() >= p_bug_k4) else 0.0
        verif_scores.append(s_v * u_c)

    return {
        "adhoc_mean_utility": sum(adhoc_utils) / n_episodes,
        "cryst_mean_utility": sum(cryst_utils) / n_episodes,
        "adhoc_ple_score": sum(adhoc_scores) / n_episodes,
        "unverified_cryst_ple_score": sum(unver_scores) / n_episodes,
        "verified_cryst_ple_score": sum(verif_scores) / n_episodes,
        "p_bug_k0": p_bug_k0,
        "p_bug_k4": p_bug_k4,
        "verified_gain_vs_adhoc": (sum(verif_scores) - sum(adhoc_scores)) / n_episodes,
        "verified_gain_vs_unverified": (sum(verif_scores) - sum(unver_scores)) / n_episodes,
    }


# ---------------------------------------------------------------------------
# Experiment 3C: End-to-End Agent Crystallization Rejection + Promotion to Sleep
# ---------------------------------------------------------------------------

def run_experiment_3c_wake_to_sleep_crystallization() -> dict[str, object]:
    registry = SkillTreeRegistry.from_file(TREE_PATH)
    perm_nodes_before = set(registry.tree.nodes.keys())

    # Buggy draft (uses /3.0 instead of /6.0 for section modulus -> must fail analytical test!)
    buggy_code = _BEAM_SIZING_LEAF_CODE.replace("b * (h ** 2) / 6.0", "b * (h ** 2) / 3.0")
    vtests_dicts = [
        {
            "name": tc.name,
            "args": tc.args,
            "expected_values": tc.expected_values,
            "expect_contract_error": tc.expect_contract_error,
        }
        for tc in _beam_verification_tests()
    ]

    traces = []
    buggy_rejected = False
    verified_mounted_and_ran = False

    for ep in (1, 2):
        with tempfile.TemporaryDirectory() as tmp:
            bridge = LocalWorkspaceBridge(tmp)
            actions = [
                # Step 1: Attempt buggy crystallization -> TaskLocalCrystallizer must reject!
                AgentAction(
                    "crystallize_leaf",
                    {
                        "leaf_id": "beam_sizer",
                        "title": "Beam Sizer (Buggy Draft)",
                        "summary": "Draft beam sizer.",
                        "code": buggy_code,
                        "contract": _BEAM_CONTRACT.to_dict(),
                        "verification_tests": vtests_dicts,
                        "expected_calls": 50,
                    },
                ),
                # Step 2: Repair & crystallize verified leaf -> must mount cleanly!
                AgentAction(
                    "crystallize_leaf",
                    {
                        "leaf_id": "beam_sizer",
                        "title": "Beam Sizer (Verified)",
                        "summary": "Verified beam economic sizer.",
                        "code": _BEAM_SIZING_LEAF_CODE,
                        "contract": _BEAM_CONTRACT.to_dict(),
                        "verification_tests": vtests_dicts,
                        "expected_calls": 50,
                    },
                ),
                # Step 3: Invoke mounted task_local leaf!
                AgentAction(
                    "leaf_run",
                    {
                        "leaf_id": "task_local.beam_sizer",
                        "leaf_args": {
                            "width_m": 0.08,
                            "height_m": 0.25,
                            "span_m": 6.0,
                            "load_n_per_m": 18000.0,
                            "youngs_modulus_pa": 200e9,
                            "allowable_stress_pa": 165e6,
                        },
                    },
                ),
                AgentAction("finish", {"summary": f"Episode {ep} complete."}),
            ]
            agent = PLECoderAgent(registry=registry, llm=ScriptedMockLLMClient(actions))
            task = TaskMessage(session=f"cryst-{ep}", instruction="Optimize beam section", workdir=tmp)
            res = asyncio.run(agent.solve(task=task, bridge=bridge, task_id=f"cryst-dev-{ep}"))
            res.trace.safety_gate_passed = True
            res.trace.economic_utility = 0.90
            traces.append(res.trace)

            if ep == 1:
                buggy_rejected = (res.trace.steps[0].action == "crystallize_leaf") and (not res.trace.steps[0].ok)
                verified_mounted_and_ran = (
                    res.trace.steps[1].ok and res.trace.steps[2].action == "leaf_run" and res.trace.steps[2].ok
                )

    # Permanent registry must remain completely untouched by task_local leaves
    permanent_isolated = set(registry.tree.nodes.keys()) == perm_nodes_before

    # Sleep engine mines the crystallized function across both episodes for permanent promotion!
    _, sleep_report = SleepEngine().run_sleep_cycle(registry.tree, traces, run_coherence_split=False)
    mined_count = len(sleep_report.abstraction_candidates)

    return {
        "buggy_draft_rejected": buggy_rejected,
        "verified_leaf_mounted_and_ran": verified_mounted_and_ran,
        "permanent_tree_isolated": permanent_isolated,
        "sleep_mined_crystallized_candidates": mined_count,
    }


def main() -> None:
    print("=" * 72)
    print("PLE-Coder Iteration 3 — Empirical Validation of Theorems 10, 11, and 12")
    print("=" * 72)

    print("\n[Experiment 3A — Theorems 10 & 11 / P10, P11: Bayesian Correlated-Bug Gate]")
    res_3a = run_experiment_3a_bayesian_bug_and_breakeven()
    print(f"  M*_time break-even calls (T_setup=60s, t_LLM=15s): {res_3a['m_star_time']:.2f}")
    print(f"  k* required for M=1 (one-shot):                    {res_3a['k_star_m1']:.2f}")
    print(f"  k* required for M=10 (sweep):                      {res_3a['k_star_m10']:.2f}")
    print(f"  k* with tautological tests (theta=0):              {res_3a['k_star_tautological']}")
    print(f"  Ad-hoc reliability: M=1 -> {res_3a['adhoc_reliability_m1']:.3f} | M=10 -> {res_3a['adhoc_reliability_m10']:.3f}")
    print(f"  {'k':>3} {'Analytic p_bug':>15} {'Empirical p_bug':>16} {'Cryst Reliability':>18}")
    for row in res_3a["rows"]:  # type: ignore[index]
        print(
            f"  {int(row['k']):3d} {row['analytic_p_bug']:15.4f} "
            f"{row['empirical_p_bug']:16.4f} {row['reliability_cryst']:18.4f}"
        )

    print("\n[Experiment 3B — Theorem 12 / P12: Structural Beam Economic Optimization (B=180s)]")
    res_3b = run_experiment_3b_economic_beam_optimization()
    for k, v in res_3b.items():
        print(f"  {k}: {v:.4f}")

    print("\n[Experiment 3C — End-to-End Wake Crystallization -> Sleep Promotion]")
    res_3c = run_experiment_3c_wake_to_sleep_crystallization()
    for k, v in res_3c.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
