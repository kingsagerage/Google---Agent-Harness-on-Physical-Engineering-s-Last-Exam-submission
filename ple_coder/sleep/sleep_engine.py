"""Sleep-phase offline engine: credit assignment, tree shaping, coherence splitting,
parameterized AST abstraction mining (Theorem 6), and MDL/Empirical-Bernstein gating.
"""

from __future__ import annotations

import ast
import copy
import hashlib
import zlib
from dataclasses import dataclass, field
from typing import Callable, Sequence

from ple_coder.sleep.guardrail_distiller import DistillationResult, GuardrailDistiller
from ple_coder.sleep.theory_metrics import (
    AblationDecision,
    abstraction_dl_savings,
    adaptive_paired_lcb,
    certified_generalization_score,
    evaluate_paired_mutation,
    max_mdl_evolution_steps,
    max_tree_dl_ceiling,
    min_reuse_threshold_m_star,
    paired_effective_correlation,
)
from ple_coder.sleep.trace import EpisodeTrace
from ple_coder.tree.composition import LeafChainCandidate, mine_frequent_leaf_chains
from ple_coder.tree.router import shape_overloaded_branch, split_incoherent_branch
from ple_coder.tree.schema import SkillNode, SkillTree

_PRESERVED_BUILTINS = {
    "abs", "min", "max", "sum", "len", "round", "pow", "float", "int", "bool", "str", "math",
}


class ParameterizedASTNormalizer(ast.NodeTransformer):
    """Alpha-renames arguments/locals and abstracts non-trivial numeric constants into placeholders.

    Allows DreamCoder/ReGAL-style Sleep mining to unify structurally identical engineering
    routines written across different tasks even when variable names or hardcoded constants
    (e.g., 240V vs. 480V, copper vs. aluminum constants) differ.
    """

    def __init__(self, abstract_constants: bool = True) -> None:
        self.abstract_constants = abstract_constants
        self._var_map: dict[str, str] = {}
        self._const_idx = 0
        self.extracted_constants: list[float] = []

    def _map_var(self, name: str) -> str:
        if name in _PRESERVED_BUILTINS:
            return name
        if name not in self._var_map:
            self._var_map[name] = f"v_{len(self._var_map)}"
        return self._var_map[name]

    def normalize_function(self, func: ast.FunctionDef) -> tuple[str, list[float]]:
        cloned = copy.deepcopy(func)
        # Strip leading docstring if present
        if (
            cloned.body
            and isinstance(cloned.body[0], ast.Expr)
            and isinstance(cloned.body[0].value, ast.Constant)
            and isinstance(cloned.body[0].value.value, str)
        ):
            cloned.body = cloned.body[1:]

        cloned.name = "fn"
        for arg in cloned.args.args:
            arg.arg = self._map_var(arg.arg)
            arg.annotation = None
        cloned.returns = None

        transformed = self.visit(cloned)
        dump = ast.dump(transformed, include_attributes=False)
        return dump, list(self.extracted_constants)

    def visit_Name(self, node: ast.Name) -> ast.AST:
        node.id = self._map_var(node.id)
        return node

    def visit_Constant(self, node: ast.Constant) -> ast.AST:
        if (
            self.abstract_constants
            and isinstance(node.value, (int, float))
            and not isinstance(node.value, bool)
            and node.value not in (0, 1, 2, -1)
        ):
            self.extracted_constants.append(float(node.value))
            placeholder = f"__CONST_{self._const_idx}__"
            self._const_idx += 1
            return ast.Name(id=placeholder, ctx=ast.Load())
        return node


def _compressed_bits(text: str) -> float:
    return 8.0 * len(zlib.compress(text.encode("utf-8"), level=9))


@dataclass(frozen=True)
class AbstractionCandidate:
    """A recurring parameterized Python function pattern mined across multiple Wake traces."""

    fingerprint: str
    function_name: str
    arg_names: list[str]
    occurrences: int
    task_ids: list[str]
    sample_source: str
    parameterized: bool = True
    mean_routine_bits: float = 0.0
    m_star_threshold: float = 0.0
    estimated_delta_dl_bits: float = 0.0
    passes_m_star: bool = False


@dataclass(frozen=True)
class PairedBernsteinAudit:
    """Theorem 5.2 & Corollary 5.3 paired variance-reduction & regime-optimal LCB diagnostic."""

    mean_gain: float
    bernstein_lcb: float
    bound_method: str
    rho_eff: float
    variance_reduction_factor: float


