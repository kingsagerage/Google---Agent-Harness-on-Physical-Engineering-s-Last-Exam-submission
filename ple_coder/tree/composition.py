"""Compositional leaf chains (Theorem 8) and prerequisite DAG closure (Theorem 9)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Callable, Sequence

from ple_coder.sleep.trace import EpisodeTrace
from ple_coder.tree.schema import SkillTree

if TYPE_CHECKING:
    from ple_coder.tree.registry import LeafExecutionResult, SkillTreeRegistry


# ---------------------------------------------------------------------------
# Theorem 9: Topological Prerequisite DAG Closure
# ---------------------------------------------------------------------------

def resolve_prerequisite_closure(tree: SkillTree, leaf_id: str) -> list[str]:
    """Return all prerequisite leaves of `leaf_id` in deterministic topological execution order.

    Raises ValueError if any prerequisite is missing, not a leaf, or forms a dependency cycle.
    """
    target = tree.get(leaf_id)
    if not target.is_leaf:
        raise ValueError(f"resolve_prerequisite_closure expects a leaf, got branch {leaf_id!r}")

    ordered: list[str] = []
    visiting: set[str] = set()
    visited: set[str] = set()

    def dfs(nid: str) -> None:
        if nid in visited:
            return
        if nid in visiting:
            raise ValueError(f"Cyclic prerequisite dependency detected involving {nid!r}")
        visiting.add(nid)
        node = tree.get(nid)
        if not node.is_leaf:
            raise ValueError(f"Prerequisite {nid!r} must be an executable leaf")
        for prereq_id in node.prerequisites:
            dfs(prereq_id)
        visiting.remove(nid)
        visited.add(nid)
        if nid != leaf_id:
            ordered.append(nid)

    dfs(leaf_id)
    return ordered


# ---------------------------------------------------------------------------
# Theorem 8: Deterministic Composite Macro-Leaf Pipelines (Zero Internal Glue)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class MacroLeafStep:
    """Single deterministic step inside a compiled CompositeMacroLeaf pipeline."""

    leaf_id: str
    output_key: str
    arg_builder: Callable[[dict[str, Any], dict[str, dict[str, Any]]], dict[str, Any]]


@dataclass(frozen=True)
class MacroExecutionResult:
    ok: bool
    macro_id: str
    outputs_by_step: dict[str, dict[str, Any]]
    final_output: dict[str, Any] | None = None
    failed_step: str | None = None
    error: str | None = None
    contract_error: bool = False


class CompositeMacroLeaf:
    """Compiled multi-step leaf chain executing internal handoffs deterministically in Python.

    Eliminates intermediate LLM routing and argument-transcription errors (delta_glue = 0
    for k >= 2, Theorem 8) while preserving Theorem 2's strict ContractError refusal across
    every constituent leaf.
    """

    def __init__(
        self,
        macro_id: str,
        steps: Sequence[MacroLeafStep],
        final_formatter: Callable[[dict[str, Any], dict[str, dict[str, Any]]], dict[str, Any]] | None = None,
    ) -> None:
        if len(steps) < 2:
            raise ValueError("CompositeMacroLeaf requires at least 2 chained leaf steps")
        self.macro_id = macro_id
        self.steps = list(steps)
        self.final_formatter = final_formatter

    def execute(self, registry: SkillTreeRegistry, entry_args: dict[str, Any]) -> MacroExecutionResult:
        step_outputs: dict[str, dict[str, Any]] = {}
        last_output: dict[str, Any] | None = None

        for step in self.steps:
            try:
                leaf_args = step.arg_builder(entry_args, step_outputs)
            except Exception as exc:
                return MacroExecutionResult(
                    ok=False,
                    macro_id=self.macro_id,
                    outputs_by_step=step_outputs,
                    failed_step=step.output_key,
                    error=f"Argument mapping failed at {step.output_key}: {exc}",
                    contract_error=True,
                )

            res: LeafExecutionResult = registry.run_leaf(step.leaf_id, leaf_args)
            if not res.ok:
                return MacroExecutionResult(
                    ok=False,
                    macro_id=self.macro_id,
                    outputs_by_step=step_outputs,
                    failed_step=step.output_key,
                    error=res.error,
                    contract_error=res.contract_error,
                )
            assert res.output is not None
            step_outputs[step.output_key] = res.output
            last_output = res.output

        final = (
            self.final_formatter(entry_args, step_outputs)
            if self.final_formatter is not None
            else last_output
        )
        return MacroExecutionResult(
            ok=True,
            macro_id=self.macro_id,
            outputs_by_step=step_outputs,
            final_output=final,
        )


# ---------------------------------------------------------------------------
# Sleep-Phase Frequent Leaf-Chain Miner (Feeds Theorem 8.2 Compilation Gate)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class LeafChainCandidate:
    """A recurring ordered leaf sequence mined across Wake traces."""

    chain: tuple[str, ...]
    occurrences: int
    chain_freq: float
    task_ids: list[str]
    mean_reward: float

    @property
    def length(self) -> int:
        return len(self.chain)


def mine_frequent_leaf_chains(
    traces: Sequence[EpisodeTrace],
    min_length: int = 2,
    max_length: int = 4,
    min_support: int = 2,
) -> list[LeafChainCandidate]:
    """Mine recurring contiguous successful `leaf_run` chains across distinct Wake episodes."""
    if not traces or min_length < 2 or max_length < min_length:
        return []

    n_traces = len(traces)
    buckets: dict[tuple[str, ...], dict[str, float]] = {}

    for trace in traces:
        seq = [
            step.target
            for step in trace.steps
            if step.action == "leaf_run" and step.ok and step.target
        ]
        # Extract unique contiguous n-grams within this task trace
        seen_in_task: set[tuple[str, ...]] = set()
        for length in range(min_length, min(max_length, len(seq)) + 1):
            for i in range(0, len(seq) - length + 1):
                gram = tuple(seq[i : i + length])
                # Skip trivial self-loops (same leaf repeated identically)
                if len(set(gram)) < 2:
                    continue
                seen_in_task.add(gram)
        for gram in seen_in_task:
            buckets.setdefault(gram, {})[trace.task_id] = trace.reward

    candidates: list[LeafChainCandidate] = []
    for chain, task_rewards in buckets.items():
        if len(task_rewards) < min_support:
            continue
        tids = sorted(task_rewards.keys())
        mean_r = sum(task_rewards.values()) / len(task_rewards)
        candidates.append(
            LeafChainCandidate(
                chain=chain,
                occurrences=len(tids),
                chain_freq=len(tids) / n_traces,
                task_ids=tids,
                mean_reward=mean_r,
            )
        )

    # Sort by highest expected frequency * length (Theorem 8.2 priority proxy)
    candidates.sort(key=lambda c: (-c.chain_freq * (c.length - 1), -c.mean_reward, c.chain))
    return candidates
