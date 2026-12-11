"""Error-driven Guardrail Distiller implementing Iteration 5 Theorems 15 and 17.

Diagnoses recurring failure signatures across failed Wake episodes, filters candidates via
Theorem 15.1's net-benefit gate, and structurally merges budgeted guardrail lessons into
exact Skill Tree nodes using Theorem 17's density-greedy knapsack packer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence

from ple_coder.sleep.theory_metrics import (
    BudgetedItem,
    guardrail_net_benefit,
    pack_budgeted_knapsack,
)
from ple_coder.sleep.trace import EpisodeTrace
from ple_coder.tree.schema import SkillTree, estimate_tokens


@dataclass(frozen=True)
class GuardrailLesson:
    lesson_id: str
    target_node_id: str
    failure_mode: str
    text: str
    token_cost: int
    occurrences: int
    mode_weight: float
    net_benefit: float


@dataclass
class DistillationResult:
    candidates: list[GuardrailLesson] = field(default_factory=list)
    injected_by_node: dict[str, list[GuardrailLesson]] = field(default_factory=dict)
    total_injected: int = 0


class GuardrailDistiller:
    """Mines structured failure modes from Wake traces and injects budgeted node lessons."""

    def __init__(
        self,
        max_lesson_tokens_per_node: int = 60,
        assumed_efficacy_gamma: float = 0.85,
        assumed_harm_psi: float = 0.0,
    ) -> None:
        self.max_lesson_tokens_per_node = max_lesson_tokens_per_node
        self.assumed_efficacy_gamma = assumed_efficacy_gamma
        self.assumed_harm_psi = assumed_harm_psi

    def diagnose_traces(
        self,
        tree: SkillTree,
        traces: Sequence[EpisodeTrace],
    ) -> list[GuardrailLesson]:
        """Extract recurring failure signatures from failed or contract-errored Wake traces."""
        if not traces:
            return []

        n_total = len(traces)
        n_failed = sum(1 for t in traces if not t.safety_gate_passed)
        curr_fail_rate = n_failed / n_total

        # Map (lesson_id) -> (target_node_id, failure_mode, text, set of task_ids)
        buckets: dict[str, tuple[str, str, str, set[str]]] = {}

        def _record(lid: str, target_nid: str, mode: str, text: str, tid: str) -> None:
            resolved_target = target_nid if target_nid in tree.nodes else tree.root_id
            if lid not in buckets:
                buckets[lid] = (resolved_target, mode, text, set())
            buckets[lid][3].add(tid)

        for trace in traces:
            if trace.safety_gate_passed and trace.contract_errors == 0:
                continue

            invoked = set(trace.invoked_leaves)

            # 1. Skipped safety gate before finishing
            if not trace.safety_gate_passed and "verify.safety_gate_checker" not in invoked:
                _record(
                    "guard:require_safety_gate",
                    tree.root_id,
                    "skipped_safety_gate",
                    "Always run verify.safety_gate_checker on all hard limits before finish.",
                    trace.task_id,
                )

            # 2. ContractError on valid leaves vs. hallucinated/unknown leaf IDs (Theorem 19.2)
            for step in trace.steps:
                if step.action == "leaf_run" and step.contract_error and step.target:
                    lid = step.target
                    if lid.startswith("task_local."):
                        # Temporary episode-only leaf; do not pollute permanent root with transient IDs.
                        continue
                    if lid not in tree.nodes:
                        # Single canonical routing guardrail — zero bogus leaf-name pollution on root!
                        _record(
                            "guard:no_hallucinated_leaf_id",
                            tree.root_id,
                            "hallucinated_leaf_id",
                            "Never guess leaf_id; call tree_inspect on the target branch before leaf_run.",
                            trace.task_id,
                        )
                    else:
                        _record(
                            f"guard:contract:{lid}",
                            lid,
                            f"contract_error:{lid}",
                            f"Inspect {lid} contract units/ranges before calling; validate positive finite inputs.",
                            trace.task_id,
                        )

            # 3. Missing prerequisite unit conversion before domain physics solver
            if not trace.safety_gate_passed:
                for lid in invoked:
                    if lid in tree.nodes and "shared.unit_converter" in tree.get(lid).prerequisites:
                        if "shared.unit_converter" not in invoked:
                            _record(
                                f"guard:units:{lid}",
                                lid,
                                f"missing_unit_conversion:{lid}",
                                f"Convert imperial/mixed inputs via shared.unit_converter before calling {lid}.",
                                trace.task_id,
                            )

                # 4. Raw file reads of CSV/DXF instead of deterministic modality leaves
                for step in trace.steps:
                    if step.action == "read_file":
                        low = step.target.lower()
                        if low.endswith(".csv") and "shared.csv_schedule_auditor" not in invoked:
                            _record(
                                "guard:use_csv_auditor",
                                "shared",
                                "raw_csv_read",
                                "Use shared.csv_schedule_auditor for CSV schedules instead of raw read_file.",
                                trace.task_id,
                            )
                        elif low.endswith(".dxf") and "shared.dxf_geometry_inspector" not in invoked:
                            _record(
                                "guard:use_dxf_inspector",
                                "shared",
                                "raw_dxf_read",
                                "Use shared.dxf_geometry_inspector for DXF CAD/clash audits instead of raw read_file.",
                                trace.task_id,
                            )

        lessons: list[GuardrailLesson] = []
        for lid, (target_nid, mode, text, task_ids) in buckets.items():
            occ = len(task_ids)
            w_mode = occ / n_total
            benefit = guardrail_net_benefit(
                gamma=self.assumed_efficacy_gamma,
                mode_weight=w_mode,
                false_alarm_psi=self.assumed_harm_psi,
                current_fail_rate=curr_fail_rate,
            )
            if benefit <= 0.0:
                continue
            lessons.append(
                GuardrailLesson(
                    lesson_id=lid,
                    target_node_id=target_nid,
                    failure_mode=mode,
                    text=text,
                    token_cost=estimate_tokens(text),
                    occurrences=occ,
                    mode_weight=w_mode,
                    net_benefit=benefit,
                )
            )

        lessons.sort(key=lambda item: (-item.net_benefit / max(1, item.token_cost), item.lesson_id))
        return lessons

    def distill_and_inject(
        self,
        tree: SkillTree,
        traces: Sequence[EpisodeTrace],
    ) -> tuple[SkillTree, DistillationResult]:
        """Diagnose failures, pack per-node lessons under Theorem 17 budget, and structurally merge."""
        candidates = self.diagnose_traces(tree, traces)
        updated = tree.clone()
        result = DistillationResult(candidates=candidates)

        by_node: dict[str, list[GuardrailLesson]] = {}
        for lesson in candidates:
            by_node.setdefault(lesson.target_node_id, []).append(lesson)

        for nid, node_lessons in by_node.items():
            node = updated.get(nid)
            existing_set = set(node.guardrail_lessons)
            used_tokens = node.lesson_token_cost()
            remaining_budget = max(0, self.max_lesson_tokens_per_node - used_tokens)

            new_lessons = [l for l in node_lessons if l.text not in existing_set]
            if not new_lessons or remaining_budget <= 0:
                continue

            lesson_by_id = {l.lesson_id: l for l in new_lessons}
            items = [
                BudgetedItem(item_id=l.lesson_id, value=l.net_benefit, token_cost=l.token_cost)
                for l in new_lessons
            ]
            selected_items, _, _ = pack_budgeted_knapsack(items, token_budget=remaining_budget)
            chosen = [lesson_by_id[it.item_id] for it in selected_items]
            if chosen:
                for l in chosen:
                    node.guardrail_lessons.append(l.text)
                result.injected_by_node[nid] = chosen
                result.total_injected += len(chosen)

        updated.validate_structure()
        return updated, result
