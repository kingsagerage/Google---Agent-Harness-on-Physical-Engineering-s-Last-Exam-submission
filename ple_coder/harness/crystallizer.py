"""Test-time (within-task) Skill Crystallizer implementing Iteration 3 Theorems 10, 11, and 12.

Safely compiles, unit-test-verifies, and temporarily mounts project-specific Python code
leaves inside a single task episode without mutating the permanent Skill Tree.
"""

from __future__ import annotations

import ast
import math
import statistics
from dataclasses import dataclass, field
from typing import Any, Callable, Sequence

from ple_coder.sleep.theory_metrics import (
    CrystallizationDecision,
    evaluate_crystallization_decision,
)
from ple_coder.tree.registry import SkillTreeRegistry
from ple_coder.tree.schema import ContractError, LeafContract, SkillNode

_ALLOWED_IMPORTS = {"math", "statistics"}
_FORBIDDEN_CALLS = {"eval", "exec", "compile", "open", "__import__", "input", "breakpoint"}
_SAFE_BUILTINS: dict[str, Any] = {
    "abs": abs,
    "all": all,
    "any": any,
    "bool": bool,
    "dict": dict,
    "enumerate": enumerate,
    "float": float,
    "int": int,
    "isinstance": isinstance,
    "len": len,
    "list": list,
    "max": max,
    "min": min,
    "pow": pow,
    "range": range,
    "round": round,
    "set": set,
    "sorted": sorted,
    "str": str,
    "sum": sum,
    "tuple": tuple,
    "zip": zip,
    "ValueError": ValueError,
    "TypeError": TypeError,
    "KeyError": KeyError,
}


@dataclass(frozen=True)
class VerificationTestCase:
    """An independent verification test (analytical identity, boundary check, or contract test)."""

    name: str
    args: dict[str, Any]
    expected_values: dict[str, Any] = field(default_factory=dict)
    rel_tol: float = 1e-4
    abs_tol: float = 1e-6
    expect_contract_error: bool = False

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "VerificationTestCase":
        return cls(
            name=str(data.get("name", "unnamed_test")),
            args=dict(data.get("args", {})),
            expected_values=dict(data.get("expected_values", {})),
            rel_tol=float(data.get("rel_tol", 1e-4)),
            abs_tol=float(data.get("abs_tol", 1e-6)),
            expect_contract_error=bool(data.get("expect_contract_error", False)),
        )


@dataclass(frozen=True)
class CrystallizationResult:
    ok: bool
    leaf_id: str
    decision: CrystallizationDecision
    tests_passed: int
    tests_total: int
    error: str | None = None
    failed_tests: list[str] = field(default_factory=list)


def _audit_source_ast(source: str) -> None:
    """Reject unsafe imports, dunder attribute access, or forbidden dynamic builtins."""
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        raise ValueError(f"SyntaxError in candidate leaf code: {exc}") from exc

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name not in _ALLOWED_IMPORTS:
                    raise ValueError(f"Disallowed import {alias.name!r} in crystallized leaf")
        elif isinstance(node, ast.ImportFrom):
            if node.module not in _ALLOWED_IMPORTS:
                raise ValueError(f"Disallowed import-from {node.module!r} in crystallized leaf")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in _FORBIDDEN_CALLS:
                raise ValueError(f"Forbidden builtin call {node.func.id!r} in crystallized leaf")
        elif isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            raise ValueError(f"Disallowed dunder attribute access {node.attr!r}")


