"""Local multi-task Wake -> Verify -> Sleep batch runner (`DevSuiteRunner`) for PLE development."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Sequence

from ple_coder.harness.agent import PLECoderAgent, SolveResult
from ple_coder.harness.llm_client import LLMClient
from ple_coder.protocol import LocalWorkspaceBridge, TaskMessage
from ple_coder.sleep.guardrail_distiller import GuardrailDistiller
from ple_coder.sleep.sleep_engine import SleepEngine, SleepReport
from ple_coder.sleep.theory_metrics import certified_generalization_score
from ple_coder.sleep.trace import EpisodeTrace
from ple_coder.tree.registry import SkillTreeRegistry
from ple_coder.tree.schema import SkillTree


@dataclass(frozen=True)
class EngineeringTaskSpec:
    """A self-contained local engineering task with workspace directory and safety-gated verifier."""

    task_id: str
    discipline: str  # mechanical | electrical | civil | structural
    instruction: str
    workdir: Path
    verifier: Callable[[Path], tuple[bool, float]]  # returns (safety_gate_passed, economic_utility)


@dataclass(frozen=True)
class TaskRunOutcome:
    task_id: str
    discipline: str
    status: str
    safety_gate_passed: bool
    economic_utility: float
    reward: float
    tree_tokens: int
    invoked_leaves: list[str]
    trace: EpisodeTrace


@dataclass
class SuiteRunReport:
    outcomes: list[TaskRunOutcome]
    mean_reward: float
    safety_pass_rate: float
    mean_tree_tokens: float
    tree_dl_bits: float
    certified_generalization_g: float
    evolved_tree: SkillTree
    sleep_report: SleepReport
    by_discipline: dict[str, float] = field(default_factory=dict)


class DevSuiteRunner:
    """Executes Wake rollouts over a suite of engineering project folders, grades them, and runs Sleep."""

    def __init__(
        self,
        registry: SkillTreeRegistry,
        llm_factory: Callable[[EngineeringTaskSpec], LLMClient],
        sleep_engine: SleepEngine | None = None,
        max_steps: int = 40,
    ) -> None:
        self.registry = registry
        self.llm_factory = llm_factory
        self.sleep_engine = sleep_engine or SleepEngine()
        self.max_steps = max_steps
        self.verbose = False
        self.concurrency = 1

    async def _run_one(self, spec: EngineeringTaskSpec, sem: asyncio.Semaphore) -> tuple[TaskRunOutcome, EpisodeTrace]:
        async with sem:
            bridge = LocalWorkspaceBridge(spec.workdir)
            llm = self.llm_factory(spec)
            agent = PLECoderAgent(registry=self.registry, llm=llm, max_steps=self.max_steps)
            msg = TaskMessage(
                session=f"dev-{spec.task_id}",
                instruction=spec.instruction,
                workdir=str(spec.workdir),
            )
            res: SolveResult = await agent.solve(task=msg, bridge=bridge, task_id=spec.task_id)
            safe_ok, utility = spec.verifier(spec.workdir)
            res.trace.safety_gate_passed = bool(safe_ok)
            res.trace.economic_utility = float(utility)
            if self.verbose:
                print(
                    f"  [LIVE] {spec.task_id} ({spec.discipline}): status={res.status} "
                    f"steps={len(res.trace.steps)} safe={safe_ok} util={utility:.3f} "
                    f"leaves={res.trace.invoked_leaves}",
                    flush=True,
                )
            outcome = TaskRunOutcome(
                task_id=spec.task_id,
                discipline=spec.discipline,
                status=res.status,
                safety_gate_passed=res.trace.safety_gate_passed,
                economic_utility=res.trace.economic_utility,
                reward=res.trace.reward,
                tree_tokens=res.trace.total_tree_tokens,
                invoked_leaves=list(res.trace.invoked_leaves),
                trace=res.trace,
            )
            return outcome, res.trace

    async def run_suite_async(self, tasks: Sequence[EngineeringTaskSpec]) -> SuiteRunReport:
        sem = asyncio.Semaphore(max(1, self.concurrency))
        pairs = await asyncio.gather(*(self._run_one(spec, sem) for spec in tasks))
        outcomes = [p[0] for p in pairs]
        traces = [p[1] for p in pairs]

        n = max(1, len(outcomes))
        mean_r = sum(o.reward for o in outcomes) / n
        safe_rate = sum(1.0 for o in outcomes if o.safety_gate_passed) / n
        mean_tok = sum(o.tree_tokens for o in outcomes) / n

        evolved_tree, sleep_report = self.sleep_engine.run_sleep_cycle(
            self.registry.tree, traces, run_coherence_split=False
        )
        dl_bits = evolved_tree.description_length_bits()
        g_score = certified_generalization_score(
            empirical_reward=mean_r,
            dl_bits=dl_bits,
            n_tasks=n,
            complexity_scale=self.sleep_engine.complexity_scale,
        )

        by_disc: dict[str, list[float]] = {}
        for o in outcomes:
            by_disc.setdefault(o.discipline, []).append(o.reward)
        disc_means = {k: sum(v) / len(v) for k, v in sorted(by_disc.items())}

        return SuiteRunReport(
            outcomes=outcomes,
            mean_reward=mean_r,
            safety_pass_rate=safe_rate,
            mean_tree_tokens=mean_tok,
            tree_dl_bits=dl_bits,
            certified_generalization_g=g_score,
            evolved_tree=evolved_tree,
            sleep_report=sleep_report,
            by_discipline=disc_means,
        )

    def run_suite(self, tasks: Sequence[EngineeringTaskSpec]) -> SuiteRunReport:
        return asyncio.run(self.run_suite_async(tasks))


@dataclass
class EscalationRunReport:
    tier1_model: str
    tier2_model: str
    total_tasks: int
    tier1_safety_pass_rate: float
    tier1_mean_reward: float
    escalated_task_ids: list[str]
    escalation_rate: float
    final_safety_pass_rate: float
    final_mean_reward: float
    estimated_cost_savings_vs_tier2_pct: float
    tier1_outcomes: list[TaskRunOutcome]
    tier2_outcomes: list[TaskRunOutcome]
    final_by_discipline: dict[str, float]
    sleep_guardrails_injected: int
    sleep_report: SleepReport
    evolved_tree: SkillTree


class EscalatingDevSuiteRunner:
    """Theorem 20 Safety-Gated Multi-Model Escalation Runner (Tier 1 Fast -> Sleep -> Tier 2 Strong).

    Executes all tasks with a fast/cheap Tier 1 model first. Whenever the deterministic safety
    verifier detects S_x = 0, runs Sleep GuardrailDistiller on Tier 1 traces and escalates ONLY
    the failing tasks to the stronger Tier 2 model equipped with the distilled guardrails.
    """

    def __init__(
        self,
        registry: SkillTreeRegistry,
        tier1_llm_factory: Callable[[EngineeringTaskSpec], LLMClient],
        tier2_llm_factory: Callable[[EngineeringTaskSpec], LLMClient],
        tier1_model_name: str = "tier1-fast",
        tier2_model_name: str = "tier2-strong",
        tier1_relative_cost: float = 1.0,
        tier2_relative_cost: float = 10.0,
        sleep_engine: SleepEngine | None = None,
        guardrail_distiller: GuardrailDistiller | None = None,
        max_steps_tier1: int = 16,
        max_steps_tier2: int = 20,
        verbose: bool = False,
    ) -> None:
        self.registry = registry
        self.tier1_llm_factory = tier1_llm_factory
        self.tier2_llm_factory = tier2_llm_factory
        self.tier1_model_name = tier1_model_name
        self.tier2_model_name = tier2_model_name
        self.tier1_relative_cost = tier1_relative_cost
        self.tier2_relative_cost = tier2_relative_cost
        self.sleep_engine = sleep_engine or SleepEngine()
        self.guardrail_distiller = guardrail_distiller or GuardrailDistiller(
            max_lesson_tokens_per_node=80
        )
        self.max_steps_tier1 = max_steps_tier1
        self.max_steps_tier2 = max_steps_tier2
        self.verbose = verbose

    async def run_async(
        self,
        tasks: Sequence[EngineeringTaskSpec],
        fresh_task_builder: Callable[[list[str]], list[EngineeringTaskSpec]] | None = None,
        on_tier1_complete: Callable[[SuiteRunReport, SkillTree, SleepReport], None] | None = None,
    ) -> EscalationRunReport:
        t1_runner = DevSuiteRunner(
            registry=self.registry,
            llm_factory=self.tier1_llm_factory,
            sleep_engine=self.sleep_engine,
            max_steps=self.max_steps_tier1,
        )
        t1_runner.verbose = self.verbose
        t1_report = await t1_runner.run_suite_async(tasks)

        traces_t1 = [o.trace for o in t1_report.outcomes]
        evolved_tree, sleep_report = self.sleep_engine.run_sleep_cycle(
            self.registry.tree,
            traces_t1,
            run_coherence_split=False,
            distill_guardrails=True,
            guardrail_distiller=self.guardrail_distiller,
        )
        if on_tier1_complete is not None:
            on_tier1_complete(t1_report, evolved_tree, sleep_report)
        guardrails_injected = (
            sleep_report.guardrail_result.total_injected if sleep_report.guardrail_result else 0
        )

        failed_ids = [o.task_id for o in t1_report.outcomes if not o.safety_gate_passed]
        tier2_outcomes: list[TaskRunOutcome] = []
        final_map: dict[str, TaskRunOutcome] = {o.task_id: o for o in t1_report.outcomes}

        if failed_ids:
            if self.verbose:
                print(
                    f"\n  [ESCALATE -> {self.tier2_model_name}] Escalating {len(failed_ids)}/{len(tasks)} "
                    f"failed task(s) with {guardrails_injected} distilled guardrail(s): {failed_ids}",
                    flush=True,
                )
            if fresh_task_builder is not None:
                retry_tasks = fresh_task_builder(failed_ids)
            else:
                retry_tasks = [t for t in tasks if t.task_id in failed_ids]
                for t in retry_tasks:
                    deliv = t.workdir / "deliverable.json"
                    if deliv.exists():
                        deliv.unlink()

            t2_runner = DevSuiteRunner(
                registry=SkillTreeRegistry(evolved_tree),
                llm_factory=self.tier2_llm_factory,
                sleep_engine=self.sleep_engine,
                max_steps=self.max_steps_tier2,
            )
            t2_runner.verbose = self.verbose
            t2_report = await t2_runner.run_suite_async(retry_tasks)
            tier2_outcomes = list(t2_report.outcomes)
            for o2 in tier2_outcomes:
                if o2.reward >= final_map[o2.task_id].reward:
                    final_map[o2.task_id] = o2

        final_outcomes = [final_map[t.task_id] for t in tasks]
        n = max(1, len(tasks))
        final_safe = sum(1.0 for o in final_outcomes if o.safety_gate_passed) / n
        final_reward = sum(o.reward for o in final_outcomes) / n
        esc_rate = len(failed_ids) / n

        # Theorem 20 cost savings vs running Tier 2 on all n tasks
        portfolio_cost = n * self.tier1_relative_cost + len(failed_ids) * self.tier2_relative_cost
        tier2_only_cost = n * self.tier2_relative_cost
        savings_pct = 100.0 * (tier2_only_cost - portfolio_cost) / max(1e-9, tier2_only_cost)

        by_disc: dict[str, list[float]] = {}
        for o in final_outcomes:
            by_disc.setdefault(o.discipline, []).append(o.reward)
        disc_means = {k: sum(v) / len(v) for k, v in sorted(by_disc.items())}

        return EscalationRunReport(
            tier1_model=self.tier1_model_name,
            tier2_model=self.tier2_model_name,
            total_tasks=len(tasks),
            tier1_safety_pass_rate=t1_report.safety_pass_rate,
            tier1_mean_reward=t1_report.mean_reward,
            escalated_task_ids=failed_ids,
            escalation_rate=esc_rate,
            final_safety_pass_rate=final_safe,
            final_mean_reward=final_reward,
            estimated_cost_savings_vs_tier2_pct=savings_pct,
            tier1_outcomes=list(t1_report.outcomes),
            tier2_outcomes=tier2_outcomes,
            final_by_discipline=disc_means,
            sleep_guardrails_injected=guardrails_injected,
            sleep_report=sleep_report,
            evolved_tree=evolved_tree,
        )

    def run(
        self,
        tasks: Sequence[EngineeringTaskSpec],
        fresh_task_builder: Callable[[list[str]], list[EngineeringTaskSpec]] | None = None,
        on_tier1_complete: Callable[[SuiteRunReport, SkillTree, SleepReport], None] | None = None,
    ) -> EscalationRunReport:
        return asyncio.run(
            self.run_async(
                tasks,
                fresh_task_builder=fresh_task_builder,
                on_tier1_complete=on_tier1_complete,
            )
        )
