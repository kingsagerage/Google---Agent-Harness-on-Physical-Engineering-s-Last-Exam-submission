"""Skill Tree schema, strict leaf contracts (Theorem 2), and MDL bit-length accounting (Theorem 3)."""

from __future__ import annotations

import json
import math
import zlib
from dataclasses import dataclass, field
from typing import Any


class ContractError(ValueError):
    """Raised when a leaf invocation violates its strict input/domain contract.

    Per Theorem 2 (Iteration 0), explicit contract refusal drives misrouting failure
    probability eta_j -> 0 so leaves safely fall back rather than silently corrupting
    safety-critical engineering calculations.
    """


_TYPE_MAP: dict[str, tuple[type, ...]] = {
    "str": (str,),
    "int": (int,),
    "float": (int, float),
    "bool": (bool,),
    "list": (list,),
    "dict": (dict,),
}


def estimate_tokens(text: str) -> int:
    """Lightweight, deterministic token estimator (~4 chars per token, min 1 for non-empty)."""
    if not text:
        return 0
    return max(1, math.ceil(len(text) / 4))


@dataclass
class NodeStats:
    """Empirical rollout statistics for UCB routing and Sleep-phase credit assignment."""

    visits: int = 0
    successes: int = 0
    total_reward: float = 0.0

    @property
    def mean_reward(self) -> float:
        if self.visits == 0:
            return 0.0
        return self.total_reward / self.visits

    def ucb_score(self, parent_visits: int, exploration_c: float = 1.41421356) -> float:
        if self.visits == 0:
            return float("inf")
        n_parent = max(1, parent_visits)
        return self.mean_reward + exploration_c * math.sqrt(math.log(n_parent + 1.0) / self.visits)

    def record(self, reward: float, passed: bool) -> None:
        self.visits += 1
        self.total_reward += float(reward)
        if passed:
            self.successes += 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "visits": self.visits,
            "successes": self.successes,
            "total_reward": self.total_reward,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "NodeStats":
        if not data:
            return cls()
        return cls(
            visits=int(data.get("visits", 0)),
            successes=int(data.get("successes", 0)),
            total_reward=float(data.get("total_reward", 0.0)),
        )


@dataclass(frozen=True)
class ParamSpec:
    name: str
    expected_type: str = "float"
    required: bool = True
    min_value: float | None = None
    max_value: float | None = None
    allowed_values: list[Any] | None = None
    unit: str | None = None
    description: str = ""

    def validate_value(self, value: Any) -> None:
        expected = _TYPE_MAP.get(self.expected_type)
        if expected is None:
            raise ContractError(f"Unknown expected_type {self.expected_type!r} for param {self.name!r}")

        # In Python, bool is a subclass of int; disallow bool when numeric int/float is required.
        if self.expected_type in ("int", "float") and isinstance(value, bool):
            raise ContractError(f"Parameter {self.name!r} expects {self.expected_type}, got bool")
        if not isinstance(value, expected):
            raise ContractError(
                f"Parameter {self.name!r} expects {self.expected_type}, got {type(value).__name__}"
            )

        if self.expected_type in ("int", "float"):
            if math.isnan(float(value)) or math.isinf(float(value)):
                raise ContractError(f"Parameter {self.name!r} must be finite, got {value!r}")
            if self.min_value is not None and float(value) < self.min_value:
                raise ContractError(
                    f"Parameter {self.name!r}={value} violates min_value={self.min_value}"
                )
            if self.max_value is not None and float(value) > self.max_value:
                raise ContractError(
                    f"Parameter {self.name!r}={value} violates max_value={self.max_value}"
                )

        if self.allowed_values is not None and value not in self.allowed_values:
            raise ContractError(
                f"Parameter {self.name!r}={value!r} not in allowed_values={self.allowed_values!r}"
            )

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "name": self.name,
            "expected_type": self.expected_type,
            "required": self.required,
            "description": self.description,
        }
        if self.min_value is not None:
            out["min_value"] = self.min_value
        if self.max_value is not None:
            out["max_value"] = self.max_value
        if self.allowed_values is not None:
            out["allowed_values"] = list(self.allowed_values)
        if self.unit is not None:
            out["unit"] = self.unit
        return out

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ParamSpec":
        return cls(
            name=str(data["name"]),
            expected_type=str(data.get("expected_type", "float")),
            required=bool(data.get("required", True)),
            min_value=data.get("min_value"),
            max_value=data.get("max_value"),
            allowed_values=data.get("allowed_values"),
            unit=data.get("unit"),
            description=str(data.get("description", "")),
        )