def compile_safe_leaf_callable(source: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    """Compile and return `run(args)` from audited deterministic Python leaf code."""
    _audit_source_ast(source)

    def _restricted_import(name: str, *_args: Any, **_kwargs: Any) -> Any:
        if name == "math":
            return math
        if name == "statistics":
            return statistics
        raise ImportError(f"Import {name!r} is not permitted in TaskLocalCrystallizer")

    safe_builtins = dict(_SAFE_BUILTINS)
    safe_builtins["__import__"] = _restricted_import
    namespace: dict[str, Any] = {
        "__builtins__": safe_builtins,
        "math": math,
        "statistics": statistics,
        "ContractError": ContractError,
    }
    compiled = compile(source, "<crystallized_leaf>", "exec")
    exec(compiled, namespace, namespace)  # noqa: S102 (audited restricted namespace)

    fn = namespace.get("run")
    if not callable(fn):
        raise ValueError("Crystallized leaf source must define a callable `run(args: dict) -> dict`")
    return fn


def _values_match(actual: Any, expected: Any, rel_tol: float, abs_tol: float) -> bool:
    if isinstance(expected, bool):
        return isinstance(actual, bool) and actual == expected
    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)) and not isinstance(actual, bool):
        return math.isclose(float(actual), float(expected), rel_tol=rel_tol, abs_tol=abs_tol)
    return actual == expected


