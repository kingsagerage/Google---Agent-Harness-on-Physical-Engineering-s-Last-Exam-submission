"""Iteration 2 Empirical Validation Suite for PLE-Coder.

Empirically tests Predictions P7, P8, and P9 derived from Theorems 7, 8, and 9 in
`theory/iteration_2_contextual_routing_and_composition.md`.

Run directly via:
    py experiments/iteration_2_validation.py
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ple_coder.leaves.macros.imperial_electrical_check import build_imperial_electrical_check_macro
from ple_coder.sleep.sleep_engine import SleepEngine
from ple_coder.sleep.theory_metrics import (
    evaluate_macro_compilation,
    macro_compilation_reliability_ratio,
    prereq_closure_routing_gain,
    prereq_closure_token_savings,
    ps_hucb_regret_upper_bound,
)
from ple_coder.sleep.trace import EpisodeTrace, ToolStep
from ple_coder.tree.composition import resolve_prerequisite_closure
from ple_coder.tree.registry import SkillTreeRegistry
from ple_coder.tree.router import GreedyPriorRouter, PriorGuidedContextualHUCB
from ple_coder.tree.schema import LeafContract, ParamSpec, SkillNode, SkillTree

TREE_PATH = REPO_ROOT / "ple_coder" / "leaves" / "tree.json"


# ---------------------------------------------------------------------------
# Experiment 2A: Theorem 7 / P7 — Multi-Context PS-HUCB Jumpstart & Recovery
# ---------------------------------------------------------------------------

def _build_contextual_tree(
    depth: int = 4,
    b: int = 3,
) -> tuple[SkillTree, dict[str, dict[str, float]], dict[str, dict[str, float]]]:
    """Build a balanced b-ary tree (N=81) with 4 distinct contextual optimal paths.

    Returns `(tree, leaf_means_by_ctx, node_true_upper_by_ctx)` with Delta_sep >= 0.20.
    """
    contexts = {
        "mechanical": (0, 0, 0, 0),
        "electrical": (1, 1, 1, 1),
        "civil": (2, 2, 2, 2),
        "structural": (0, 1, 2, 0),
    }
    nodes: dict[str, SkillNode] = {}
    leaf_means_by_ctx: dict[str, dict[str, float]] = {c: {} for c in contexts}

    def build(node_id: str, parent_id: str | None, cur_depth: int, digits: tuple[int, ...]) -> None:
        if cur_depth == depth:
            for ctx, opt_digits in contexts.items():
                # Find first divergence depth from opt_digits
                div = None
                for d_idx, (a, b_d) in enumerate(zip(digits, opt_digits), start=1):
                    if a != b_d:
                        div = d_idx
                        break
                if div is None:
                    mu = 0.92
                else:
                    # Strictly separated subtree bands: depth 1 -> 0.12, depth 2 -> 0.34,
                    # depth 3 -> 0.56, depth 4 -> 0.70 (each well below next level's floor)
                    band = {1: 0.12, 2: 0.34, 3: 0.56, 4: 0.70}[div]
                    mu = band
                leaf_means_by_ctx[ctx][node_id] = mu
            nodes[node_id] = SkillNode(
                node_id=node_id,
                kind="leaf",
                title=f"Leaf {node_id}",
                summary=f"Skill leaf {node_id}.",
                parent_id=parent_id,
                callable_path="ple_coder.leaves.shared.unit_converter:run",
                contract=LeafContract(params=[ParamSpec(name="x", expected_type="float")]),
            )
            return

        cids = [f"{node_id}_{idx}" for idx in range(b)]
        nodes[node_id] = SkillNode(
            node_id=node_id,
            kind="branch",
            title=f"Branch {node_id}",
            summary=f"Abstraction branch {node_id}.",
            parent_id=parent_id,
            children=cids,
        )
        for idx, cid in enumerate(cids):
            build(cid, node_id, cur_depth + 1, digits + (idx,))

    build("root", None, 0, ())
    tree = SkillTree(root_id="root", nodes=nodes)

    # Precompute true subtree mean envelope (midpoint of [min, max] in subtree) for LLM prior models
    node_true_ref: dict[str, dict[str, float]] = {c: {} for c in contexts}

    def subtree_leaves(nid: str) -> list[str]:
        n = tree.get(nid)
        if n.is_leaf:
            return [nid]
        out: list[str] = []
        for cid in n.children:
            out.extend(subtree_leaves(cid))
        return out

    for nid in tree.nodes:
        lids = subtree_leaves(nid)
        for ctx in contexts:
            vals = [leaf_means_by_ctx[ctx][lid] for lid in lids]
            # Reference expected quality along optimal vs suboptimal subtrees
            node_true_ref[ctx][nid] = max(vals) if len(vals) == 1 else (0.5 * (min(vals) + max(vals)))

    return tree, leaf_means_by_ctx, node_true_ref


def run_experiment_2a_ps_hucb_contextual(
    horizon: int = 4000,
    n_seeds: int = 4,
) -> dict[str, float]:
    tree, leaf_means_by_ctx, node_true_ref = _build_contextual_tree(depth=4, b=3)
    ctx_list = list(leaf_means_by_ctx.keys())
    mu_star = 0.92

    # Deterministic small noise for calibrated prior (|p_0 - ref| <= 0.05)
    cal_noise_rng = random.Random(2026)
    cal_prior_table: dict[tuple[str, str], float] = {}
    adv_prior_table: dict[tuple[str, str], float] = {}
    for ctx in ctx_list:
        for nid in tree.nodes:
            ref = node_true_ref[ctx][nid]
            cal_prior_table[(nid, ctx)] = max(0.0, min(1.0, ref + cal_noise_rng.uniform(-0.04, 0.04)))
            # Adversarially inverted prior: high score on worst branches, low score on optimal path!
            adv_prior_table[(nid, ctx)] = max(0.0, min(1.0, 1.0 - ref))

    def cal_prior(nid: str, ctx: str) -> float:
        return cal_prior_table[(nid, ctx)]

    def adv_prior(nid: str, ctx: str) -> float:
        return adv_prior_table[(nid, ctx)]

    def uniform_prior(_nid: str, _ctx: str) -> float:
        return 0.5

    totals = {"cold_hucb": 0.0, "cal_ps_hucb": 0.0, "adv_ps_hucb": 0.0, "adv_greedy": 0.0}

    for seed in range(n_seeds):
        rng_ctx = random.Random(500 + seed)
        ctx_seq = [ctx_list[rng_ctx.randrange(len(ctx_list))] for _ in range(horizon)]

        routers = {
            "cold_hucb": PriorGuidedContextualHUCB(tree.clone(), uniform_prior, kappa=0.0, bias_bound=1.0),
            "cal_ps_hucb": PriorGuidedContextualHUCB(tree.clone(), cal_prior, kappa=4.0, bias_bound=0.08),
            "adv_ps_hucb": PriorGuidedContextualHUCB(tree.clone(), adv_prior, kappa=4.0, bias_bound=1.0),
        }
        greedy_adv = GreedyPriorRouter(tree.clone(), adv_prior)

        for name, router in routers.items():
            rng = random.Random(900 + seed)
            reg = 0.0
            for ctx in ctx_seq:
                dec = router.select_leaf(ctx)
                mu = leaf_means_by_ctx[ctx][dec.leaf_id]
                r = 1.0 if rng.random() < mu else 0.0
                router.update(ctx, dec.leaf_id, r)
                reg += mu_star - mu
            totals[name] += reg

        reg_g = 0.0
        for ctx in ctx_seq:
            dec = greedy_adv.select_leaf(ctx)
            mu = leaf_means_by_ctx[ctx][dec.leaf_id]
            reg_g += mu_star - mu
        totals["adv_greedy"] += reg_g

    avg = {k: v / n_seeds for k, v in totals.items()}
    thm7_bound = ps_hucb_regret_upper_bound(
        horizon=horizon,
        depth=4,
        branching_factor=3,
        delta_sep=0.20,
        kappa=4.0,
        prior_overhang=2.0,
        n_contexts=4,
    )
    return {
        "cold_hucb_regret": avg["cold_hucb"],
        "calibrated_ps_hucb_regret": avg["cal_ps_hucb"],
        "calibrated_speedup_vs_cold": avg["cold_hucb"] / max(1e-6, avg["cal_ps_hucb"]),
        "adversarial_ps_hucb_regret": avg["adv_ps_hucb"],
        "adversarial_greedy_regret": avg["adv_greedy"],
        "adversarial_recovery_ratio": avg["adv_greedy"] / max(1e-6, avg["adv_ps_hucb"]),
        "theorem7_upper_bound": thm7_bound,
    }


# ---------------------------------------------------------------------------
# Experiment 2B: Theorem 8 / P8 — Compositional Macro-Leaf Reliability & MDL Gate
# ---------------------------------------------------------------------------

def run_experiment_2b_macro_composition(n_trials: int = 20_000) -> dict[str, object]:
    eps_route = 0.06
    delta_glue = 0.085
    rng = random.Random(31415)

    chain_rows: list[dict[str, float]] = []
    for length in (2, 3, 4, 5):
        r_errs = [eps_route] * length
        g_errs = [delta_glue] * length
        analytic_ratio = macro_compilation_reliability_ratio(r_errs, g_errs)

        atom_ok = 0
        macro_ok = 0
        for _ in range(n_trials):
            # Step 1 shared by both atomic and macro
            step1_ok = (rng.random() >= eps_route) and (rng.random() >= delta_glue)
            if step1_ok:
                macro_ok += 1
                rest_ok = all(
                    (rng.random() >= eps_route) and (rng.random() >= delta_glue)
                    for _ in range(length - 1)
                )
                if rest_ok:
                    atom_ok += 1
        emp_ratio = macro_ok / max(1, atom_ok)
        chain_rows.append(
            {
                "length": float(length),
                "p_atom_emp": atom_ok / n_trials,
                "p_macro_emp": macro_ok / n_trials,
                "analytic_ratio": analytic_ratio,
                "empirical_ratio": emp_ratio,
            }
        )

    # Theorem 8.2 MDL compilation discrimination: frequent (35%) vs. rare (3%) L=3 chain
    dec_freq = evaluate_macro_compilation(
        chain_freq=0.35,
        expected_utility=0.85,
        route_errors=[eps_route] * 3,
        glue_errors=[delta_glue] * 3,
        dl_current_bits=12_000.0,
        delta_dl_macro_bits=600.0,
        n_tasks=29,
        complexity_scale=1e-3,
    )
    dec_rare = evaluate_macro_compilation(
        chain_freq=0.03,
        expected_utility=0.85,
        route_errors=[eps_route] * 3,
        glue_errors=[delta_glue] * 3,
        dl_current_bits=12_000.0,
        delta_dl_macro_bits=2500.0,
        n_tasks=29,
        complexity_scale=1e-2,
    )

    # Real 3-step CompositeMacroLeaf execution on PLE-Coder registry
    registry = SkillTreeRegistry.from_file(TREE_PATH)
    macro = build_imperial_electrical_check_macro()
    real_ok = macro.execute(
        registry,
        {
            "one_way_length_ft": 100.0,
            "current_a": 40.0,
            "conductor_area_mm2": 10.0,
            "system_voltage_v": 240.0,
            "phases": 1,
            "material": "copper",
            "max_drop_pct": 3.0,
        },
    )
    real_bad = macro.execute(
        registry,
        {
            "one_way_length_ft": 100.0,
            "current_a": 40.0,
            "conductor_area_mm2": 10.0,
            "system_voltage_v": 240.0,
            "phases": 2,  # Invalid phase count -> must propagate ContractError!
        },
    )

    # Sleep frequent chain mining over mock traces
    traces = []
    for i in range(4):
        tr = EpisodeTrace(session=f"s-{i}", task_id=f"t-{i}", instruction="Imperial feeder check")
        tr.steps.extend(
            [
                ToolStep(1, "leaf_run", target="shared.unit_converter", ok=True),
                ToolStep(2, "leaf_run", target="domains.electrical.voltage_drop", ok=True),
                ToolStep(3, "leaf_run", target="verify.safety_gate_checker", ok=True),
            ]
        )
        tr.safety_gate_passed = True
        tr.economic_utility = 0.88
        traces.append(tr)
    _, sleep_report = SleepEngine().run_sleep_cycle(registry.tree, traces, run_coherence_split=False)

    return {
        "chain_rows": chain_rows,
        "frequent_chain_compiled": dec_freq.compile_macro,
        "rare_chain_compiled": dec_rare.compile_macro,
        "real_macro_ok": real_ok.ok,
        "real_macro_gate_passed": bool(real_ok.final_output and real_ok.final_output["safety_gate_passed"]),
        "real_macro_bad_contract_error": (not real_bad.ok) and real_bad.contract_error,
        "mined_top_chain": sleep_report.chain_candidates[0].chain if sleep_report.chain_candidates else (),
    }


# ---------------------------------------------------------------------------
# Experiment 2C: Theorem 9 / P9 — Prerequisite DAG Closure Savings
# ---------------------------------------------------------------------------

def run_experiment_2c_prereq_closure(
    depth: int = 4,
    b: int = 3,
    eps_hop: float = 0.04,
    n_trials: int = 15_000,
) -> list[dict[str, float]]:
    # Build uniform-summary Depth-4 (N=81) tree where target leaf has r in {1, 2, 3} prerequisites
    base_tree, _, _ = _build_contextual_tree(depth=depth, b=b)
    # Standardize internal summary cost to exact uniform c_int across all internal branches
    target_len = 180
    for node in base_tree.branches():
        node.title = "Branch"
        prefix_len = len(f"{node.node_id}: {node.title} - ")
        node.summary = "x" * max(1, target_len - prefix_len)
    c_int = base_tree.get("root_0").summary_token_cost()

    leaves = base_tree.leaves()
    target_leaf = leaves[0]
    prereq_pool = [leaves[27].node_id, leaves[54].node_id, leaves[80].node_id]

    rng = random.Random(999)
    rows: list[dict[str, float]] = []

    for r in (1, 2, 3):
        t = base_tree.clone()
        # Chain prerequisites: target -> p0 -> p1 -> p2 (closure size == r)
        t.get(target_leaf.node_id).prerequisites = [prereq_pool[0]]
        for idx in range(r - 1):
            t.get(prereq_pool[idx]).prerequisites = [prereq_pool[idx + 1]]

        closure = resolve_prerequisite_closure(t, target_leaf.node_id)
        assert len(closure) == r

        # Measure exact internal branch inspection tokens: (r + 1) traversals vs 1 traversal
        def internal_tokens_for_leaf(lid: str) -> int:
            ancestors = t.path_to_root(lid)[:-1]  # all internal nodes on path
            # Levels 0..(depth-2) inspect b internal branches; depth-1 inspects leaf specs
            return sum(
                sum(t.get(cid).summary_token_cost() for cid in t.get(aid).children)
                for aid in ancestors[:-1]
            )

        repeated_int_tokens = internal_tokens_for_leaf(target_leaf.node_id) + sum(
            internal_tokens_for_leaf(pid) for pid in closure
        )
        closure_int_tokens = internal_tokens_for_leaf(target_leaf.node_id)
        observed_savings = repeated_int_tokens - closure_int_tokens
        analytic_savings = prereq_closure_token_savings(
            n_prereqs=r, depth=depth, branching_factor=b, c_int=c_int
        )

        # Monte Carlo routing success simulation
        p_hop = 1.0 - eps_hop
        once_ok = 0
        rep_ok = 0
        for _ in range(n_trials):
            target_reached = all(rng.random() < p_hop for _ in range(depth))
            if target_reached:
                once_ok += 1
                prereqs_reached = all(rng.random() < p_hop for _ in range(r * depth))
                if prereqs_reached:
                    rep_ok += 1
        emp_gain = once_ok / max(1, rep_ok)
        analytic_gain = prereq_closure_routing_gain(n_prereqs=r, depth=depth, eps_hop=eps_hop)

        rows.append(
            {
                "n_prereqs": float(r),
                "observed_token_savings": float(observed_savings),
                "analytic_token_savings": float(analytic_savings),
                "empirical_routing_gain": emp_gain,
                "analytic_routing_gain": analytic_gain,
            }
        )
    return rows


def main() -> None:
    print("=" * 72)
    print("PLE-Coder Iteration 2 — Empirical Validation of Theorems 7, 8, and 9")
    print("=" * 72)

    print("\n[Experiment 2A — Theorem 7 / Prediction P7: Multi-Context PS-HUCB (K_C=4, N=81)]")
    res_2a = run_experiment_2a_ps_hucb_contextual()
    for k, v in res_2a.items():
        print(f"  {k}: {v:.4f}")

    print("\n[Experiment 2B — Theorem 8 / Prediction P8: Macro-Leaf Composition & MDL Gate]")
    res_2b = run_experiment_2b_macro_composition()
    print(f"{'L':>3} {'P_atom':>9} {'P_macro':>9} {'Analytic':>10} {'Empirical':>10}")
    for row in res_2b["chain_rows"]:  # type: ignore[index]
        print(
            f"{int(row['length']):3d} {row['p_atom_emp']:9.4f} {row['p_macro_emp']:9.4f} "
            f"{row['analytic_ratio']:9.3f}x {row['empirical_ratio']:9.3f}x"
        )
    print(f"  frequent_chain_compiled: {res_2b['frequent_chain_compiled']}")
    print(f"  rare_chain_compiled:     {res_2b['rare_chain_compiled']}")
    print(f"  real_macro_ok:           {res_2b['real_macro_ok']} (gate={res_2b['real_macro_gate_passed']})")
    print(f"  real_macro_bad_contract: {res_2b['real_macro_bad_contract_error']}")
    print(f"  mined_top_chain:         {res_2b['mined_top_chain']}")

    print("\n[Experiment 2C — Theorem 9 / Prediction P9: Prerequisite DAG Closure (D=4, b=3)]")
    rows_2c = run_experiment_2c_prereq_closure()
    print(f"{'r':>3} {'Obs Tok Saved':>14} {'Thm9 Tok Saved':>15} {'Emp Gain':>10} {'Thm9 Gain':>10}")
    for row in rows_2c:
        print(
            f"{int(row['n_prereqs']):3d} {int(row['observed_token_savings']):14d} "
            f"{int(row['analytic_token_savings']):15d} "
            f"{row['empirical_routing_gain']:9.3f}x {row['analytic_routing_gain']:9.3f}x"
        )


if __name__ == "__main__":
    main()