@dataclass(frozen=True)
class LeafContract:
    params: list[ParamSpec] = field(default_factory=list)
    returns: str = "Structured JSON dictionary"
    safety_critical: bool = False

    def validate(self, args: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(args, dict):
            raise ContractError(f"Leaf arguments must be a dict, got {type(args).__name__}")
        spec_by_name = {p.name: p for p in self.params}
        unknown = set(args.keys()) - set(spec_by_name.keys())
        if unknown:
            raise ContractError(f"Unexpected argument(s): {sorted(unknown)}")
        for spec in self.params:
            if spec.name not in args:
                if spec.required:
                    raise ContractError(f"Missing required parameter {spec.name!r}")
                continue
            spec.validate_value(args[spec.name])
        return dict(args)

    def to_dict(self) -> dict[str, Any]:
        return {
            "params": [p.to_dict() for p in self.params],
            "returns": self.returns,
            "safety_critical": self.safety_critical,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "LeafContract":
        if not data:
            return cls()
        return cls(
            params=[ParamSpec.from_dict(p) for p in data.get("params", [])],
            returns=str(data.get("returns", "Structured JSON dictionary")),
            safety_critical=bool(data.get("safety_critical", False)),
        )


@dataclass
class SkillNode:
    node_id: str
    kind: str  # "branch" or "leaf"
    title: str
    summary: str
    parent_id: str | None = None
    children: list[str] = field(default_factory=list)
    callable_path: str | None = None  # e.g. "ple_coder.leaves.electrical.voltage_drop:run"
    contract: LeafContract | None = None
    prerequisites: list[str] = field(default_factory=list)
    guardrail_lessons: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    stats: NodeStats = field(default_factory=NodeStats)

    def __post_init__(self) -> None:
        if self.kind not in ("branch", "leaf"):
            raise ValueError(f"SkillNode.kind must be 'branch' or 'leaf', got {self.kind!r}")
        if self.kind == "leaf" and not self.callable_path:
            raise ValueError(f"Leaf node {self.node_id!r} requires callable_path")

    @property
    def is_leaf(self) -> bool:
        return self.kind == "leaf"

    def lesson_token_cost(self) -> int:
        if not self.guardrail_lessons:
            return 0
        return estimate_tokens(" ".join(self.guardrail_lessons))

    def summary_token_cost(self) -> int:
        base = f"{self.node_id}: {self.title} - {self.summary}"
        if self.guardrail_lessons:
            base += " | Guardrails: " + " ; ".join(self.guardrail_lessons)
        return estimate_tokens(base)

    def full_spec_token_cost(self) -> int:
        payload = self.to_dict()
        payload.pop("stats", None)
        return estimate_tokens(json.dumps(payload, sort_keys=True))

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "node_id": self.node_id,
            "kind": self.kind,
            "title": self.title,
            "summary": self.summary,
            "parent_id": self.parent_id,
        }
        if self.kind == "branch":
            data["children"] = list(self.children)
        else:
            data["callable_path"] = self.callable_path
            if self.contract is not None:
                data["contract"] = self.contract.to_dict()
            if self.prerequisites:
                data["prerequisites"] = list(self.prerequisites)
        if self.guardrail_lessons:
            data["guardrail_lessons"] = list(self.guardrail_lessons)
        if self.tags:
            data["tags"] = list(self.tags)
        data["stats"] = self.stats.to_dict()
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SkillNode":
        kind = str(data["kind"])
        contract = LeafContract.from_dict(data.get("contract")) if kind == "leaf" else None
        return cls(
            node_id=str(data["node_id"]),
            kind=kind,
            title=str(data["title"]),
            summary=str(data["summary"]),
            parent_id=data.get("parent_id"),
            children=list(data.get("children", [])),
            callable_path=data.get("callable_path"),
            contract=contract,
            prerequisites=list(data.get("prerequisites", [])),
            guardrail_lessons=list(data.get("guardrail_lessons", [])),
            tags=list(data.get("tags", [])),
            stats=NodeStats.from_dict(data.get("stats")),
        )


@dataclass
class SkillTree:
    root_id: str
    nodes: dict[str, SkillNode]
    version: str = "0.1.0"

    def __post_init__(self) -> None:
        self.validate_structure()

    def validate_structure(self) -> None:
        if self.root_id not in self.nodes:
            raise ValueError(f"root_id {self.root_id!r} not found in nodes")
        root = self.nodes[self.root_id]
        if root.parent_id is not None:
            raise ValueError(f"Root node {self.root_id!r} must have parent_id=None")

        visited: set[str] = set()

        def dfs(nid: str) -> None:
            if nid in visited:
                raise ValueError(f"Cycle detected at node {nid!r}")
            visited.add(nid)
            node = self.nodes[nid]
            for child_id in node.children:
                if child_id not in self.nodes:
                    raise ValueError(f"Missing child {child_id!r} referenced by {nid!r}")
                child = self.nodes[child_id]
                if child.parent_id != nid:
                    raise ValueError(
                        f"Child {child_id!r} has parent_id={child.parent_id!r}, expected {nid!r}"
                    )
                dfs(child_id)

        dfs(self.root_id)
        orphans = set(self.nodes.keys()) - visited
        if orphans:
            raise ValueError(f"Unreachable orphan node(s) in tree: {sorted(orphans)}")

    def get(self, node_id: str) -> SkillNode:
        if node_id not in self.nodes:
            raise KeyError(f"Unknown node_id: {node_id!r}")
        return self.nodes[node_id]

    def leaves(self) -> list[SkillNode]:
        return [n for n in self.nodes.values() if n.is_leaf]

    def branches(self) -> list[SkillNode]:
        return [n for n in self.nodes.values() if not n.is_leaf]

    def depth(self, node_id: str | None = None) -> int:
        nid = node_id or self.root_id
        node = self.nodes[nid]
        if not node.children:
            return 0
        return 1 + max(self.depth(c) for c in node.children)

    def path_to_root(self, node_id: str) -> list[str]:
        path: list[str] = []
        curr: str | None = node_id
        while curr is not None:
            path.append(curr)
            curr = self.nodes[curr].parent_id
        path.reverse()
        return path

    def max_branching_factor(self) -> int:
        return max((len(n.children) for n in self.branches()), default=0)

    def overloaded_branches(self, b_max: int = 5) -> list[str]:
        """Return branch IDs exceeding Theorem 1's shaping cap b_max."""
        return [n.node_id for n in self.branches() if len(n.children) > b_max]

    def description_length_bits(self, leaf_sources: dict[str, str] | None = None) -> float:
        """Prefix-free compressed description length DL(T) in bits (Theorem 3).

        Encodes canonical tree JSON (without mutable runtime stats) plus optional
        leaf source code using zlib + Elias-style length prefix so Kraft's inequality holds.
        """
        canonical_nodes = {}
        for nid in sorted(self.nodes.keys()):
            d = self.nodes[nid].to_dict()
            d.pop("stats", None)
            canonical_nodes[nid] = d
        payload = {
            "root_id": self.root_id,
            "nodes": canonical_nodes,
            "sources": {k: leaf_sources[k] for k in sorted(leaf_sources)} if leaf_sources else {},
        }
        raw_bytes = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        compressed = zlib.compress(raw_bytes, level=9)
        body_bits = 8.0 * len(compressed)
        # Prefix-free length header (Elias gamma bound: 2 * floor(log2(L)) + 1 bits)
        header_bits = 2.0 * math.floor(math.log2(max(1.0, body_bits))) + 1.0
        return body_bits + header_bits

    def clone(self) -> "SkillTree":
        return SkillTree.from_dict(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "root_id": self.root_id,
            "nodes": [self.nodes[k].to_dict() for k in sorted(self.nodes.keys())],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SkillTree":
        raw_nodes = data["nodes"]
        if isinstance(raw_nodes, list):
            node_map = {n["node_id"]: SkillNode.from_dict(n) for n in raw_nodes}
        elif isinstance(raw_nodes, dict):
            node_map = {k: SkillNode.from_dict(v) for k, v in raw_nodes.items()}
        else:
            raise ValueError("Expected 'nodes' to be a list or dict")
        return cls(
            root_id=str(data["root_id"]),
            nodes=node_map,
            version=str(data.get("version", "0.1.0")),
        )