class TaskLocalCrystallizer:
    """Enforces Theorems 10, 11, and 12 before mounting a temporary leaf in a task's registry."""

    def __init__(
        self,
        t_setup: float = 60.0,
        t_llm: float = 15.0,
        t_exec: float = 0.01,
        p_bug_prior: float = 0.35,
        test_power_theta: float = 0.55,
        delta_llm: float = 0.12,
        min_independent_tests: int = 2,
    ) -> None:
        self.t_setup = t_setup
        self.t_llm = t_llm
        self.t_exec = t_exec
        self.p_bug_prior = p_bug_prior
        self.test_power_theta = test_power_theta
        self.delta_llm = delta_llm
        self.min_independent_tests = min_independent_tests

    def crystallize_and_mount(
        self,
        registry: SkillTreeRegistry,
        leaf_id: str,
        title: str,
        summary: str,
        source_code: str,
        contract: LeafContract,
        verification_tests: Sequence[VerificationTestCase],
        expected_calls: int,
        remaining_budget_sec: float = 600.0,
        dim_alpha: float = 1.0,
    ) -> CrystallizationResult:
        """Gate via Theorems 10-12, run independent verification tests, and mount if verified."""
        k_tests = len(verification_tests)
        decision = evaluate_crystallization_decision(
            expected_calls=expected_calls,
            k_tests=k_tests,
            t_setup=self.t_setup,
            t_llm=self.t_llm,
            t_exec=self.t_exec,
            p_bug_prior=self.p_bug_prior,
            test_power_theta=self.test_power_theta,
            delta_llm=self.delta_llm,
            dim_alpha=dim_alpha,
            remaining_budget_sec=remaining_budget_sec,
        )

        if k_tests < self.min_independent_tests:
            return CrystallizationResult(
                ok=False,
                leaf_id=leaf_id,
                decision=decision,
                tests_passed=0,
                tests_total=k_tests,
                error=(
                    f"Rejected: requires at least {self.min_independent_tests} independent "
                    f"verification tests, got {k_tests}."
                ),
            )

        if not decision.should_crystallize:
            return CrystallizationResult(
                ok=False,
                leaf_id=leaf_id,
                decision=decision,
                tests_passed=0,
                tests_total=k_tests,
                error=f"Rejected by Theorems 10-12 gate: {decision.reason}",
            )

        try:
            fn = compile_safe_leaf_callable(source_code)
        except Exception as exc:
            return CrystallizationResult(
                ok=False,
                leaf_id=leaf_id,
                decision=decision,
                tests_passed=0,
                tests_total=k_tests,
                error=f"Compilation/safety audit failed: {exc}",
            )

        # Execute independent verification tests against strict contract + callable
        passed = 0
        failed_names: list[str] = []
        for tc in verification_tests:
            try:
                validated = contract.validate(tc.args)
                out = fn(validated)
                if tc.expect_contract_error:
                    failed_names.append(f"{tc.name} (expected ContractError, got ok)")
                    continue
                if not isinstance(out, dict):
                    failed_names.append(f"{tc.name} (returned non-dict {type(out).__name__})")
                    continue
                mismatches = []
                for key, exp in tc.expected_values.items():
                    if key not in out or not _values_match(out[key], exp, tc.rel_tol, tc.abs_tol):
                        mismatches.append(f"{key}: got {out.get(key)!r}, expected {exp!r}")
                if mismatches:
                    failed_names.append(f"{tc.name} ({'; '.join(mismatches)})")
                else:
                    passed += 1
            except ContractError:
                if tc.expect_contract_error:
                    passed += 1
                else:
                    failed_names.append(f"{tc.name} (unexpected ContractError)")
            except Exception as exc:
                failed_names.append(f"{tc.name} ({type(exc).__name__}: {exc})")

        if failed_names:
            return CrystallizationResult(
                ok=False,
                leaf_id=leaf_id,
                decision=decision,
                tests_passed=passed,
                tests_total=k_tests,
                error=f"Verification failed ({passed}/{k_tests} passed): {'; '.join(failed_names)}",
                failed_tests=failed_names,
            )

        # Automatic Theorem 2 contract-guard check: empty args must fail if any required param exists
        if any(p.required for p in contract.params):
            try:
                contract.validate({})
                return CrystallizationResult(
                    ok=False,
                    leaf_id=leaf_id,
                    decision=decision,
                    tests_passed=passed,
                    tests_total=k_tests,
                    error="Contract guard failure: empty args accepted despite required parameters.",
                )
            except ContractError:
                pass

        # Mount under `task_local` branch on this episode's registry without touching disk
        tree = registry.tree
        if "task_local" not in tree.nodes:
            root = tree.get(tree.root_id)
            tree.nodes["task_local"] = SkillNode(
                node_id="task_local",
                kind="branch",
                title="Task-Local Crystallized Leaves",
                summary="Unit-test-verified temporary leaves synthesized during this episode.",
                parent_id=tree.root_id,
                children=[],
                tags=["task_local", "crystallized"],
            )
            root.children.append("task_local")

        full_leaf_id = leaf_id if leaf_id.startswith("task_local.") else f"task_local.{leaf_id}"
        if full_leaf_id in tree.nodes:
            # Replace existing version cleanly
            tree.nodes[full_leaf_id].title = title
            tree.nodes[full_leaf_id].summary = summary
            tree.nodes[full_leaf_id].contract = contract
        else:
            node = SkillNode(
                node_id=full_leaf_id,
                kind="leaf",
                title=title,
                summary=summary,
                parent_id="task_local",
                callable_path=f"task_local:{full_leaf_id}",
                contract=contract,
                tags=["task_local", "crystallized"],
            )
            tree.nodes[full_leaf_id] = node
            tree.nodes["task_local"].children.append(full_leaf_id)

        tree.validate_structure()
        registry._callable_cache[full_leaf_id] = fn

        return CrystallizationResult(
            ok=True,
            leaf_id=full_leaf_id,
            decision=decision,
            tests_passed=passed,
            tests_total=k_tests,
        )


def run_parametric_sweep(
    registry: SkillTreeRegistry,
    leaf_id: str,
    candidate_args: Sequence[dict[str, Any]],
    utility_key: str = "utility",
    safety_key: str = "safe",
) -> dict[str, Any]:
    """Evaluate many candidate designs via a crystallized leaf and return the best safe design."""
    best_args: dict[str, Any] | None = None
    best_out: dict[str, Any] | None = None
    best_utility = -float("inf")
    feasible_count = 0
    errors = 0

    for args in candidate_args:
        res = registry.run_leaf(leaf_id, args)
        if not res.ok or res.output is None:
            errors += 1
            continue
        if bool(res.output.get(safety_key, False)):
            feasible_count += 1
            util = float(res.output.get(utility_key, 0.0))
            if util > best_utility:
                best_utility = util
                best_args = dict(args)
                best_out = dict(res.output)

    return {
        "evaluated": len(candidate_args),
        "feasible_count": feasible_count,
        "errors": errors,
        "found_safe_design": best_out is not None,
        "best_utility": best_utility if best_out is not None else 0.0,
        "best_args": best_args,
        "best_output": best_out,
    }
