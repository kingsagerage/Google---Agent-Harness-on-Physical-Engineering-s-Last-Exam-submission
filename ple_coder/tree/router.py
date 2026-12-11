"""Top-down routing utilities and Theorem 1 tree-shaping helpers."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

from ple_coder.tree.schema import NodeStats, SkillNode, SkillTree


@dataclass(frozen=True)
class RankedChild:
    node_id: str
    title: str
    kind: str
    ucb: float
    lexical_overlap: float
    combined_score: float


def _tokenize(text: str) -> set[str]:
    cleaned = "".join(ch.lower() if ch.isalnum() else " " for ch in text)
    return {tok for tok in cleaned.split() if len(tok) >= 3}


def rank_children(
    tree: SkillTree,
    branch_id: str,
    query: str = "",
    exploration_c: float = 1.41421356,
    ucb_weight: float = 0.35,
) -> list[RankedChild]:
    """Rank children of a branch by combining query relevance with UCB utility priors."""
    branch = tree.get(branch_id)
    if branch.is_leaf:
        return []
    q_tokens = _tokenize(query)
    parent_visits = max(1, branch.stats.visits)
    ranked: list[RankedChild] = []

    for cid in branch.children:
        child = tree.get(cid)
        c_tokens = _tokenize(f"{child.node_id} {child.title} {child.summary} {' '.join(child.tags)}")
        overlap = (len(q_tokens & c_tokens) / max(1, len(q_tokens))) if q_tokens else 0.0
        raw_ucb = child.stats.ucb_score(parent_visits, exploration_c=exploration_c)
        # Bound unvisited UCB bonus for clean linear blending while still encouraging exploration.
        bounded_ucb = 1.25 if math.isinf(raw_ucb) else min(2.0, raw_ucb)
        combined = (1.0 - ucb_weight) * overlap + ucb_weight * bounded_ucb
        ranked.append(
            RankedChild(
                node_id=child.node_id,
                title=child.title,
                kind=child.kind,
                ucb=raw_ucb,
                lexical_overlap=overlap,
                combined_score=combined,
            )
        )

    ranked.sort(key=lambda item: (-item.combined_score, item.node_id))
    return ranked


def shape_overloaded_branch(
    tree: SkillTree,
    branch_id: str,
    b_max: int = 5,
    target_group_size: int = 3,
) -> SkillTree:
    """Split a branch exceeding b_max into intermediate sub-branches (Theorem 1: b* = e ~ 3).

    Groups children deterministically by shared primary tag (falling back to ordered chunks of
    size `target_group_size = 3`) so the resulting tree preserves the near-optimal branching
    plateau b in [3, 5].
    """
    updated = tree.clone()
    branch = updated.get(branch_id)
    if branch.is_leaf or len(branch.children) <= b_max:
        return updated

    # Group by first tag if informative, else chunk by target_group_size (~3).
    children = [updated.get(cid) for cid in branch.children]
    groups: list[tuple[str, list[SkillNode]]] = []
    by_tag: dict[str, list[SkillNode]] = {}
    for child in children:
        tag = child.tags[0] if child.tags else "general"
        by_tag.setdefault(tag, []).append(child)

    if 2 <= len(by_tag) <= b_max and all(len(v) <= b_max for v in by_tag.values()):
        groups = sorted(by_tag.items(), key=lambda kv: kv[0])
    else:
        for idx in range(0, len(children), target_group_size):
            chunk = children[idx : idx + target_group_size]
            groups.append((f"group_{idx // target_group_size + 1}", chunk))

    new_child_ids: list[str] = []
    for label, members in groups:
        if len(members) == 1:
            new_child_ids.append(members[0].node_id)
            continue
        sub_id = f"{branch_id}.{label}"
        suffix = 1
        while sub_id in updated.nodes:
            suffix += 1
            sub_id = f"{branch_id}.{label}_{suffix}"
        member_titles = ", ".join(m.title for m in members)
        sub_node = SkillNode(
            node_id=sub_id,
            kind="branch",
            title=f"{branch.title} - {label.replace('_', ' ').title()}",
            summary=f"Auto-shaped sub-branch grouping: {member_titles}.",
            parent_id=branch_id,
            children=[m.node_id for m in members],
            tags=[label],
        )
        updated.nodes[sub_id] = sub_node
        for m in members:
            m.parent_id = sub_id
        new_child_ids.append(sub_id)

    branch.children = new_child_ids
    updated.validate_structure()
    return updated


@dataclass(frozen=True)
class RoutingDecision:
    leaf_id: str
    path: list[str]
    context_tokens: int


class HierarchicalUCBRouter:
    """Theorem 4 top-down Hierarchical UCB (H-UCB) router over a SkillTree.

    Selects argmax_c (mu_hat(c) + sqrt(2 * ln(t) / n(c))) at each internal level
    and backpropagates observed rewards R in [0, 1] along the full root-to-leaf path.
    """

    def __init__(self, tree: SkillTree, exploration_c: float = math.sqrt(2.0)) -> None:
        self.tree = tree
        self.exploration_c = exploration_c
        self.total_rounds: int = max(0, tree.get(tree.root_id).stats.visits)

    def _ucb(self, node: SkillNode, round_t: int) -> float:
        if node.stats.visits == 0:
            return float("inf")
        return node.stats.mean_reward + self.exploration_c * math.sqrt(
            math.log(max(2, round_t)) / node.stats.visits
        )

    def select_leaf(self) -> RoutingDecision:
        """Descend top-down from trunk to a leaf, accounting for progressive-disclosure tokens."""
        round_t = self.total_rounds + 1
        curr_id = self.tree.root_id
        path = [curr_id]
        tokens = self.tree.get(curr_id).summary_token_cost()

        while True:
            node = self.tree.get(curr_id)
            if node.is_leaf or not node.children:
                if node.is_leaf:
                    tokens += node.full_spec_token_cost()
                return RoutingDecision(leaf_id=curr_id, path=path, context_tokens=tokens)

            # Inspect immediate children only (Theorem 1 progressive disclosure).
            children = [self.tree.get(cid) for cid in node.children]
            tokens += sum(c.summary_token_cost() for c in children)
            best_child = max(children, key=lambda c: (self._ucb(c, round_t), c.node_id))
            curr_id = best_child.node_id
            path.append(curr_id)

    def update(self, leaf_id: str, reward: float, passed: bool | None = None) -> None:
        """Backpropagate observed reward along every ancestor on Path(leaf_id)."""
        self.total_rounds += 1
        is_pass = (reward > 0.0) if passed is None else passed
        for nid in self.tree.path_to_root(leaf_id):
            self.tree.get(nid).stats.record(reward=reward, passed=is_pass)


class FlatUCBRouter:
    """Flat UCB1 baseline over all N leaves for empirical comparison against Theorem 4."""

    def __init__(self, tree: SkillTree, exploration_c: float = math.sqrt(2.0)) -> None:
        self.tree = tree
        self.exploration_c = exploration_c
        self.total_rounds: int = 0
        self._leaf_ids = [leaf.node_id for leaf in tree.leaves()]
        self._flat_context_tokens = sum(leaf.full_spec_token_cost() for leaf in tree.leaves())

    def _ucb(self, node: SkillNode, round_t: int) -> float:
        if node.stats.visits == 0:
            return float("inf")
        return node.stats.mean_reward + self.exploration_c * math.sqrt(
            math.log(max(2, round_t)) / node.stats.visits
        )

    def select_leaf(self) -> RoutingDecision:
        round_t = self.total_rounds + 1
        leaves = [self.tree.get(lid) for lid in self._leaf_ids]
        best = max(leaves, key=lambda n: (self._ucb(n, round_t), n.node_id))
        return RoutingDecision(
            leaf_id=best.node_id,
            path=[self.tree.root_id, best.node_id],
            context_tokens=self._flat_context_tokens,
        )

    def update(self, leaf_id: str, reward: float, passed: bool | None = None) -> None:
        self.total_rounds += 1
        is_pass = (reward > 0.0) if passed is None else passed
        self.tree.get(leaf_id).stats.record(reward=reward, passed=is_pass)


def split_incoherent_branch(
    tree: SkillTree,
    branch_id: str,
    min_visits_per_child: int = 3,
    variance_threshold: float = 0.04,
) -> tuple[SkillTree, float]:
    """Theorem 5.1 coherence split: partition a heterogeneous branch to maximize w_A * w_B * (mu_A - mu_B)^2.

    Returns `(updated_tree, achieved_variance_reduction)`. If no split exceeds
    `variance_threshold` (or fewer than 2 children meet `min_visits_per_child`),
    returns an unmodified clone and 0.0.
    """
    updated = tree.clone()
    branch = updated.get(branch_id)
    if branch.is_leaf or len(branch.children) < 3:
        return updated, 0.0

    visited_children = [
        updated.get(cid)
        for cid in branch.children
        if updated.get(cid).stats.visits >= min_visits_per_child
    ]
    if len(visited_children) < 2:
        return updated, 0.0

    # Optimal 1D variance-maximizing binary split lies along mean_reward order (Fisher's lemma).
    ordered = sorted(visited_children, key=lambda n: n.stats.mean_reward)
    total_visits = sum(n.stats.visits for n in ordered)

    best_delta_var = 0.0
    best_split_idx = -1
    for cut in range(1, len(ordered)):
        left = ordered[:cut]
        right = ordered[cut:]
        n_l = sum(n.stats.visits for n in left)
        n_r = sum(n.stats.visits for n in right)
        w_l = n_l / total_visits
        w_r = n_r / total_visits
        mu_l = sum(n.stats.total_reward for n in left) / n_l
        mu_r = sum(n.stats.total_reward for n in right) / n_r
        delta_var = w_l * w_r * ((mu_r - mu_l) ** 2)
        if delta_var > best_delta_var:
            best_delta_var = delta_var
            best_split_idx = cut

    if best_split_idx < 0 or best_delta_var < variance_threshold:
        return updated, 0.0

    low_group = ordered[:best_split_idx]
    high_group = ordered[best_split_idx:]
    unvisited = [
        updated.get(cid)
        for cid in branch.children
        if updated.get(cid).stats.visits < min_visits_per_child
    ]
    # Keep unvisited children at parent level so they remain directly explorable.
    new_children: list[str] = [n.node_id for n in unvisited]

    for suffix, group in (("coh_low", low_group), ("coh_high", high_group)):
        if len(group) == 1:
            new_children.append(group[0].node_id)
            continue
        sub_id = f"{branch_id}.{suffix}"
        k = 1
        while sub_id in updated.nodes:
            k += 1
            sub_id = f"{branch_id}.{suffix}_{k}"
        sub_node = SkillNode(
            node_id=sub_id,
            kind="branch",
            title=f"{branch.title} ({suffix})",
            summary=f"Coherence-split sub-branch (Delta_Var={best_delta_var:.4f}): "
            + ", ".join(m.title for m in group),
            parent_id=branch_id,
            children=[m.node_id for m in group],
            tags=list(branch.tags),
        )
        # Aggregate child empirical statistics into the new coherent sub-branch.
        sub_node.stats.visits = sum(m.stats.visits for m in group)
        sub_node.stats.successes = sum(m.stats.successes for m in group)
        sub_node.stats.total_reward = sum(m.stats.total_reward for m in group)
        updated.nodes[sub_id] = sub_node
        for m in group:
            m.parent_id = sub_id
        new_children.append(sub_id)

    branch.children = new_children
    updated.validate_structure()
    return updated, best_delta_var


class PriorGuidedContextualHUCB:
    """Theorem 7 Prior-Shrunk Contextual Hierarchical UCB (PS-HUCB) router.

    Fuses a frozen LLM routing prior p_0(u | z) in [0, 1] with empirical per-context
    tree rewards via shrinkage weight `kappa` and optimism margin `bias_bound`:

        PS-UCB_t(u | z) = (kappa * p_0(u | z) + W_{t-1}(u, z)) / (kappa + s)
                        + (kappa * bias_bound + sqrt(2 * s * ln(max(2, t)))) / (kappa + s)

    - Setting `bias_bound = 1.0` guarantees logarithmic recovery even under an
      adversarially inverted LLM prior.
    - Setting `bias_bound = eps_0 < Delta_sep / 2` exploits calibrated LLM priors
      for immediate O(1) suboptimal branch pruning.
    """

    def __init__(
        self,
        tree: SkillTree,
        prior_fn: Callable[[str, str], float],
        kappa: float = 4.0,
        bias_bound: float = 1.0,
        exploration_c: float = math.sqrt(2.0),
    ) -> None:
        if kappa < 0.0 or not (0.0 <= bias_bound <= 1.0):
            raise ValueError("Require kappa >= 0 and bias_bound in [0, 1]")
        self.tree = tree
        self.prior_fn = prior_fn
        self.kappa = kappa
        self.bias_bound = bias_bound
        self.exploration_c = exploration_c
        self.total_rounds: int = 0
        self._ctx_stats: dict[tuple[str, str], NodeStats] = {}

    def _stats(self, context_id: str, node_id: str) -> NodeStats:
        key = (context_id, node_id)
        if key not in self._ctx_stats:
            self._ctx_stats[key] = NodeStats()
        return self._ctx_stats[key]

    def _score(self, context_id: str, node_id: str, round_t: int) -> float:
        st = self._stats(context_id, node_id)
        s = st.visits
        p0 = max(0.0, min(1.0, float(self.prior_fn(node_id, context_id))))
        p0_plus = min(1.0, p0 + self.bias_bound)
        denom = self.kappa + s
        if denom <= 0.0:
            return float("inf")
        return (
            self.kappa * p0_plus
            + st.total_reward
            + self.exploration_c * math.sqrt(s * math.log(max(2, round_t)))
        ) / denom

    def select_leaf(self, context_id: str) -> RoutingDecision:
        round_t = self.total_rounds + 1
        curr_id = self.tree.root_id
        path = [curr_id]
        tokens = self.tree.get(curr_id).summary_token_cost()

        while True:
            node = self.tree.get(curr_id)
            if node.is_leaf or not node.children:
                if node.is_leaf:
                    tokens += node.full_spec_token_cost()
                return RoutingDecision(leaf_id=curr_id, path=path, context_tokens=tokens)

            children = [self.tree.get(cid) for cid in node.children]
            tokens += sum(c.summary_token_cost() for c in children)
            best_child = max(
                children,
                key=lambda c: (self._score(context_id, c.node_id, round_t), c.node_id),
            )
            curr_id = best_child.node_id
            path.append(curr_id)

    def update(self, context_id: str, leaf_id: str, reward: float, passed: bool | None = None) -> None:
        self.total_rounds += 1
        is_pass = (reward > 0.0) if passed is None else passed
        for nid in self.tree.path_to_root(leaf_id):
            self._stats(context_id, nid).record(reward=reward, passed=is_pass)


class GreedyPriorRouter:
    """Zero-RL baseline that trusts the frozen LLM prior greedily (for Theorem 7 comparison)."""

    def __init__(self, tree: SkillTree, prior_fn: Callable[[str, str], float]) -> None:
        self.tree = tree
        self.prior_fn = prior_fn

    def select_leaf(self, context_id: str) -> RoutingDecision:
        curr_id = self.tree.root_id
        path = [curr_id]
        tokens = self.tree.get(curr_id).summary_token_cost()

        while True:
            node = self.tree.get(curr_id)
            if node.is_leaf or not node.children:
                if node.is_leaf:
                    tokens += node.full_spec_token_cost()
                return RoutingDecision(leaf_id=curr_id, path=path, context_tokens=tokens)
            children = [self.tree.get(cid) for cid in node.children]
            tokens += sum(c.summary_token_cost() for c in children)
            best_child = max(
                children,
                key=lambda c: (float(self.prior_fn(c.node_id, context_id)), c.node_id),
            )
            curr_id = best_child.node_id
            path.append(curr_id)


