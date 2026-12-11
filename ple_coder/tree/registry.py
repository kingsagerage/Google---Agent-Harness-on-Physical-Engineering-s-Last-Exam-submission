"""SkillTreeRegistry: loads trees, resolves Python leaf callables, and exposes progressive disclosure."""

from __future__ import annotations

import difflib
import importlib
import inspect
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from ple_coder.tree.composition import resolve_prerequisite_closure
from ple_coder.tree.schema import ContractError, SkillNode, SkillTree, estimate_tokens


@dataclass(frozen=True)
class LeafExecutionResult:
    ok: bool
    leaf_id: str
    output: dict[str, Any] | None = None
    error: str | None = None
    contract_error: bool = False
    suggested_leaves: list[str] = field(default_factory=list)


class SkillTreeRegistry:
    """Runtime manager for progressive-disclosure navigation and verified leaf execution."""

    def __init__(self, tree: SkillTree) -> None:
        self.tree = tree
        self._callable_cache: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {}

    @classmethod
    def from_file(cls, path: str | Path) -> "SkillTreeRegistry":
        file_path = Path(path)
        raw = file_path.read_text(encoding="utf-8")
        if file_path.suffix.lower() in (".yaml", ".yml"):
            try:
                import yaml
            except ImportError as exc:
                raise RuntimeError(
                    "PyYAML is required to load .yaml skill trees; use .json or install pyyaml."
                ) from exc
            data = yaml.safe_load(raw)
        else:
            data = json.loads(raw)
        return cls(SkillTree.from_dict(data))

    def save(self, path: str | Path) -> None:
        file_path = Path(path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(json.dumps(self.tree.to_dict(), indent=2), encoding="utf-8")

    def _resolve_callable(self, leaf: SkillNode) -> Callable[[dict[str, Any]], dict[str, Any]]:
        if leaf.node_id in self._callable_cache:
            return self._callable_cache[leaf.node_id]
        if not leaf.callable_path or ":" not in leaf.callable_path:
            raise ValueError(
                f"Invalid callable_path {leaf.callable_path!r} for leaf {leaf.node_id!r}; expected 'module:func'"
            )
        module_name, func_name = leaf.callable_path.split(":", 1)
        module = importlib.import_module(module_name)
        fn = getattr(module, func_name)
        self._callable_cache[leaf.node_id] = fn
        return fn

    def collect_leaf_sources(self) -> dict[str, str]:
        """Return source code per leaf for exact Theorem 3 MDL bit-length accounting."""
        sources: dict[str, str] = {}
        for leaf in self.tree.leaves():
            try:
                fn = self._resolve_callable(leaf)
                sources[leaf.node_id] = inspect.getsource(inspect.getmodule(fn) or fn)
            except Exception:
                sources[leaf.node_id] = leaf.callable_path or ""
        return sources

    def inspect_node(self, node_id: str | None = None) -> tuple[dict[str, Any], int]:
        """Progressive-disclosure inspection of a single node and its immediate children.

        Returns `(view_dict, prompt_token_cost)` so the agent and Wake trace track exact
        Theorem 1 context overhead.
        """
        nid = node_id or self.tree.root_id
        node = self.tree.get(nid)
        parent_visits = max(1, node.stats.visits)

        if node.is_leaf:
            prereq_ids = resolve_prerequisite_closure(self.tree, node.node_id)
            mounted_prereqs = [
                {
                    "node_id": pid,
                    "title": self.tree.get(pid).title,
                    "contract": self.tree.get(pid).contract.to_dict()
                    if self.tree.get(pid).contract
                    else {},
                }
                for pid in prereq_ids
            ]
            view: dict[str, Any] = {
                "node_id": node.node_id,
                "kind": "leaf",
                "title": node.title,
                "summary": node.summary,
                "path": self.tree.path_to_root(node.node_id),
                "prerequisites": list(node.prerequisites),
                "prerequisite_closure": prereq_ids,
                "mounted_prerequisites": mounted_prereqs,
                "guardrail_lessons": list(node.guardrail_lessons),
                "contract": node.contract.to_dict() if node.contract else {},
                "mean_reward": round(node.stats.mean_reward, 4),
                "visits": node.stats.visits,
            }
        else:
            children_view = []
            for cid in node.children:
                child = self.tree.get(cid)
                ucb = child.stats.ucb_score(parent_visits)
                children_view.append(
                    {
                        "node_id": child.node_id,
                        "kind": child.kind,
                        "title": child.title,
                        "summary": child.summary,
                        "visits": child.stats.visits,
                        "mean_reward": round(child.stats.mean_reward, 4),
                        "ucb": "inf" if ucb == float("inf") else round(ucb, 4),
                    }
                )
            view = {
                "node_id": node.node_id,
                "kind": "branch",
                "title": node.title,
                "summary": node.summary,
                "guardrail_lessons": list(node.guardrail_lessons),
                "path": self.tree.path_to_root(node.node_id),
                "children": children_view,
            }

        tokens = estimate_tokens(json.dumps(view, sort_keys=True))
        return view, tokens

    def suggest_leaves(self, query: str, top_k: int = 3) -> list[str]:
        """Theorem 19 top-k lexical/semantic disambiguation for hallucinated or mistyped leaf IDs."""
        q_clean = "".join(ch.lower() if ch.isalnum() else " " for ch in query)
        q_tokens = {t for t in q_clean.split() if len(t) >= 2}
        scored: list[tuple[float, str]] = []

        for leaf in self.tree.leaves():
            haystack = f"{leaf.node_id} {leaf.title} {' '.join(leaf.tags)} {leaf.summary}".lower()
            h_clean = "".join(ch if ch.isalnum() else " " for ch in haystack)
            h_tokens = {t for t in h_clean.split() if len(t) >= 2}
            tok_overlap = len(q_tokens & h_tokens) / max(1, len(q_tokens)) if q_tokens else 0.0
            # Substring match bonus on short abbreviations (e.g., "hvac", "duct", "csv", "beam", "manning")
            substr_bonus = (
                sum(1.0 for t in q_tokens if t in haystack) / max(1, len(q_tokens))
                if q_tokens
                else 0.0
            )
            seq_sim = difflib.SequenceMatcher(None, query.lower(), leaf.node_id.lower()).ratio()
            score = 0.45 * tok_overlap + 0.35 * substr_bonus + 0.20 * seq_sim
            scored.append((score, leaf.node_id))

        scored.sort(key=lambda pair: (-pair[0], pair[1]))
        return [lid for _, lid in scored[:top_k]]

    def run_leaf(self, leaf_id: str, args: dict[str, Any]) -> LeafExecutionResult:
        """Validate strict contract (Theorem 2) and execute deterministic Python leaf."""
        try:
            node = self.tree.get(leaf_id)
        except KeyError as exc:
            suggestions = self.suggest_leaves(leaf_id, top_k=3)
            return LeafExecutionResult(
                ok=False,
                leaf_id=leaf_id,
                error=(
                    f"{exc}. Closest valid leaves: {suggestions}. "
                    "Call tree_inspect on a valid leaf_id before leaf_run."
                ),
                contract_error=True,
                suggested_leaves=suggestions,
            )

        if not node.is_leaf:
            return LeafExecutionResult(
                ok=False,
                leaf_id=leaf_id,
                error=f"Node {leaf_id!r} is a branch, not an executable leaf.",
                contract_error=True,
            )

        try:
            validated_args = node.contract.validate(args) if node.contract else dict(args)
        except ContractError as exc:
            return LeafExecutionResult(
                ok=False,
                leaf_id=leaf_id,
                error=str(exc),
                contract_error=True,
            )

        try:
            fn = self._resolve_callable(node)
            output = fn(validated_args)
            if not isinstance(output, dict):
                raise TypeError(f"Leaf {leaf_id!r} returned {type(output).__name__}, expected dict")
            return LeafExecutionResult(ok=True, leaf_id=leaf_id, output=output)
        except ContractError as exc:
            return LeafExecutionResult(
                ok=False,
                leaf_id=leaf_id,
                error=str(exc),
                contract_error=True,
            )
        except Exception as exc:
            return LeafExecutionResult(
                ok=False,
                leaf_id=leaf_id,
                error=f"{type(exc).__name__}: {exc}",
                contract_error=False,
            )
