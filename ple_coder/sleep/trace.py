"""Wake-phase episode trace records for Sleep-phase credit assignment and abstraction mining."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolStep:
    step_idx: int
    action: str  # tree_inspect | leaf_run | run_command | read_file | write_file | finish
    target: str = ""
    ok: bool = True
    contract_error: bool = False
    tree_tokens_added: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class AdHocScript:
    path: str
    code: str
    task_id: str


@dataclass
class EpisodeTrace:
    session: str
    task_id: str
    instruction: str
    steps: list[ToolStep] = field(default_factory=list)
    traversed_nodes: list[str] = field(default_factory=list)
    invoked_leaves: list[str] = field(default_factory=list)
    total_tree_tokens: int = 0
    contract_errors: int = 0
    ad_hoc_scripts: list[AdHocScript] = field(default_factory=list)
    safety_gate_passed: bool = False
    economic_utility: float = 0.0

    @property
    def reward(self) -> float:
        """Definition 1.1 safety-gated PLE reward: R = S_x * U_x."""
        return float(self.economic_utility) if self.safety_gate_passed else 0.0

    def record_node(self, node_id: str, tokens_added: int = 0) -> None:
        if node_id not in self.traversed_nodes:
            self.traversed_nodes.append(node_id)
        self.total_tree_tokens += tokens_added

    def record_leaf(self, leaf_id: str, contract_error: bool = False) -> None:
        if leaf_id not in self.invoked_leaves:
            self.invoked_leaves.append(leaf_id)
        if contract_error:
            self.contract_errors += 1

    def record_script(self, path: str, code: str) -> None:
        self.ad_hoc_scripts.append(AdHocScript(path=path, code=code, task_id=self.task_id))