@dataclass
class SleepReport:
    updated_nodes: int = 0
    shaped_branches: list[str] = field(default_factory=list)
    coherence_splits: list[tuple[str, float]] = field(default_factory=list)
    abstraction_candidates: list[AbstractionCandidate] = field(default_factory=list)
    chain_candidates: list[LeafChainCandidate] = field(default_factory=list)
    guardrail_result: DistillationResult | None = None
    mutation_decisions: list[tuple[str, AblationDecision]] = field(default_factory=list)


@dataclass
class ClosedLoopEvolutionReport:
    final_tree: SkillTree
    accepted_steps: int
    rounds_run: int
    converged: bool
    cycles_detected: int
    initial_g: float
    final_g: float
    theorem16_max_steps: int
    theorem16_dl_ceiling: float
    max_observed_dl: float
    history: list[dict[str, object]] = field(default_factory=list)


class SleepEngine:
    """Offline Wake-Sleep structural optimizer for PLE-Coder (Option 1 + Iteration 1 Theory)."""

    def __init__(
        self,
        b_max: int = 5,
        target_group_size: int = 3,
        mdl_delta: float = 0.05,
        complexity_scale: float = 1e-4,
        max_single_task_regression: float = 0.05,
        coherence_variance_threshold: float = 0.04,
        abstraction_alpha_overhead: float = 1.25,
        abstraction_contract_bits: float = 120.0,
        abstraction_call_bits: float = 64.0,
    ) -> None:
        self.b_max = b_max
        self.target_group_size = target_group_size
        self.mdl_delta = mdl_delta
        self.complexity_scale = complexity_scale
        self.max_single_task_regression = max_single_task_regression
        self.coherence_variance_threshold = coherence_variance_threshold
        self.abstraction_alpha_overhead = abstraction_alpha_overhead
        self.abstraction_contract_bits = abstraction_contract_bits
        self.abstraction_call_bits = abstraction_call_bits

    def assign_credit(self, tree: SkillTree, traces: Sequence[EpisodeTrace]) -> tuple[SkillTree, int]:
        """Backpropagate safety-gated episode rewards R = S_x * U_x along every traversed path."""
        updated = tree.clone()
        touched: set[str] = set()

        for trace in traces:
            reward = trace.reward
            passed = trace.safety_gate_passed
            credit_nodes: set[str] = set()
            for nid in list(trace.traversed_nodes) + list(trace.invoked_leaves):
                if nid in updated.nodes:
                    credit_nodes.update(updated.path_to_root(nid))
            for nid in credit_nodes:
                updated.nodes[nid].stats.record(reward=reward, passed=passed)
                touched.add(nid)

        return updated, len(touched)

    def shape_tree(self, tree: SkillTree) -> tuple[SkillTree, list[str]]:
        """Enforce Theorem 1's optimal branching cap (b <= b_max, target group size ~ 3)."""
        current = tree.clone()
        shaped: list[str] = []
        for _ in range(len(current.nodes) + 1):
            overloaded = current.overloaded_branches(b_max=self.b_max)
            if not overloaded:
                break
            for bid in overloaded:
                current = shape_overloaded_branch(
                    current,
                    branch_id=bid,
                    b_max=self.b_max,
                    target_group_size=self.target_group_size,
                )
                shaped.append(bid)
        return current, shaped

    def enforce_branch_coherence(
        self,
        tree: SkillTree,
        min_visits_per_child: int = 3,
    ) -> tuple[SkillTree, list[tuple[str, float]]]:
        """Enforce Theorem 5.1 coherence splitting on branches with high reward dispersion."""
        current = tree.clone()
        splits: list[tuple[str, float]] = []
        branch_ids = [b.node_id for b in current.branches() if b.node_id != current.root_id]
        for bid in branch_ids:
            if bid not in current.nodes:
                continue
            updated, delta_var = split_incoherent_branch(
                current,
                branch_id=bid,
                min_visits_per_child=min_visits_per_child,
                variance_threshold=self.coherence_variance_threshold,
            )
            if delta_var > 0.0:
                current = updated
                splits.append((bid, delta_var))
        return current, splits

    def mine_abstraction_candidates(
        self,
        traces: Sequence[EpisodeTrace],
        min_occurrences: int = 2,
        parameterized: bool = True,
    ) -> list[AbstractionCandidate]:
        """DreamCoder/ReGAL-inspired parameterized AST miner with Theorem 6 m* screening."""
        buckets: dict[str, dict[str, object]] = {}

        for trace in traces:
            for script in trace.ad_hoc_scripts:
                if not script.path.endswith(".py"):
                    continue
                try:
                    module = ast.parse(script.code)
                except SyntaxError:
                    continue
                for node in module.body:
                    if not isinstance(node, ast.FunctionDef):
                        continue
                    source_seg = ast.get_source_segment(script.code, node) or script.code
                    if parameterized:
                        norm = ParameterizedASTNormalizer(abstract_constants=True)
                        canonical_ast, _ = norm.normalize_function(node)
                    else:
                        canonical_ast = ast.dump(
                            ast.Module(body=node.body, type_ignores=[]), include_attributes=False
                        )
                    arg_names = [a.arg for a in node.args.args]
                    sig = f"arity={len(arg_names)}::{canonical_ast}"
                    fp = hashlib.sha256(sig.encode("utf-8")).hexdigest()[:16]

                    entry = buckets.setdefault(
                        fp,
                        {
                            "name": node.name,
                            "args": arg_names,
                            "tasks": {},
                            "sample": source_seg,
                        },
                    )
                    # Record routine bit-length per unique task_id
                    tasks_map: dict[str, float] = entry["tasks"]  # type: ignore[assignment]
                    tasks_map[trace.task_id] = _compressed_bits(source_seg)

        candidates: list[AbstractionCandidate] = []
        for fp, info in buckets.items():
            tasks_map = info["tasks"]  # type: ignore[assignment]
            task_ids = sorted(tasks_map.keys())
            m = len(task_ids)
            if m < min_occurrences:
                continue
            routine_bits_list = [tasks_map[tid] for tid in task_ids]
            mean_bits = sum(routine_bits_list) / m
            m_star = min_reuse_threshold_m_star(
                routine_bits=mean_bits,
                call_bits=self.abstraction_call_bits,
                alpha_overhead=self.abstraction_alpha_overhead,
                contract_bits=self.abstraction_contract_bits,
            )
            est_abs_bits = self.abstraction_alpha_overhead * mean_bits + self.abstraction_contract_bits
            delta_dl = abstraction_dl_savings(
                routine_bits_list=routine_bits_list,
                abstracted_bits=est_abs_bits,
                call_bits=self.abstraction_call_bits,
            )
            candidates.append(
                AbstractionCandidate(
                    fingerprint=fp,
                    function_name=str(info["name"]),
                    arg_names=list(info["args"]),  # type: ignore[arg-type]
                    occurrences=m,
                    task_ids=task_ids,
                    sample_source=str(info["sample"]),
                    parameterized=parameterized,
                    mean_routine_bits=mean_bits,
                    m_star_threshold=m_star,
                    estimated_delta_dl_bits=delta_dl,
                    passes_m_star=(m > m_star) and (delta_dl > 0.0),
                )
            )
        candidates.sort(key=lambda c: (-int(c.passes_m_star), -c.estimated_delta_dl_bits, -c.occurrences, c.function_name))
        return candidates

    def audit_paired_bernstein(
        self,
        rewards_current: Sequence[float],
        rewards_candidate: Sequence[float],
        alpha: float = 0.05,
        range_width: float = 2.0,
    ) -> PairedBernsteinAudit:
        """Compute Theorem 5.2 paired correlation, VRF, and Corollary 5.3 regime-optimal LCB."""
        diffs = [float(c) - float(b) for b, c in zip(rewards_current, rewards_candidate)]
        mean_gain = sum(diffs) / len(diffs)
        lcb, method = adaptive_paired_lcb(diffs, alpha=alpha, range_width=range_width)
        rho = paired_effective_correlation(rewards_current, rewards_candidate)
        vrf = 1.0 / max(1e-6, 1.0 - rho)
        return PairedBernsteinAudit(
            mean_gain=mean_gain,
            bernstein_lcb=lcb,
            bound_method=method,
            rho_eff=rho,
            variance_reduction_factor=vrf,
        )

    def propose_add_leaf(self, tree: SkillTree, parent_id: str, leaf: SkillNode) -> SkillTree:
        """Return a candidate tree with a new leaf attached under parent_id (shaped if needed)."""
        if not leaf.is_leaf:
            raise ValueError("propose_add_leaf expects a leaf SkillNode")
        candidate = tree.clone()
        parent = candidate.get(parent_id)
        if parent.is_leaf:
            raise ValueError(f"Cannot attach child under leaf {parent_id!r}")
        if leaf.node_id in candidate.nodes:
            raise ValueError(f"Node {leaf.node_id!r} already exists in tree")

        new_leaf = SkillNode.from_dict(leaf.to_dict())
        new_leaf.parent_id = parent_id
        candidate.nodes[new_leaf.node_id] = new_leaf
        parent.children.append(new_leaf.node_id)
        candidate.validate_structure()
        shaped, _ = self.shape_tree(candidate)
        return shaped

    def propose_prune_leaf(self, tree: SkillTree, leaf_id: str) -> SkillTree:
        """Return a candidate tree with an underperforming/harmful leaf removed."""
        candidate = tree.clone()
        node = candidate.get(leaf_id)
        if not node.is_leaf or node.parent_id is None:
            raise ValueError(f"Cannot prune non-leaf or root node {leaf_id!r}")
        parent = candidate.get(node.parent_id)
        parent.children = [c for c in parent.children if c != leaf_id]
        del candidate.nodes[leaf_id]
        candidate.validate_structure()
        return candidate

    def commit_or_reject_mutation(
        self,
        current_tree: SkillTree,
        candidate_tree: SkillTree,
        rewards_current: Sequence[float],
        rewards_candidate: Sequence[float],
        current_sources: dict[str, str] | None = None,
        candidate_sources: dict[str, str] | None = None,
        require_bernstein_lcb_above: float | None = None,
        bernstein_alpha: float = 0.05,
    ) -> tuple[SkillTree, AblationDecision]:
        """Apply Theorem 3 MDL Gate + optional Theorem 5.2 Empirical-Bernstein LCB gate."""
        dl_curr = current_tree.description_length_bits(current_sources)
        dl_cand = candidate_tree.description_length_bits(candidate_sources)
        decision = evaluate_paired_mutation(
            rewards_current=rewards_current,
            rewards_candidate=rewards_candidate,
            dl_current_bits=dl_curr,
            dl_candidate_bits=dl_cand,
            delta=self.mdl_delta,
            complexity_scale=self.complexity_scale,
            max_single_task_regression=self.max_single_task_regression,
        )
        if decision.accepted and require_bernstein_lcb_above is not None and len(rewards_current) >= 2:
            # Because min_diff >= -max_single_task_regression passed above, effective range for
            # non-regressing candidates is bounded by 1 + max_single_task_regression when auditing
            # safety-guarded policies, or 2.0 unconditionally.
            audit = self.audit_paired_bernstein(
                rewards_current, rewards_candidate, alpha=bernstein_alpha, range_width=2.0
            )
            if audit.bernstein_lcb <= require_bernstein_lcb_above:
                decision = AblationDecision(
                    accepted=False,
                    mean_gain=decision.mean_gain,
                    min_diff=decision.min_diff,
                    delta_dl_bits=decision.delta_dl_bits,
                    delta_generalization_score=decision.delta_generalization_score,
                    reason=(
                        f"Rejected by paired LCB ({audit.bound_method}) gate: "
                        f"LCB={audit.bernstein_lcb:.4f} <= {require_bernstein_lcb_above:.4f} "
                        f"(rho_eff={audit.rho_eff:.2f})"
                    ),
                )
        return (candidate_tree if decision.accepted else current_tree), decision

    def run_sleep_cycle(
        self,
        tree: SkillTree,
        traces: Sequence[EpisodeTrace],
        run_coherence_split: bool = True,
        distill_guardrails: bool = False,
        guardrail_distiller: GuardrailDistiller | None = None,
    ) -> tuple[SkillTree, SleepReport]:
        """Run one offline Sleep cycle: credit -> coherence -> shaping -> mining -> optional guardrails."""
        report = SleepReport()
        credited, touched = self.assign_credit(tree, traces)
        report.updated_nodes = touched

        current = credited
        if run_coherence_split:
            current, splits = self.enforce_branch_coherence(current)
            report.coherence_splits = splits

        shaped, shaped_ids = self.shape_tree(current)
        report.shaped_branches = shaped_ids
        report.abstraction_candidates = self.mine_abstraction_candidates(traces, parameterized=True)
        report.chain_candidates = mine_frequent_leaf_chains(traces)

        if distill_guardrails:
            distiller = guardrail_distiller or GuardrailDistiller()
            shaped, g_res = distiller.distill_and_inject(shaped, traces)
            report.guardrail_result = g_res

        return shaped, report

    def run_closed_loop_evolution(
        self,
        initial_tree: SkillTree,
        proposer: Callable[[SkillTree, int], list[tuple[str, SkillTree]]],
        evaluator: Callable[[SkillTree], Sequence[float]],
        min_step_eta: float = 0.005,
        max_rounds: int = 25,
    ) -> ClosedLoopEvolutionReport:
        """Theorem 16 eta-monotone Lyapunov closed-loop MDL evolution guaranteeing finite convergence."""
        if min_step_eta <= 0.0:
            raise ValueError("min_step_eta must be > 0")

        current = initial_tree.clone()
        curr_rewards = list(evaluator(current))
        n_tasks = len(curr_rewards)
        curr_dl = current.description_length_bits()
        init_g = certified_generalization_score(
            empirical_reward=sum(curr_rewards) / n_tasks,
            dl_bits=curr_dl,
            n_tasks=n_tasks,
            delta=self.mdl_delta,
            complexity_scale=self.complexity_scale,
        )
        curr_g = init_g

        t_max = max_mdl_evolution_steps(init_g, min_step_eta=min_step_eta)
        dl_ceiling = max_tree_dl_ceiling(
            init_g, n_tasks=n_tasks, delta=self.mdl_delta, complexity_scale=self.complexity_scale
        )

        def _tree_hash(t: SkillTree) -> str:
            canonical = {
                nid: {k: v for k, v in t.nodes[nid].to_dict().items() if k != "stats"}
                for nid in sorted(t.nodes.keys())
            }
            return hashlib.sha256(str(canonical).encode("utf-8")).hexdigest()[:16]

        visited: set[str] = {_tree_hash(current)}
        max_dl = curr_dl
        accepted_steps = 0
        cycles = 0
        converged = False
        history: list[dict[str, object]] = [
            {"round": 0, "label": "init", "g_score": curr_g, "dl_bits": curr_dl, "accepted": True}
        ]

        rounds_run = 0
        for r in range(1, max_rounds + 1):
            rounds_run = r
            candidates = proposer(current, r)
            best_choice: tuple[str, SkillTree, Sequence[float], float, float] | None = None

            for label, cand_tree in candidates:
                cand_rewards = list(evaluator(cand_tree))
                cand_dl = cand_tree.description_length_bits()
                dec = evaluate_paired_mutation(
                    rewards_current=curr_rewards,
                    rewards_candidate=cand_rewards,
                    dl_current_bits=curr_dl,
                    dl_candidate_bits=cand_dl,
                    delta=self.mdl_delta,
                    complexity_scale=self.complexity_scale,
                    max_single_task_regression=self.max_single_task_regression,
                )
                if dec.accepted and dec.delta_generalization_score >= min_step_eta:
                    if best_choice is None or dec.delta_generalization_score > best_choice[4]:
                        best_choice = (
                            label,
                            cand_tree,
                            cand_rewards,
                            cand_dl,
                            dec.delta_generalization_score,
                        )

            if best_choice is None:
                converged = True
                break

            label, next_tree, next_rewards, next_dl, delta_g = best_choice
            h = _tree_hash(next_tree)
            if h in visited:
                cycles += 1
            visited.add(h)

            current = next_tree
            curr_rewards = list(next_rewards)
            curr_dl = next_dl
            curr_g += delta_g
            max_dl = max(max_dl, curr_dl)
            accepted_steps += 1
            history.append(
                {
                    "round": r,
                    "label": label,
                    "g_score": curr_g,
                    "delta_g": delta_g,
                    "dl_bits": curr_dl,
                    "accepted": True,
                }
            )

        return ClosedLoopEvolutionReport(
            final_tree=current,
            accepted_steps=accepted_steps,
            rounds_run=rounds_run,
            converged=converged,
            cycles_detected=cycles,
            initial_g=init_g,
            final_g=curr_g,
            theorem16_max_steps=t_max,
            theorem16_dl_ceiling=dl_ceiling,
            max_observed_dl=max_dl,
            history=history,
        )
