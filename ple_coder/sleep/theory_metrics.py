"""Exact computational realization of Iteration 0 Theorems 1, 2, and 3.

Every function here corresponds 1-to-1 with a proved statement in
`theory/iteration_0_skill_tree_theory.md`.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence


# ---------------------------------------------------------------------------
# Theorem 1: Sublinear Context Scaling & Optimal Branching Factor
# ---------------------------------------------------------------------------

def branching_efficiency_factor(b: float) -> float:
    """h(b) = b / ln(b) from Theorem 1 (unique minimum at b* = e ~ 2.71828; integer min at b = 3)."""
    if b <= 1.0:
        raise ValueError(f"Branching factor b must be > 1, got {b}")
    return b / math.log(b)


def flat_context_tokens(n_leaves: int, c_leaf: int) -> int:
    """Context token cost of flat skill injection: C_flat(N) = N * c_leaf."""
    if n_leaves < 0 or c_leaf < 0:
        raise ValueError("n_leaves and c_leaf must be non-negative")
    return n_leaves * c_leaf


def tree_context_tokens_upper_bound(
    n_leaves: int,
    b: int,
    k_targets: int = 1,
    c_root: int = 100,
    c_int: int = 40,
    c_leaf: int = 120,
) -> int:
    """Upper bound C_tree(N, b, k) <= c_0 + k * b * ((D - 1) * c_int + c_leaf) from Theorem 1."""
    if n_leaves <= 0:
        return c_root
    if b < 2:
        raise ValueError(f"Branching factor b must be >= 2, got {b}")
    if k_targets <= 0:
        return c_root
    depth = max(1, math.ceil(math.log(max(2, n_leaves), b)))
    return int(c_root + k_targets * b * ((depth - 1) * c_int + c_leaf))


def max_per_hop_error_for_dominance(
    p_succ_flat: float,
    p_succ_tree: float,
    depth: int,
) -> float:
    """Exact threshold on per-hop routing error epsilon_hop for tree dominance (Theorem 1.3)."""
    if not (0.0 < p_succ_flat <= 1.0 and 0.0 < p_succ_tree <= 1.0):
        raise ValueError("Success probabilities must lie in (0, 1]")
    if depth < 1:
        raise ValueError("depth must be >= 1")
    ratio = p_succ_flat / p_succ_tree
    if ratio >= 1.0:
        return 0.0
    return 1.0 - (ratio ** (1.0 / depth))


# ---------------------------------------------------------------------------
# Theorem 2: Safety-Gate Multiplicative Leverage & Harm Threshold
# ---------------------------------------------------------------------------

def is_leaf_non_harmful(
    q_route: float,
    delta_llm: float,
    delta_leaf: float,
    eta_misroute: float = 0.0,
    delta_mis: float = 1.0,
) -> bool:
    """Theorem 2.1 exact criterion: q * (delta_llm - delta_leaf) > eta * (delta_mis - delta_llm)."""
    if not (0.0 <= q_route <= 1.0 and 0.0 <= eta_misroute <= 1.0 and q_route + eta_misroute <= 1.0 + 1e-12):
        raise ValueError("Routing probabilities must satisfy q >= 0, eta >= 0, q + eta <= 1")
    benefit = q_route * (delta_llm - delta_leaf)
    harm = eta_misroute * (delta_mis - delta_llm)
    return benefit > harm


def safety_gate_leverage_ratio(
    k_leaves: int,
    q_route: float,
    delta_llm: float,
    delta_leaf: float,
    eta_misroute: float = 0.0,
    delta_mis: float = 1.0,
) -> float:
    """Exact multiplicative safety-gate pass ratio P(S_x=1 | K leaves) / P(S_x=1 | baseline)."""
    if k_leaves < 0:
        raise ValueError("k_leaves must be >= 0")
    if not (0.0 <= delta_llm < 1.0 and 0.0 <= delta_leaf <= 1.0):
        raise ValueError("Error probabilities out of bounds")
    delta_prime = (
        q_route * delta_leaf
        + (1.0 - q_route - eta_misroute) * delta_llm
        + eta_misroute * delta_mis
    )
    return ((1.0 - delta_prime) / (1.0 - delta_llm)) ** k_leaves


# ---------------------------------------------------------------------------
# Theorem 3: Finite-Sample MDL Generalization Bound & Paired Ablation Gate
# ---------------------------------------------------------------------------

def mdl_generalization_penalty(
    dl_bits: float,
    n_tasks: int,
    delta: float = 0.05,
    complexity_scale: float = 1.0,
) -> float:
    """Psi_n(T; delta) = sqrt((complexity_scale * DL(T) * ln(2) + ln(1/delta)) / (2n)).

    Setting complexity_scale=1.0 computes the exact distribution-free Occam/Kraft-Hoeffding
    penalty of Theorem 3. Setting complexity_scale in (0, 1) computes the calibrated
    generalized-MDL penalty (Corollary 3.1) for small-n development iterations.
    """
    if dl_bits < 0.0:
        raise ValueError("dl_bits must be >= 0")
    if n_tasks <= 0:
        raise ValueError("n_tasks must be > 0")
    if not (0.0 < delta < 1.0):
        raise ValueError("delta must be in (0, 1)")
    if complexity_scale < 0.0:
        raise ValueError("complexity_scale must be >= 0")
    numerator = complexity_scale * dl_bits * math.log(2.0) + math.log(1.0 / delta)
    return math.sqrt(numerator / (2.0 * n_tasks))


def certified_generalization_score(
    empirical_reward: float,
    dl_bits: float,
    n_tasks: int,
    delta: float = 0.05,
    complexity_scale: float = 1.0,
) -> float:
    """Theorem 3 Certified Generalization Score: G_n(T; delta) = R_hat_n(T) - Psi_n(T; delta)."""
    return empirical_reward - mdl_generalization_penalty(
        dl_bits=dl_bits,
        n_tasks=n_tasks,
        delta=delta,
        complexity_scale=complexity_scale,
    )


@dataclass(frozen=True)
class AblationDecision:
    accepted: bool
    mean_gain: float
    min_diff: float
    delta_dl_bits: float
    delta_generalization_score: float
    reason: str


def evaluate_paired_mutation(
    rewards_current: Sequence[float],
    rewards_candidate: Sequence[float],
    dl_current_bits: float,
    dl_candidate_bits: float,
    delta: float = 0.05,
    complexity_scale: float = 1e-4,
    max_single_task_regression: float = 0.05,
) -> AblationDecision:
    """Sleep-phase acceptance rule combining Theorem 3 (delta G_n > 0) and regression guard.

    Accepts a candidate tree mutation iff:
    1. No single task suffers a catastrophic regression > `max_single_task_regression`
       (protecting PLE hard safety gates).
    2. Certified Generalization Score strictly improves: G_n(T') > G_n(T).
    """
    if len(rewards_current) != len(rewards_candidate) or len(rewards_current) == 0:
        raise ValueError("Paired reward sequences must be non-empty and equal length")

    n = len(rewards_current)
    diffs = [float(c) - float(b) for b, c in zip(rewards_current, rewards_candidate)]
    mean_curr = sum(rewards_current) / n
    mean_cand = sum(rewards_candidate) / n
    mean_gain = mean_cand - mean_curr
    min_diff = min(diffs)
    delta_dl = dl_candidate_bits - dl_current_bits

    g_curr = certified_generalization_score(
        mean_curr, dl_current_bits, n_tasks=n, delta=delta, complexity_scale=complexity_scale
    )
    g_cand = certified_generalization_score(
        mean_cand, dl_candidate_bits, n_tasks=n, delta=delta, complexity_scale=complexity_scale
    )
    delta_g = g_cand - g_curr

    if min_diff < -abs(max_single_task_regression):
        return AblationDecision(
            accepted=False,
            mean_gain=mean_gain,
            min_diff=min_diff,
            delta_dl_bits=delta_dl,
            delta_generalization_score=delta_g,
            reason=f"Rejected: single-task regression {min_diff:.4f} exceeds guard -{max_single_task_regression:.4f}",
        )

    if delta_g <= 0.0:
        return AblationDecision(
            accepted=False,
            mean_gain=mean_gain,
            min_diff=min_diff,
            delta_dl_bits=delta_dl,
            delta_generalization_score=delta_g,
            reason=f"Rejected: delta G_n = {delta_g:.6f} <= 0 (delta_DL = {delta_dl:+.1f} bits)",
        )

    return AblationDecision(
        accepted=True,
        mean_gain=mean_gain,
        min_diff=min_diff,
        delta_dl_bits=delta_dl,
        delta_generalization_score=delta_g,
        reason=f"Accepted: delta G_n = +{delta_g:.6f} (mean_gain={mean_gain:+.4f}, delta_DL={delta_dl:+.1f} bits)",
    )


# ---------------------------------------------------------------------------
# Iteration 1 — Theorem 4: Hierarchical Tree-UCB Regret Bounds
# ---------------------------------------------------------------------------

def hucb_regret_upper_bound(
    horizon: int,
    depth: int,
    branching_factor: int,
    delta_sep: float,
    delta_max: float = 1.0,
) -> float:
    """Theorem 4 finite-time regret bound for H-UCB on a balanced b-ary separable tree."""
    if horizon < 1 or depth < 1 or branching_factor < 2:
        raise ValueError("Require horizon >= 1, depth >= 1, branching_factor >= 2")
    if delta_sep <= 0.0 or delta_max <= 0.0:
        raise ValueError("Require delta_sep > 0 and delta_max > 0")
    suboptimal_siblings = depth * (branching_factor - 1)
    per_sibling_pulls = (8.0 * math.log(max(2, horizon))) / (delta_sep ** 2) + 1.0 + (math.pi ** 2) / 3.0
    return suboptimal_siblings * delta_max * per_sibling_pulls


def flat_ucb_regret_upper_bound(
    horizon: int,
    n_leaves: int,
    delta_sep: float,
    delta_max: float = 1.0,
) -> float:
    """Standard UCB1 finite-time regret upper bound over N flat arms for comparison to Theorem 4."""
    if horizon < 1 or n_leaves < 2:
        raise ValueError("Require horizon >= 1 and n_leaves >= 2")
    if delta_sep <= 0.0 or delta_max <= 0.0:
        raise ValueError("Require delta_sep > 0 and delta_max > 0")
    per_arm_pulls = (8.0 * math.log(max(2, horizon))) / (delta_sep ** 2) + 1.0 + (math.pi ** 2) / 3.0
    return (n_leaves - 1) * delta_max * per_arm_pulls


# ---------------------------------------------------------------------------
# Iteration 1 — Theorem 5: Coherence Variance Reduction & Empirical-Bernstein LCB
# ---------------------------------------------------------------------------

def branch_variance_reduction(
    rewards_a: Sequence[float],
    rewards_b: Sequence[float],
) -> float:
    """Theorem 5.1 exact within-branch variance reduction: w_A * w_B * (mu_A - mu_B)^2."""
    n_a, n_b = len(rewards_a), len(rewards_b)
    if n_a == 0 or n_b == 0:
        return 0.0
    total = n_a + n_b
    w_a = n_a / total
    w_b = n_b / total
    mu_a = sum(rewards_a) / n_a
    mu_b = sum(rewards_b) / n_b
    return w_a * w_b * ((mu_a - mu_b) ** 2)


def empirical_bernstein_paired_lcb(
    diffs: Sequence[float],
    alpha: float = 0.05,
    range_width: float = 2.0,
) -> float:
    """Theorem 5.2 Maurer-Pontil (2009) Empirical-Bernstein LCB for paired diffs of range width B."""
    n = len(diffs)
    if n < 2:
        raise ValueError("Empirical-Bernstein bound requires n >= 2 paired observations")
    if not (0.0 < alpha < 1.0) or range_width <= 0.0:
        raise ValueError("Require alpha in (0, 1) and range_width > 0")
    mean_d = sum(diffs) / n
    sample_var = sum((float(d) - mean_d) ** 2 for d in diffs) / (n - 1)
    log_term = math.log(2.0 / alpha)
    rad = math.sqrt((2.0 * sample_var * log_term) / n) + (7.0 * range_width * log_term) / (3.0 * (n - 1))
    return mean_d - rad


def hoeffding_paired_lcb(
    diffs: Sequence[float],
    alpha: float = 0.05,
    range_width: float = 2.0,
) -> float:
    """One-sided Hoeffding LCB for paired differences with range width B (tighter for n < n_0*)."""
    n = len(diffs)
    if n < 1:
        raise ValueError("Hoeffding bound requires n >= 1")
    if not (0.0 < alpha < 1.0) or range_width <= 0.0:
        raise ValueError("Require alpha in (0, 1) and range_width > 0")
    mean_d = sum(diffs) / n
    rad = range_width * math.sqrt(math.log(1.0 / alpha) / (2.0 * n))
    return mean_d - rad


def empirical_bernstein_crossover_n(alpha: float = 0.05) -> int:
    """Corollary 5.3 exact minimum n where Maurer-Pontil EB can beat Hoeffding (independent of B)."""
    if not (0.0 < alpha < 1.0):
        raise ValueError("alpha must lie in (0, 1)")
    log2 = math.log(2.0 / alpha)
    log1 = math.log(1.0 / alpha)
    n = 2
    while (7.0 * log2) / (3.0 * (n - 1)) >= math.sqrt(log1 / (2.0 * n)):
        n += 1
    return n


def adaptive_paired_lcb(
    diffs: Sequence[float],
    alpha: float = 0.05,
    range_width: float = 2.0,
) -> tuple[float, str]:
    """Corollary 5.3 regime-optimal LCB: chooses Hoeffding for n < n_0*(alpha), EB for n >= n_0*(alpha).

    Because selection depends solely on deterministic sample size n and alpha (not on observed data),
    it preserves exact (1 - alpha) coverage without a union-bound penalty.
    """
    n = len(diffs)
    if n < empirical_bernstein_crossover_n(alpha):
        return hoeffding_paired_lcb(diffs, alpha=alpha, range_width=range_width), "hoeffding"
    return empirical_bernstein_paired_lcb(diffs, alpha=alpha, range_width=range_width), "empirical_bernstein"


def paired_effective_correlation(
    rewards_0: Sequence[float],
    rewards_1: Sequence[float],
) -> float:
    """Compute rho_eff = 2 * Cov(R_1, R_0) / (Var(R_1) + Var(R_0)) from Theorem 5.2."""
    if len(rewards_0) != len(rewards_1) or len(rewards_0) < 2:
        raise ValueError("Need equal-length sequences with n >= 2")
    n = len(rewards_0)
    m0 = sum(rewards_0) / n
    m1 = sum(rewards_1) / n
    v0 = sum((x - m0) ** 2 for x in rewards_0) / (n - 1)
    v1 = sum((y - m1) ** 2 for y in rewards_1) / (n - 1)
    if v0 + v1 <= 1e-15:
        return 0.0
    cov = sum((x - m0) * (y - m1) for x, y in zip(rewards_0, rewards_1)) / (n - 1)
    return (2.0 * cov) / (v0 + v1)


# ---------------------------------------------------------------------------
# Iteration 1 — Theorem 6: Parametric Abstraction Reuse Threshold m* & Delta DL
# ---------------------------------------------------------------------------

def min_reuse_threshold_m_star(
    routine_bits: float,
    call_bits: float,
    alpha_overhead: float = 1.25,
    contract_bits: float = 120.0,
) -> float:
    """Theorem 6.1 minimum reuse count m* = (alpha * L + gamma) / (L - L_call) for strict compression."""
    if routine_bits <= call_bits:
        return float("inf")
    if alpha_overhead < 1.0 or contract_bits < 0.0:
        raise ValueError("Require alpha_overhead >= 1.0 and contract_bits >= 0.0")
    return (alpha_overhead * routine_bits + contract_bits) / (routine_bits - call_bits)


def abstraction_dl_savings(
    routine_bits_list: Sequence[float],
    abstracted_bits: float,
    call_bits: float,
) -> float:
    """Exact net bit savings Delta DL = sum(L_j) - (L_abs + m * L_call) from Theorem 6.1."""
    m = len(routine_bits_list)
    return float(sum(routine_bits_list)) - (abstracted_bits + m * call_bits)


def required_dl_savings_for_lossy_abstraction(
    psi_current: float,
    eps_abs: float,
    n_tasks: int,
    complexity_scale: float = 1.0,
) -> float:
    """Theorem 6.2 exact Delta DL threshold guaranteeing G_n(T') > G_n(T) under reward loss eps_abs."""
    if eps_abs <= 0.0:
        return 0.0
    if eps_abs >= psi_current:
        return float("inf")
    if n_tasks <= 0 or complexity_scale <= 0.0:
        raise ValueError("Require n_tasks > 0 and complexity_scale > 0")
    return (2.0 * n_tasks / (complexity_scale * math.log(2.0))) * (
        2.0 * psi_current * eps_abs - (eps_abs ** 2)
    )


# ---------------------------------------------------------------------------
# Iteration 2 — Theorem 7: Prior-Guided Contextual H-UCB (PS-HUCB) Regret Bound
# ---------------------------------------------------------------------------

def ps_hucb_regret_upper_bound(
    horizon: int,
    depth: int,
    branching_factor: int,
    delta_sep: float,
    kappa: float,
    prior_overhang: float = 1.0,
    n_contexts: int = 1,
    delta_max: float = 1.0,
) -> float:
    """Theorem 7 finite-time regret upper bound for PS-HUCB across K_C contexts."""
    if horizon < 1 or depth < 1 or branching_factor < 2 or n_contexts < 1:
        raise ValueError("Invalid horizon/depth/branching_factor/n_contexts")
    if delta_sep <= 0.0 or delta_max <= 0.0 or kappa < 0.0 or prior_overhang < 0.0:
        raise ValueError("Require delta_sep > 0, delta_max > 0, kappa >= 0, prior_overhang >= 0")
    suboptimal_siblings = n_contexts * depth * (branching_factor - 1)
    per_sibling_pulls = (
        (2.0 * kappa * prior_overhang) / delta_sep
        + (32.0 * math.log(max(2, horizon))) / (delta_sep ** 2)
        + 1.0
        + (math.pi ** 2) / 3.0
    )
    return suboptimal_siblings * delta_max * per_sibling_pulls


# ---------------------------------------------------------------------------
# Iteration 2 — Theorem 8: Compositional Leaf Chains & Macro Compilation Gate
# ---------------------------------------------------------------------------

def atomic_chain_success_prob(
    route_errors: Sequence[float],
    glue_errors: Sequence[float],
) -> float:
    """Theorem 8.1 exact success probability P_atom(L) = prod_{k=1}^L (1 - eps_k)(1 - delta_k)."""
    if len(route_errors) != len(glue_errors) or len(route_errors) == 0:
        raise ValueError("route_errors and glue_errors must be non-empty and equal length")
    prob = 1.0
    for eps, dg in zip(route_errors, glue_errors):
        if not (0.0 <= eps < 1.0 and 0.0 <= dg < 1.0):
            raise ValueError("Error probabilities must lie in [0, 1)")
        prob *= (1.0 - eps) * (1.0 - dg)
    return prob


def macro_chain_success_prob(
    route_errors: Sequence[float],
    glue_errors: Sequence[float],
) -> float:
    """Theorem 8.1 compiled macro-leaf success probability P_macro(L) = (1 - eps_1)(1 - delta_1)."""
    if len(route_errors) != len(glue_errors) or len(route_errors) == 0:
        raise ValueError("route_errors and glue_errors must be non-empty and equal length")
    eps0, dg0 = route_errors[0], glue_errors[0]
    if not (0.0 <= eps0 < 1.0 and 0.0 <= dg0 < 1.0):
        raise ValueError("Error probabilities must lie in [0, 1)")
    return (1.0 - eps0) * (1.0 - dg0)


def macro_compilation_reliability_ratio(
    route_errors: Sequence[float],
    glue_errors: Sequence[float],
) -> float:
    """Theorem 8.1 exact reliability ratio P_macro(L) / P_atom(L)."""
    p_atom = atomic_chain_success_prob(route_errors, glue_errors)
    p_macro = macro_chain_success_prob(route_errors, glue_errors)
    return p_macro / p_atom


@dataclass(frozen=True)
class MacroCompilationDecision:
    compile_macro: bool
    expected_reward_gain: float
    mdl_penalty_increase: float
    net_generalization_gain: float
    reliability_ratio: float
    reason: str


def evaluate_macro_compilation(
    chain_freq: float,
    expected_utility: float,
    route_errors: Sequence[float],
    glue_errors: Sequence[float],
    dl_current_bits: float,
    delta_dl_macro_bits: float,
    n_tasks: int,
    delta: float = 0.05,
    complexity_scale: float = 1e-4,
) -> MacroCompilationDecision:
    """Theorem 8.2 exact Sleep-phase MDL compilation criterion for an L-step leaf chain."""
    if not (0.0 <= chain_freq <= 1.0) or not (0.0 <= expected_utility <= 1.0):
        raise ValueError("chain_freq and expected_utility must lie in [0, 1]")
    if delta_dl_macro_bits < 0.0:
        raise ValueError("delta_dl_macro_bits must be >= 0")

    p_atom = atomic_chain_success_prob(route_errors, glue_errors)
    p_macro = macro_chain_success_prob(route_errors, glue_errors)
    ratio = p_macro / p_atom
    reward_gain = chain_freq * expected_utility * (p_macro - p_atom)

    psi_curr = mdl_generalization_penalty(
        dl_current_bits, n_tasks=n_tasks, delta=delta, complexity_scale=complexity_scale
    )
    psi_new = mdl_generalization_penalty(
        dl_current_bits + delta_dl_macro_bits,
        n_tasks=n_tasks,
        delta=delta,
        complexity_scale=complexity_scale,
    )
    mdl_inc = psi_new - psi_curr
    net_gain = reward_gain - mdl_inc
    compile_ok = net_gain > 0.0

    reason = (
        f"Compile macro: reward_gain={reward_gain:+.5f} > mdl_inc={mdl_inc:.5f} (ratio={ratio:.2f}x)"
        if compile_ok
        else f"Skip macro: reward_gain={reward_gain:+.5f} <= mdl_inc={mdl_inc:.5f} (ratio={ratio:.2f}x)"
    )
    return MacroCompilationDecision(
        compile_macro=compile_ok,
        expected_reward_gain=reward_gain,
        mdl_penalty_increase=mdl_inc,
        net_generalization_gain=net_gain,
        reliability_ratio=ratio,
        reason=reason,
    )


# ---------------------------------------------------------------------------
# Iteration 2 — Theorem 9: Prerequisite DAG Closure Savings
# ---------------------------------------------------------------------------

def prereq_closure_token_savings(
    n_prereqs: int,
    depth: int,
    branching_factor: int,
    c_int: int,
) -> int:
    """Theorem 9.1 exact internal-branch context tokens saved: r * b * (D - 1) * c_int."""
    if n_prereqs < 0 or depth < 1 or branching_factor < 1 or c_int < 0:
        raise ValueError("Invalid non-negative parameters")
    return n_prereqs * branching_factor * max(0, depth - 1) * c_int


def prereq_closure_routing_gain(
    n_prereqs: int,
    depth: int,
    eps_hop: float,
) -> float:
    """Theorem 9.2 exact multiplicative routing success gain: (1 - eps_hop)^(-r * D)."""
    if n_prereqs < 0 or depth < 1 or not (0.0 <= eps_hop < 1.0):
        raise ValueError("Require n_prereqs >= 0, depth >= 1, eps_hop in [0, 1)")
    p_hop = 1.0 - eps_hop
    return p_hop ** (-n_prereqs * depth)


# ---------------------------------------------------------------------------
# Iteration 3 — Theorems 10, 11, 12: Test-Time Skill Crystallization
# ---------------------------------------------------------------------------

def crystallization_breakeven_calls(
    t_setup: float,
    t_llm: float,
    t_exec: float,
) -> float:
    """Theorem 10.1 exact wall-clock break-even call count M*_time = T_setup / (t_LLM - t_exec)."""
    if t_setup < 0.0 or t_llm <= 0.0 or t_exec < 0.0:
        raise ValueError("Times must be non-negative (t_llm > 0)")
    if t_exec >= t_llm:
        return float("inf")
    return t_setup / (t_llm - t_exec)


def posterior_bug_probability(
    p_bug_prior: float,
    test_power_theta: float,
    k_tests: int,
) -> float:
    """Theorem 11.1 exact Bayesian posterior latent-bug probability p_bug(k) after k independent tests."""
    if not (0.0 <= p_bug_prior <= 1.0):
        raise ValueError("p_bug_prior must lie in [0, 1]")
    if not (0.0 <= test_power_theta <= 1.0):
        raise ValueError("test_power_theta must lie in [0, 1]")
    if k_tests < 0:
        raise ValueError("k_tests must be >= 0")
    if p_bug_prior == 0.0:
        return 0.0
    if p_bug_prior == 1.0:
        return 1.0
    false_pass = (1.0 - test_power_theta) ** k_tests
    num = p_bug_prior * false_pass
    denom = (1.0 - p_bug_prior) + num
    return num / denom


def min_unit_tests_for_crystallization(
    m_calls: int,
    p_bug_prior: float,
    test_power_theta: float,
    delta_llm: float,
) -> float:
    """Theorem 11.2 exact minimum independent unit tests k* for reliability dominance over ad-hoc."""
    if m_calls < 1:
        raise ValueError("m_calls must be >= 1")
    if not (0.0 < p_bug_prior < 1.0) or not (0.0 < delta_llm < 1.0):
        raise ValueError("Require p_bug_prior and delta_llm in (0, 1)")
    if not (0.0 <= test_power_theta <= 1.0):
        raise ValueError("test_power_theta must lie in [0, 1]")
    q_m = (1.0 - delta_llm) ** m_calls
    odds_ratio = (p_bug_prior * q_m) / ((1.0 - p_bug_prior) * (1.0 - q_m))
    if odds_ratio <= 1.0:
        return 0.0
    if test_power_theta == 0.0:
        return float("inf")
    if test_power_theta == 1.0:
        return 1.0
    return math.log(odds_ratio) / math.log(1.0 / (1.0 - test_power_theta))


def expected_order_stat_utility_lower_bound(
    m_evals: int,
    dim_alpha: float = 1.0,
    tail_const: float = 1.0,
) -> float:
    """Theorem 12.1 lower bound on E[U_(M)] = 1 - Gamma(1 + 1/alpha) / (c * M)^(1/alpha)."""
    if m_evals < 1 or dim_alpha <= 0.0 or tail_const <= 0.0:
        raise ValueError("Require m_evals >= 1, dim_alpha > 0, tail_const > 0")
    if abs(dim_alpha - 1.0) < 1e-12 and abs(tail_const - 1.0) < 1e-12:
        # Exact identity for Uniform[0, 1]
        return m_evals / (m_evals + 1.0)
    subopt = math.gamma(1.0 + 1.0 / dim_alpha) / ((tail_const * m_evals) ** (1.0 / dim_alpha))
    return max(0.0, 1.0 - subopt)


@dataclass(frozen=True)
class CrystallizationDecision:
    should_crystallize: bool
    m_time_breakeven: float
    k_tests_required: float
    posterior_bug_prob: float
    expected_reward_cryst: float
    expected_reward_adhoc: float
    reason: str


def evaluate_crystallization_decision(
    expected_calls: int,
    k_tests: int,
    t_setup: float = 60.0,
    t_llm: float = 15.0,
    t_exec: float = 0.01,
    p_bug_prior: float = 0.35,
    test_power_theta: float = 0.55,
    delta_llm: float = 0.12,
    dim_alpha: float = 1.0,
    remaining_budget_sec: float = 600.0,
) -> CrystallizationDecision:
    """Combined Theorems 10, 11, 12 gate deciding whether test-time crystallization is worthwhile."""
    m_star = crystallization_breakeven_calls(t_setup=t_setup, t_llm=t_llm, t_exec=t_exec)
    k_star = min_unit_tests_for_crystallization(
        m_calls=expected_calls,
        p_bug_prior=p_bug_prior,
        test_power_theta=test_power_theta,
        delta_llm=delta_llm,
    )
    p_bug_post = posterior_bug_probability(
        p_bug_prior=p_bug_prior, test_power_theta=test_power_theta, k_tests=k_tests
    )

    # Compare achievable search sweeps under remaining_budget_sec (Theorem 12)
    m_adhoc = max(1, min(expected_calls, int(remaining_budget_sec // t_llm)))
    if remaining_budget_sec <= t_setup:
        m_cryst = 0
    else:
        m_cryst = max(1, min(max(expected_calls, 200), int((remaining_budget_sec - t_setup) // max(1e-6, t_exec))))

    u_adhoc = expected_order_stat_utility_lower_bound(m_adhoc, dim_alpha=dim_alpha)
    u_cryst = expected_order_stat_utility_lower_bound(m_cryst, dim_alpha=dim_alpha) if m_cryst > 0 else 0.0

    # Conservative ad-hoc reliability (only final selected candidate risks delta_llm)
    r_adhoc = (1.0 - delta_llm) * u_adhoc
    r_cryst = (1.0 - p_bug_post) * u_cryst

    if expected_calls <= m_star:
        return CrystallizationDecision(
            should_crystallize=False,
            m_time_breakeven=m_star,
            k_tests_required=k_star,
            posterior_bug_prob=p_bug_post,
            expected_reward_cryst=r_cryst,
            expected_reward_adhoc=r_adhoc,
            reason=f"Skip: expected_calls={expected_calls} <= M*_time={m_star:.2f}",
        )
    if k_tests < math.ceil(k_star) or test_power_theta <= 0.0:
        return CrystallizationDecision(
            should_crystallize=False,
            m_time_breakeven=m_star,
            k_tests_required=k_star,
            posterior_bug_prob=p_bug_post,
            expected_reward_cryst=r_cryst,
            expected_reward_adhoc=r_adhoc,
            reason=f"Skip: k_tests={k_tests} < k*={k_star:.2f} (p_bug_post={p_bug_post:.3f})",
        )
    if r_cryst <= r_adhoc:
        return CrystallizationDecision(
            should_crystallize=False,
            m_time_breakeven=m_star,
            k_tests_required=k_star,
            posterior_bug_prob=p_bug_post,
            expected_reward_cryst=r_cryst,
            expected_reward_adhoc=r_adhoc,
            reason=f"Skip: E[R_cryst]={r_cryst:.4f} <= E[R_adhoc]={r_adhoc:.4f}",
        )
    return CrystallizationDecision(
        should_crystallize=True,
        m_time_breakeven=m_star,
        k_tests_required=k_star,
        posterior_bug_prob=p_bug_post,
        expected_reward_cryst=r_cryst,
        expected_reward_adhoc=r_adhoc,
        reason=(
            f"Crystallize: E[R_cryst]={r_cryst:.4f} > E[R_adhoc]={r_adhoc:.4f} "
            f"(p_bug_post={p_bug_post:.3f}, M={expected_calls} > M*={m_star:.1f})"
        ),
    )


# ---------------------------------------------------------------------------
# Iteration 4 — Theorems 13 & 14: File-Modality Extraction & Entropy-Optimal Trees
# ---------------------------------------------------------------------------

def extraction_reliability_leverage(
    n_fields: int,
    delta_parse_llm: float,
    p_succ_struct: float = 1.0,
    p_succ_raw: float = 1.0,
) -> float:
    """Theorem 13.1 multiplicative safety-gate leverage from deterministic file-modality parsing."""
    if n_fields < 0:
        raise ValueError("n_fields must be >= 0")
    if not (0.0 <= delta_parse_llm < 1.0):
        raise ValueError("delta_parse_llm must lie in [0, 1)")
    if not (0.0 < p_succ_raw <= 1.0 and 0.0 < p_succ_struct <= 1.0):
        raise ValueError("p_succ_struct and p_succ_raw must lie in (0, 1]")
    return (p_succ_struct / p_succ_raw) * ((1.0 - delta_parse_llm) ** (-n_fields))


def shannon_tree_entropy(leaf_probs: Sequence[float], base: float = 3.0) -> float:
    """Base-b Shannon entropy H_b(p) = -sum_i p_i log_b(p_i) from Theorem 14."""
    if base <= 1.0:
        raise ValueError("base must be > 1")
    total = sum(leaf_probs)
    if total <= 0.0:
        raise ValueError("leaf_probs must sum to > 0")
    ent = 0.0
    for p in leaf_probs:
        if p < 0.0:
            raise ValueError("Probabilities must be non-negative")
        if p > 0.0:
            pn = p / total
            ent -= pn * math.log(pn, base)
    return ent


def shannon_tree_cost_lower_bound(
    leaf_probs: Sequence[float],
    branching_factor: int = 3,
    c_int: int = 40,
) -> float:
    """Theorem 14.1 Shannon-Kraft lower bound: b * c_int * H_b(p)."""
    if branching_factor < 2 or c_int < 0:
        raise ValueError("Require branching_factor >= 2 and c_int >= 0")
    return branching_factor * c_int * shannon_tree_entropy(leaf_probs, base=float(branching_factor))


def expected_tree_routing_cost(
    leaf_probs: Sequence[float],
    leaf_depths: Sequence[int],
    branching_factor: int = 3,
    c_int: int = 40,
) -> float:
    """Theorem 14 expected internal traversal tokens: b * c_int * sum_i p_i * d_i."""
    if len(leaf_probs) != len(leaf_depths) or len(leaf_probs) == 0:
        raise ValueError("leaf_probs and leaf_depths must be non-empty and equal length")
    total = sum(leaf_probs)
    if total <= 0.0:
        raise ValueError("leaf_probs must sum to > 0")
    exp_depth = sum((p / total) * d for p, d in zip(leaf_probs, leaf_depths))
    return branching_factor * c_int * exp_depth


# ---------------------------------------------------------------------------
# Iteration 5 — Theorems 15, 16, 17: Guardrail Distillation & Convergence
# ---------------------------------------------------------------------------

def guardrail_net_benefit(
    gamma: float,
    mode_weight: float,
    false_alarm_psi: float = 0.0,
    current_fail_rate: float = 0.5,
) -> float:
    """Theorem 15.1 net expected failure reduction: gamma * w - psi * (1 - p_fail)."""
    if not (0.0 <= gamma <= 1.0 and 0.0 <= mode_weight <= 1.0):
        raise ValueError("gamma and mode_weight must lie in [0, 1]")
    if not (0.0 <= false_alarm_psi <= 1.0 and 0.0 <= current_fail_rate <= 1.0):
        raise ValueError("false_alarm_psi and current_fail_rate must lie in [0, 1]")
    return gamma * mode_weight - false_alarm_psi * (1.0 - current_fail_rate)


def exact_expected_residual_failure(
    mode_weights: Sequence[float],
    gamma: float,
    n_tasks: int,
    rounds: int,
) -> float:
    """Theorem 15.2 exact expected residual failure rate after R rounds of n i.i.d. episodes."""
    if not (0.0 <= gamma <= 1.0) or n_tasks < 1 or rounds < 0:
        raise ValueError("Invalid gamma, n_tasks, or rounds")
    total_eps = n_tasks * rounds
    return sum(w * ((1.0 - gamma) + gamma * ((1.0 - w) ** total_eps)) for w in mode_weights)


def distribution_free_residual_failure_bound(
    p_fail_init: float,
    k_modes: int,
    gamma: float,
    n_tasks: int,
    rounds: int,
) -> float:
    """Theorem 15.2 distribution-free upper bound: (1 - gamma) * p_fail_0 + (gamma * K) / (e * n * R)."""
    if not (0.0 <= p_fail_init <= 1.0) or not (0.0 <= gamma <= 1.0):
        raise ValueError("p_fail_init and gamma must lie in [0, 1]")
    if k_modes < 0 or n_tasks < 1 or rounds < 1:
        raise ValueError("Require k_modes >= 0, n_tasks >= 1, rounds >= 1")
    return (1.0 - gamma) * p_fail_init + (gamma * k_modes) / (math.e * n_tasks * rounds)


def max_mdl_evolution_steps(g_init: float, min_step_eta: float) -> int:
    """Theorem 16.1 Lyapunov upper bound on accepted mutations: floor((1 - G_n(T_0)) / eta)."""
    if min_step_eta <= 0.0:
        raise ValueError("min_step_eta must be > 0")
    if g_init >= 1.0:
        return 0
    return math.floor((1.0 - g_init) / min_step_eta)


def max_tree_dl_ceiling(
    g_init: float,
    n_tasks: int,
    delta: float = 0.05,
    complexity_scale: float = 1.0,
) -> float:
    """Theorem 16.2 hard a-priori ceiling DL_max on description length along any monotone trajectory."""
    if n_tasks <= 0 or not (0.0 < delta < 1.0) or complexity_scale <= 0.0:
        raise ValueError("Require n_tasks > 0, delta in (0, 1), complexity_scale > 0")
    margin = max(0.0, 1.0 - g_init)
    num = 2.0 * n_tasks * (margin ** 2) - math.log(1.0 / delta)
    if num <= 0.0:
        return 0.0
    return num / (complexity_scale * math.log(2.0))


@dataclass(frozen=True)
class BudgetedItem:
    item_id: str
    value: float
    token_cost: int


def pack_budgeted_knapsack(
    items: Sequence[BudgetedItem],
    token_budget: int,
) -> tuple[list[BudgetedItem], float, int]:
    """Theorem 17 density-greedy 0-1 knapsack packer (1/2-approx worst-case, (1-eps)-approx compact).

    Returns `(selected_items, total_value, total_tokens)`.
    """
    if token_budget <= 0 or not items:
        return [], 0.0, 0

    feasible = [it for it in items if it.token_cost > 0 and it.token_cost <= token_budget and it.value > 0.0]
    if not feasible:
        return [], 0.0, 0

    # Density-ordered greedy prefix
    by_density = sorted(feasible, key=lambda it: (-(it.value / it.token_cost), -it.value, it.item_id))
    greedy_sel: list[BudgetedItem] = []
    greedy_tok = 0
    greedy_val = 0.0
    for it in by_density:
        if greedy_tok + it.token_cost <= token_budget:
            greedy_sel.append(it)
            greedy_tok += it.token_cost
            greedy_val += it.value

    # Best single feasible item
    best_single = max(feasible, key=lambda it: (it.value, -it.token_cost, it.item_id))
    if best_single.value > greedy_val:
        return [best_single], best_single.value, best_single.token_cost
    return greedy_sel, greedy_val, greedy_tok


# ---------------------------------------------------------------------------
# Iteration 6 — Theorems 18, 19, 20: Economic Descent, Disambiguation & Escalation
# ---------------------------------------------------------------------------

def monotone_binary_search_queries(catalog_size: int) -> int:
    """Theorem 18.1 exact worst-case query count ceil(log2(M + 1)) for monotone catalogs."""
    if catalog_size < 1:
        raise ValueError("catalog_size must be >= 1")
    return math.ceil(math.log2(catalog_size + 1))


def hallucination_blind_overhead(p_hal: float, d_rem: float) -> float:
    """Theorem 19.1 expected wasted steps under blind error feedback: p/(1-p) * (1 + D_rem)."""
    if not (0.0 <= p_hal < 1.0) or d_rem < 0.0:
        raise ValueError("Require p_hal in [0, 1) and d_rem >= 0")
    return (p_hal / (1.0 - p_hal)) * (1.0 + d_rem)


def hallucination_disambig_overhead(p_hal: float, d_rem: float, q_hit_k: float) -> float:
    """Theorem 19.1 expected wasted steps under top-k disambiguation suggestions."""
    if not (0.0 <= p_hal < 1.0) or d_rem < 0.0 or not (0.0 <= q_hit_k <= 1.0):
        raise ValueError("Require p_hal in [0, 1), d_rem >= 0, q_hit_k in [0, 1]")
    return p_hal * (1.0 + (1.0 - q_hit_k) * ((1.0 + d_rem) / (1.0 - p_hal)))


@dataclass(frozen=True)
class EscalationPortfolioMetrics:
    expected_reward: float
    expected_safety_pass_rate: float
    expected_cost: float
    cost_savings_vs_strong_pct: float
    beats_strong_in_safety: bool


def evaluate_escalation_portfolio(
    p1: float,
    u1: float,
    c1: float,
    p2: float,
    u2: float,
    c2: float,
    det_recall: float = 1.0,
) -> EscalationPortfolioMetrics:
    """Theorem 20 exact reward, safety pass rate, and cost of safety-gated M1 -> M2 escalation."""
    for name, val in (("p1", p1), ("u1", u1), ("p2", p2), ("u2", u2), ("det_recall", det_recall)):
        if not (0.0 <= val <= 1.0):
            raise ValueError(f"{name} must lie in [0, 1], got {val}")
    if c1 < 0.0 or c2 <= 0.0:
        raise ValueError("Require c1 >= 0 and c2 > 0")

    esc_prob = (1.0 - p1) * det_recall
    exp_safety = p1 + esc_prob * p2
    exp_reward = p1 * u1 + esc_prob * p2 * u2
    exp_cost = c1 + esc_prob * c2
    savings_pct = 100.0 * (c2 - exp_cost) / c2
    return EscalationPortfolioMetrics(
        expected_reward=exp_reward,
        expected_safety_pass_rate=exp_safety,
        expected_cost=exp_cost,
        cost_savings_vs_strong_pct=savings_pct,
        beats_strong_in_safety=exp_safety > max(p1, p2),
    )


# ---------------------------------------------------------------------------
# Iteration 7 — Theorems 21-23: Two-Container Modality & Completion Gates
# ---------------------------------------------------------------------------

def binary_modality_token_savings(
    raw_bytes: int,
    struct_bytes: int,
    recovery_turns: int = 2,
    tokens_per_turn: float = 600.0,
    bytes_per_bin_token: float = 2.1,
    bytes_per_txt_token: float = 4.0,
) -> dict[str, float]:
    """Theorem 21.1 exact binary-read token savings from transparent container-side extraction."""
    if raw_bytes <= 0 or struct_bytes <= 0:
        raise ValueError("raw_bytes and struct_bytes must be strictly positive")
    if recovery_turns < 0 or tokens_per_turn < 0.0:
        raise ValueError("recovery_turns and tokens_per_turn must be >= 0")
    t_raw = math.ceil(raw_bytes / bytes_per_bin_token)
    t_struct = math.ceil(struct_bytes / bytes_per_txt_token)
    kappa = t_raw / max(1, t_struct)
    net_savings = t_raw * (1.0 - 1.0 / kappa) + recovery_turns * tokens_per_turn
    pct_reduction = 100.0 * net_savings / max(1.0, t_raw + recovery_turns * tokens_per_turn)
    return {
        "t_raw": float(t_raw),
        "t_struct": float(t_struct),
        "compression_ratio": kappa,
        "net_token_savings": net_savings,
        "pct_reduction": pct_reduction,
    }


def should_dispatch_to_task_container(
    raw_bytes: int,
    struct_bytes: int,
    cmd_overhead_bytes: int = 220,
) -> bool:
    """Theorem 21.2 optimal two-container dispatch rule: execute parser in C_task iff 4/3 B_raw > B_struct + B_cmd."""
    return (4.0 / 3.0) * raw_bytes > (struct_bytes + cmd_overhead_bytes)


def premature_stop_survival_prob(
    work_steps: int,
    stop_prob: float,
    gate_budget: int,
) -> float:
    """Theorem 22.1 exact NegBin survival probability Pr[X <= G] of finishing L steps before >G premature stops."""
    if work_steps < 1 or gate_budget < 0 or not (0.0 <= stop_prob < 1.0):
        raise ValueError("Require work_steps >= 1, gate_budget >= 0, stop_prob in [0, 1)")
    if stop_prob == 0.0:
        return 1.0
    p_work = 1.0 - stop_prob
    total = 0.0
    for j in range(gate_budget + 1):
        total += math.comb(work_steps + j - 1, j) * (p_work ** work_steps) * (stop_prob ** j)
    return min(1.0, total)


def optimal_gate_budget(
    work_steps: int,
    stop_prob: float,
    max_steps: int = 80,
) -> int:
    """Theorem 22.2 / Corollary 22.1 gate budget G* = min(floor((T_max - L)/2), ceil(mu + 2*sigma))."""
    if work_steps < 1 or not (0.0 <= stop_prob < 1.0):
        raise ValueError("Require work_steps >= 1 and stop_prob in [0, 1)")
    if stop_prob == 0.0:
        return 0
    p_work = 1.0 - stop_prob
    mu = (work_steps * stop_prob) / p_work
    sigma = math.sqrt(work_steps * stop_prob) / p_work
    g_tail = math.ceil(mu + 2.0 * sigma)
    g_cap = max(1, (max_steps - work_steps) // 2)
    return min(g_cap, g_tail)


def deliverable_coverage_lift(
    weights: Sequence[float],
    omit_probs: Sequence[float],
    pass_given_written: Sequence[float],
    recovery_alpha: float = 0.9,
) -> dict[str, float]:
    """Theorem 23 exact expected score lift and full-coverage probability jump under checklist gating."""
    if not (len(weights) == len(omit_probs) == len(pass_given_written)) or not weights:
        raise ValueError("All deliverable sequences must be non-empty and equal length")
    if not (0.0 <= recovery_alpha <= 1.0):
        raise ValueError("recovery_alpha must be in [0, 1]")
    exp_before = sum(w * (1.0 - po) * ps for w, po, ps in zip(weights, omit_probs, pass_given_written))
    tilde_omits = [(1.0 - recovery_alpha) * po for po in omit_probs]
    exp_after = sum(w * (1.0 - pt) * ps for w, pt, ps in zip(weights, tilde_omits, pass_given_written))
    cov_before = math.prod(1.0 - po for po in omit_probs)
    cov_after = math.prod(1.0 - pt for pt in tilde_omits)
    return {
        "expected_score_before": exp_before,
        "expected_score_after": exp_after,
        "expected_score_lift": exp_after - exp_before,
        "full_coverage_before": cov_before,
        "full_coverage_after": cov_after,
    }


# ---------------------------------------------------------------------------
# Iteration 8 — Theorems 24-26: Packaging Gate, Template Parity, Anti-Deferral
# ---------------------------------------------------------------------------

def packaging_gate_expected_lift(
    internal_quality: float,
    pkg_omit_prob: float,
    gate_recovery_alpha: float = 0.95,
) -> dict[str, float]:
    """Theorem 24 exact expected reward lift from a deterministic archive/entrypoint packaging gate."""
    for name, val in (
        ("internal_quality", internal_quality),
        ("pkg_omit_prob", pkg_omit_prob),
        ("gate_recovery_alpha", gate_recovery_alpha),
    ):
        if not (0.0 <= val <= 1.0):
            raise ValueError(f"{name} must lie in [0, 1], got {val}")
    r_before = (1.0 - pkg_omit_prob) * internal_quality
    r_after = (1.0 - (1.0 - gate_recovery_alpha) * pkg_omit_prob) * internal_quality
    mult = r_after / r_before if r_before > 1e-12 else float("inf")
    return {
        "expected_before": r_before,
        "expected_after": r_after,
        "expected_lift": r_after - r_before,
        "score_multiplier": mult,
    }


def template_parity_unachieved_bound(
    template_weights: Sequence[float],
    present_flags: Sequence[bool],
    sheet_coverages: Sequence[float],
) -> float:
    """Theorem 25 exact lower bound on unachieved score gap 1 - R from missing/partial templates."""
    if not (len(template_weights) == len(present_flags) == len(sheet_coverages)) or not template_weights:
        raise ValueError("All template sequences must be non-empty and equal length")
    gap = 0.0
    for w, pres, cov in zip(template_weights, present_flags, sheet_coverages):
        if w < 0.0 or not (0.0 <= cov <= 1.0):
            raise ValueError("Require w >= 0 and sheet coverage in [0, 1]")
        gap += w * (1.0 - ((1.0 if pres else 0.0) * cov))
    return gap


def anti_deferral_gate_gain(
    delta_def: float,
    p_resume: float,
    reward_given_complete: float = 0.85,
) -> float:
    """Theorem 26 exact conditional expected reward gain when blocking self-admitted deferral finish."""
    for name, val in (
        ("delta_def", delta_def),
        ("p_resume", p_resume),
        ("reward_given_complete", reward_given_complete),
    ):
        if not (0.0 <= val <= 1.0):
            raise ValueError(f"{name} must lie in [0, 1], got {val}")
    return (p_resume - delta_def) * reward_given_complete


# ---------------------------------------------------------------------------
# Iteration 9 — Theorems 27-29: Anti-Shortcut, Input Coverage, Stage Offload
# ---------------------------------------------------------------------------

def anti_shortcut_gate_lift(
    shortcut_prob_theta: float,
    recovery_alpha: float,
    real_expected_score: float,
) -> dict[str, float]:
    """Theorem 27 exact expected score lift from cryptographic anti-shortcut gating."""
    for name, val in (
        ("shortcut_prob_theta", shortcut_prob_theta),
        ("recovery_alpha", recovery_alpha),
        ("real_expected_score", real_expected_score),
    ):
        if not (0.0 <= val <= 1.0):
            raise ValueError(f"{name} must lie in [0, 1], got {val}")
    r_before = (1.0 - shortcut_prob_theta) * real_expected_score
    r_after = (1.0 - (1.0 - recovery_alpha) * shortcut_prob_theta) * real_expected_score
    return {
        "expected_before": r_before,
        "expected_after": r_after,
        "expected_lift": r_after - r_before,
    }


def hypergeometric_all_critical_prob(
    n_inputs: int,
    k_critical: int,
    m_read: int,
) -> float:
    """Theorem 28 exact probability of reading all K_crit binding project files in m reads."""
    if n_inputs < 1 or not (0 <= k_critical <= n_inputs) or not (0 <= m_read <= n_inputs):
        raise ValueError("Require n_inputs >= 1, 0 <= k_critical <= n_inputs, 0 <= m_read <= n_inputs")
    if k_critical == 0:
        return 1.0
    if m_read < k_critical:
        return 0.0
    return math.comb(n_inputs - k_critical, m_read - k_critical) / math.comb(n_inputs, m_read)


def pipeline_reliability_with_skill_offload(
    stage_fidelity: float,
    total_stages: int,
    deterministic_stages: int,
) -> dict[str, float]:
    """Theorem 29 exact end-to-end reliability and offload multiplier p^(-s)."""
    if not (0.0 < stage_fidelity <= 1.0):
        raise ValueError("stage_fidelity must lie in (0, 1]")
    if total_stages < 1 or not (0 <= deterministic_stages <= total_stages):
        raise ValueError("Require total_stages >= 1 and 0 <= deterministic_stages <= total_stages")
    baseline = stage_fidelity ** total_stages
    with_offload = stage_fidelity ** (total_stages - deterministic_stages)
    return {
        "baseline_reliability": baseline,
        "offloaded_reliability": with_offload,
        "offload_multiplier": with_offload / baseline,
    }


# ---------------------------------------------------------------------------
# Iteration 10 — Theorems 30-32: Sliding-Window Compaction & TPM Survival
# ---------------------------------------------------------------------------

def sliding_window_compaction_tokens(
    turns: int,
    base_tokens: float,
    pinned_tokens: float,
    mean_obs_tokens: float,
    window_w: int,
    compacted_obs_tokens: float,
) -> dict[str, float]:
    """Theorem 30 exact cumulative input tokens with vs. without sliding-window compaction."""
    if turns < 1 or window_w < 1:
        raise ValueError("Require turns >= 1 and window_w >= 1")
    fixed = turns * (base_tokens + pinned_tokens)
    c_uncomp = fixed + (turns * (turns - 1) / 2.0) * mean_obs_tokens
    if turns <= window_w:
        c_comp = c_uncomp
    else:
        w_eff = window_w
        verbatim_obs = (w_eff * (w_eff - 1) / 2.0) + w_eff * (turns - w_eff)
        compacted_obs = ((turns - w_eff) * (turns - w_eff - 1)) / 2.0
        c_comp = fixed + verbatim_obs * mean_obs_tokens + compacted_obs * compacted_obs_tokens
    savings = c_uncomp - c_comp
    pct_saved = 100.0 * savings / max(1.0, c_uncomp)
    return {
        "uncompacted_tokens": c_uncomp,
        "compacted_tokens": c_comp,
        "tokens_saved": savings,
        "pct_saved": pct_saved,
    }


def tpm_window_crash_prob(
    backoff_delays_sec: Sequence[float],
    window_sec: float = 60.0,
) -> float:
    """Theorem 31 exact transient TPM crash probability under Uniform(0, P] residual expiry."""
    if window_sec <= 0.0:
        raise ValueError("window_sec must be > 0")
    total_backoff = sum(max(0.0, float(d)) for d in backoff_delays_sec)
    if total_backoff >= window_sec:
        return 0.0
    return 1.0 - (total_backoff / window_sec)


def sustainable_turn_horizon(
    tpm_cap: float,
    turn_latency_sec: float,
    base_tokens: float,
    mean_obs_tokens: float,
    window_w: int,
    compacted_obs_tokens: float,
) -> dict[str, float]:
    """Theorem 32 sustainable turn index T_crit before hitting TPM saturation."""
    if tpm_cap <= 0.0 or turn_latency_sec <= 0.0 or mean_obs_tokens <= 0.0 or compacted_obs_tokens <= 0.0:
        raise ValueError("Rates and token sizes must be strictly positive")
    budget_per_turn = tpm_cap * (turn_latency_sec / 60.0)
    t_uncomp = max(1.0, 1.0 + (budget_per_turn - base_tokens) / mean_obs_tokens)
    rem_after_w = budget_per_turn - base_tokens - window_w * mean_obs_tokens
    if rem_after_w <= 0.0:
        t_comp = t_uncomp
    else:
        t_comp = 1.0 + window_w + (rem_after_w / compacted_obs_tokens)
    return {
        "budget_tokens_per_turn": budget_per_turn,
        "t_crit_uncompacted": t_uncomp,
        "t_crit_compacted": t_comp,
        "horizon_expansion_ratio": t_comp / max(1.0, t_uncomp),
    }


# ---------------------------------------------------------------------------
# Iteration 11 — Theorems 33-35: Format Magic, Diaphragm Physics, Schema Parity
# ---------------------------------------------------------------------------

def format_magic_gate_lift(
    corrupt_prob: float,
    recovery_alpha: float,
    real_expected_score: float,
) -> float:
    """Theorem 33 exact expected reward lift from strict binary/format magic validation."""
    for name, v in (("corrupt_prob", corrupt_prob), ("recovery_alpha", recovery_alpha), ("real_expected_score", real_expected_score)):
        if not (0.0 <= v <= 1.0):
            raise ValueError(f"{name} must lie in [0, 1], got {v}")
    return recovery_alpha * corrupt_prob * real_expected_score


def header_corruption_score_ceiling(total_columns: int, corrupted_columns: int) -> float:
    """Theorem 35 exact upper bound on parsed score 1 - k/C under header schema drift."""
    if total_columns < 1 or not (0 <= corrupted_columns <= total_columns):
        raise ValueError("Require total_columns >= 1 and 0 <= corrupted_columns <= total_columns")
    return 1.0 - (corrupted_columns / total_columns)


# ---------------------------------------------------------------------------
# Iterations 16-19 — Theorems 41-47: Tool Calling, Caching, Turn-0 Dossier
# ---------------------------------------------------------------------------

def native_tool_call_parse_gain(
    script_lines: int,
    eps_json_escape: float = 0.004,
    eps_native_tool: float = 0.0002,
) -> dict[str, float]:
    """Theorem 41 exact single-shot valid script emission lift from native tool calling."""
    if script_lines < 1:
        raise ValueError("script_lines must be >= 1")
    p_raw = (1.0 - eps_json_escape) ** script_lines
    p_nat = (1.0 - eps_native_tool) ** script_lines
    return {
        "p_valid_json_string": p_raw,
        "p_valid_native_tool": p_nat,
        "reliability_gain": p_nat - p_raw,
    }


def prompt_cache_cost_reduction(cached_fraction: float, cache_read_multiplier: float = 0.10) -> float:
    """Theorem 42 exact fractional billing reduction gamma * (1 - c_cache)."""
    if not (0.0 <= cached_fraction <= 1.0) or not (0.0 <= cache_read_multiplier <= 1.0):
        raise ValueError("cached_fraction and cache_read_multiplier must lie in [0, 1]")
    return cached_fraction * (1.0 - cache_read_multiplier)


def turn0_dossier_savings(
    discovery_turns_saved: int,
    mean_llm_turn_sec: float,
    bootstrap_sec: float,
    base_prompt_tokens: float,
    mean_disc_obs_tokens: float,
) -> dict[str, float]:
    """Theorem 44 exact latency and cumulative token savings from Turn-0 workspace dossier bootstrap."""
    if discovery_turns_saved < 0:
        raise ValueError("discovery_turns_saved must be >= 0")
    dt = discovery_turns_saved * mean_llm_turn_sec - bootstrap_sec
    d_tok = discovery_turns_saved * base_prompt_tokens + (
        discovery_turns_saved * max(0, discovery_turns_saved - 1) / 2.0
    ) * mean_disc_obs_tokens
    return {"time_saved_sec": dt, "tokens_saved": d_tok}


# ---------------------------------------------------------------------------
# Iterations 26-30 — Theorems 53-56: Register Forfeit, Formula Collapse, Lexicographic Rule
# ---------------------------------------------------------------------------

def register_forfeit_survival_prob(
    n_rows: int,
    blank_fraction: float,
    row_forfeit_hazard: float = 0.25,
) -> float:
    """Theorem 53 exact probability of avoiding register forfeit: (1 - q)^(rho * N_r)."""
    if n_rows < 0 or not (0.0 <= blank_fraction <= 1.0) or not (0.0 <= row_forfeit_hazard <= 1.0):
        raise ValueError("Invalid parameters for register_forfeit_survival_prob")
    return (1.0 - row_forfeit_hazard) ** (blank_fraction * n_rows)


def unevaluated_formula_score_ceiling(true_score: float, formula_fraction: float) -> float:
    """Theorem 54 exact score ceiling (1 - phi_f) * R_true under data_only=True graders."""
    if not (0.0 <= true_score <= 1.0) or not (0.0 <= formula_fraction <= 1.0):
        raise ValueError("true_score and formula_fraction must lie in [0, 1]")
    return (1.0 - formula_fraction) * true_score


def ple_official_score(p_partial: float, feasible_all: bool, econ_opt: float) -> float:
    """Theorem 56 exact official PLE scoring rule: 0.4 * p + 0.6 * [h=1] * O'."""
    if not (0.0 <= p_partial <= 1.0) or not (0.0 <= econ_opt <= 1.0):
        raise ValueError("p_partial and econ_opt must lie in [0, 1]")
    return 0.4 * p_partial + (0.6 * econ_opt if feasible_all else 0.0)


# ---------------------------------------------------------------------------
# Iterations 36-50 — Theorems 61-64: Blank Register Recall & Sub-Branch Refactoring
# ---------------------------------------------------------------------------

def blank_register_credited_fraction(rows_filed: int, required_rows: int) -> float:
    """Theorem 61 exact upper bound on register recall min(1, m / R_req)."""
    if rows_filed < 0 or required_rows < 1:
        raise ValueError("Require rows_filed >= 0 and required_rows >= 1")
    return min(1.0, rows_filed / required_rows)


def register_cardinality_gate_lift(
    p_phys: float,
    rows_stub: int,
    rows_full: int,
    required_rows: int,
    recovery_alpha: float = 0.85,
) -> float:
    """Theorem 61 exact expected score lift from blocking stub registers."""
    if not (0.0 <= p_phys <= 1.0) or not (0.0 <= recovery_alpha <= 1.0):
        raise ValueError("p_phys and recovery_alpha must lie in [0, 1]")
    r_stub = blank_register_credited_fraction(rows_stub, required_rows)
    r_full = blank_register_credited_fraction(rows_full, required_rows)
    return max(0.0, 0.4 * p_phys * recovery_alpha * (r_full - r_stub))


def subbranch_refactor_savings(old_branch_size: int, subbranch_sizes: Sequence[int]) -> dict[str, float]:
    """Theorem 64 exact per-hop inspection token ratio after splitting a wide branch."""
    if old_branch_size < 2 or not subbranch_sizes:
        raise ValueError("Require old_branch_size >= 2 and non-empty subbranch_sizes")
    k = len(subbranch_sizes)
    mean_sub = sum(subbranch_sizes) / k
    new_cost = k + mean_sub
    return {
        "old_hop_units": float(old_branch_size),
        "new_hop_units": float(new_cost),
        "fractional_reduction": (old_branch_size - new_cost) / old_branch_size,
    }


# ---------------------------------------------------------------------------
# Forensic Deep Optimization — Theorems 71 & 73: Grounded Register & Self-Audit Lift
# ---------------------------------------------------------------------------

def grounded_register_recall_bound(
    rows_filed: int,
    grounding_ratio: float,
    required_rows: int,
) -> float:
    """Theorem 71 exact hard-register recall upper bound min(1, g_doc * m / R_req)."""
    if rows_filed < 0 or required_rows < 1 or not (0.0 <= grounding_ratio <= 1.0):
        raise ValueError("Invalid parameters for grounded_register_recall_bound")
    return min(1.0, (grounding_ratio * rows_filed) / required_rows)


def self_audit_feasibility_lift(
    k_hard: int,
    eps_raw: float,
    repair_efficacy_beta: float,
    econ_opt: float = 0.80,
) -> dict[str, float]:
    """Theorem 73 exact PLE score lift from mandatory post-write self-audit & repair."""
    if k_hard < 1 or not (0.0 <= eps_raw <= 1.0) or not (0.0 <= repair_efficacy_beta <= 1.0):
        raise ValueError("Invalid parameters for self_audit_feasibility_lift")
    p_feas_before = (1.0 - eps_raw) ** k_hard
    eps_after = (1.0 - repair_efficacy_beta) * eps_raw
    p_feas_after = (1.0 - eps_after) ** k_hard
    s_before = 0.4 * (1.0 - eps_raw) + 0.6 * p_feas_before * econ_opt
    s_after = 0.4 * (1.0 - eps_after) + 0.6 * p_feas_after * econ_opt
    return {
        "p_feas_before": p_feas_before,
        "p_feas_after": p_feas_after,
        "score_before": s_before,
        "score_after": s_after,
        "score_lift": s_after - s_before,
    }


# ---------------------------------------------------------------------------
# Iterations 55-57 — Theorems 75-77: Progressive MCP, Ephemeral Vision & Schema Parity
# ---------------------------------------------------------------------------

def mcp_catalog_reachability(
    num_tools: int,
    full_schema_bytes: int = 1200,
    compact_index_bytes: int = 90,
    obs_cap_bytes: int = 12000,
) -> dict[str, float]:
    """Theorem 75: Compare flat vs. two-stage progressive-disclosure MCP tool reachability."""
    if num_tools < 1 or full_schema_bytes < 1 or compact_index_bytes < 1 or obs_cap_bytes < 1:
        raise ValueError("All parameters must be >= 1")
    rho_flat = min(1.0, obs_cap_bytes / (num_tools * full_schema_bytes))
    rho_prog = min(1.0, obs_cap_bytes / (num_tools * compact_index_bytes))
    return {
        "rho_flat": rho_flat,
        "rho_progressive": rho_prog,
        "reachability_gain": rho_prog - rho_flat,
        "compression_ratio": full_schema_bytes / compact_index_bytes,
    }


def ephemeral_vision_savings(
    num_views: int,
    horizon_steps: int,
    tokens_per_image: int = 1000,
    crop_area_fraction: float = 0.09,
) -> dict[str, float]:
    """Theorem 76: Ephemeral W_img=1 vision token cost vs. persistent history + ROI crop DPI gain."""
    if num_views < 1 or horizon_steps < 1 or tokens_per_image < 1:
        raise ValueError("num_views, horizon_steps, tokens_per_image must be >= 1")
    if not (0.0 < crop_area_fraction <= 1.0):
        raise ValueError("crop_area_fraction must lie in (0, 1]")
    # Average remaining horizon when views occur uniformly across [1..horizon_steps]
    avg_remaining = max(1.0, (horizon_steps + 1.0) / 2.0)
    c_persist = num_views * avg_remaining * tokens_per_image
    c_ephem = float(num_views * tokens_per_image)
    return {
        "persistent_tokens": c_persist,
        "ephemeral_tokens": c_ephem,
        "savings_factor": c_persist / c_ephem,
        "dpi_gain": 1.0 / math.sqrt(crop_area_fraction),
    }


def schema_parity_parseability_lift(
    num_keys: int,
    drift_prob: float,
    repair_efficacy: float,
) -> dict[str, float]:
    """Theorem 77: End-to-end parseability lift from Turn-0 schema injection + pre-finish parity gate."""
    if num_keys < 1 or not (0.0 <= drift_prob <= 1.0) or not (0.0 <= repair_efficacy <= 1.0):
        raise ValueError("Invalid parameters for schema_parity_parseability_lift")
    p_raw = (1.0 - drift_prob) ** num_keys
    p_gated = (1.0 - (1.0 - repair_efficacy) * drift_prob) ** num_keys
    ratio = (p_gated / p_raw) if p_raw > 0.0 else float("inf")
    return {
        "p_raw": p_raw,
        "p_gated": p_gated,
        "absolute_lift": p_gated - p_raw,
        "multiplicative_ratio": ratio,
    }


def nyquist_visual_tiling_grid(
    orig_dim: int,
    max_dim: int = 1536,
    native_symbol_px: float = 18.0,
    min_legible_px: float = 12.0,
    overlap_delta: float = 0.05,
) -> dict[str, float]:
    """Theorem 78: Nyquist symbol legibility, minimum tiling grid g*, and overlap boundary-split elimination."""
    if orig_dim < 1 or max_dim < 1 or native_symbol_px <= 0 or min_legible_px <= 0:
        raise ValueError("Invalid dimensions for nyquist_visual_tiling_grid")
    if not (0.0 <= overlap_delta <= 0.25):
        raise ValueError("overlap_delta must lie in [0, 0.25]")
    downscale = max(1.0, orig_dim / float(max_dim))
    d_full = native_symbol_px / downscale
    g_star = max(1, math.ceil(downscale * (min_legible_px / native_symbol_px)))
    d_tile = min(native_symbol_px, g_star * d_full)
    norm_s = native_symbol_px / float(orig_dim)
    p_split_no_overlap = 1.0 - max(0.0, 1.0 - (g_star - 1) * norm_s) ** 2
    p_split_with_overlap = 0.0 if (2.0 * overlap_delta >= norm_s) else p_split_no_overlap
    return {
        "downscale_factor": downscale,
        "fullpage_symbol_px": d_full,
        "min_grid_order": float(g_star),
        "tile_symbol_px": d_tile,
        "p_split_no_overlap": p_split_no_overlap,
        "p_split_with_overlap": p_split_with_overlap,
    }


def citation_forfeit_recovery_bound(
    p_phys: float,
    header_aligned: bool,
    doc_col_grounding: float,
    econ_opt: float = 0.0,
) -> dict[str, float]:
    """Theorem 79: Expected credited compliance & score recovery under column-scoped register grounding."""
    if not (0.0 <= p_phys <= 1.0) or not (0.0 <= doc_col_grounding <= 1.0) or not (0.0 <= econ_opt <= 1.0):
        raise ValueError("Probabilities and objective must lie in [0, 1]")
    q_hdr = 1.0 if header_aligned else 0.0
    p_credited = q_hdr * doc_col_grounding * p_phys
    score_base = 0.4 * p_credited
    score_full = score_base + (0.6 * econ_opt if p_credited >= 0.999 else 0.0)
    forfeited = 0.4 * p_phys - score_base
    return {
        "p_credited": p_credited,
        "score_base": score_base,
        "score_full": score_full,
        "base_forfeited": max(0.0, forfeited),
    }


def empirical_bayes_sleep_concentration(
    n_branch_visits: int,
    prior_strength: float = 2.0,
    num_branches: int = 8,
    delta: float = 0.05,
) -> dict[str, float]:
    """Theorem 80: Empirical-Bayes branch prior concentration radius across N real Harbor traces."""
    if n_branch_visits < 0 or prior_strength <= 0.0 or num_branches < 1 or not (0.0 < delta < 1.0):
        raise ValueError("Invalid parameters for empirical_bayes_sleep_concentration")
    denom = prior_strength + n_branch_visits
    bias_bound = prior_strength / denom
    hoeffding_term = math.sqrt(math.log(2.0 * num_branches / delta) / (2.0 * denom))
    return {
        "prior_bias_bound": bias_bound,
        "hoeffding_radius": hoeffding_term,
        "total_error_bound": min(1.0, bias_bound + hoeffding_term),
    }


# ---------------------------------------------------------------------------
# Theorems 81–84: Mathematical Laws of Physical-Engineering Agents
# ---------------------------------------------------------------------------


def multiplicative_feasibility_collapse(
    k_hard: int,
    eps_check: float,
    citation_grounding: float = 1.0,
    econ_opt: float = 0.90,
    artifact_integrity: bool = True,
) -> dict[str, float]:
    """Theorem 81: Exponential [h=1] feasibility collapse & marginal-return dominance over O'."""
    if k_hard < 1 or not (0.0 <= eps_check < 1.0):
        raise ValueError("k_hard must be >= 1 and eps_check in [0, 1)")
    if not (0.0 <= citation_grounding <= 1.0 and 0.0 <= econ_opt <= 1.0):
        raise ValueError("citation_grounding and econ_opt must lie in [0, 1]")
    a_val = 1.0 if artifact_integrity else 0.0
    p_feasible = (1.0 - eps_check) ** k_hard
    p_upper_exp = math.exp(-k_hard * eps_check)
    expected_score = a_val * (0.4 * citation_grounding * (1.0 - eps_check) + 0.6 * p_feasible * econ_opt)
    dS_deps = a_val * (0.4 * citation_grounding + 0.6 * k_hard * ((1.0 - eps_check) ** (k_hard - 1)) * econ_opt)
    dS_dO = a_val * 0.6 * p_feasible
    leverage_ratio = (dS_deps / dS_dO) if dS_dO > 0.0 else float("inf")
    return {
        "p_feasible": p_feasible,
        "exp_upper_bound": p_upper_exp,
        "expected_score": expected_score,
        "dS_deps_mag": dS_deps,
        "dS_dO": dS_dO,
        "verification_vs_opt_ratio": leverage_ratio,
    }


def turn0_context_dilution_tax(
    n_task_tokens: int,
    l_hist: int,
    l_flat: int,
    turns: int,
    logit_margin: float = 4.0,
    q_queries: int = 3,
    compaction_window: int = 8,
    l_query: int = 350,
) -> dict[str, float]:
    """Theorem 82: Turn-0 softmax attention dilution, multiplicative token tax, and progressive savings."""
    if n_task_tokens < 1 or l_hist < 0 or l_flat < l_hist or turns < 1:
        raise ValueError("Invalid dimensions for turn0_context_dilution_tax")
    e_delta = math.exp(logit_margin)
    alpha_hist = e_delta / (e_delta + (n_task_tokens - 1) + l_hist)
    alpha_flat = e_delta / (e_delta + (n_task_tokens - 1) + l_flat)
    snr_degradation = alpha_hist / alpha_flat
    flat_token_tax = float(turns * (l_flat - l_hist))
    prog_overhead = float(q_queries * min(compaction_window, turns) * l_query)
    efficiency_gain = flat_token_tax / max(1.0, prog_overhead)
    return {
        "alpha_hist": alpha_hist,
        "alpha_flat": alpha_flat,
        "snr_degradation_factor": snr_degradation,
        "cumulative_token_tax": flat_token_tax,
        "progressive_overhead": prog_overhead,
        "progressive_efficiency_ratio": efficiency_gain,
        "progressive_dominates": 1.0 if flat_token_tax > prog_overhead else 0.0,
    }


def renewal_horizon_synthesis_cliff(
    budget: float,
    mu_crit: float,
    sigma_crit: float,
    s_star: float = 0.661,
) -> dict[str, float]:
    """Theorem 83: Renewal-horizon shifted Gaussian CDF score prediction and transition width."""
    if budget < 0.0 or mu_crit <= 0.0 or sigma_crit <= 0.0 or not (0.0 <= s_star <= 1.0):
        raise ValueError("Invalid parameters for renewal_horizon_synthesis_cliff")
    z = (budget - mu_crit) / sigma_crit
    cdf = 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))
    expected_score = s_star * cdf
    rel_width_10_90 = (2.563103131 * sigma_crit) / mu_crit
    return {
        "z_score": z,
        "completion_prob": cdf,
        "expected_score": expected_score,
        "rel_width_10_90": rel_width_10_90,
    }


def cross_channel_provenance_complexity(
    num_files: int,
    hop_depth: int,
    avg_entity_degree: float = 6.0,
    turn_budget: int = 160,
) -> dict[str, float]:
    """Theorem 84: Unguided vs entity-indexed cross-channel search complexity & override miss lower bound."""
    if num_files < 1 or hop_depth < 1 or avg_entity_degree < 1.0 or turn_budget < 0:
        raise ValueError("Invalid parameters for cross_channel_provenance_complexity")
    unguided_paths = float(num_files) ** hop_depth
    indexed_nodes = sum(avg_entity_degree ** r for r in range(hop_depth))
    speedup = unguided_paths / max(1.0, indexed_nodes)
    miss_prob_lower_bound = max(0.0, 1.0 - (turn_budget / float(num_files)))
    return {
        "unguided_paths": unguided_paths,
        "indexed_nodes": indexed_nodes,
        "speedup_factor": speedup,
        "override_miss_prob_lb": miss_prob_lower_bound,
    }


def harness_vs_scale_substitution_bound(
    w_prov: float,
    rho_idx: float,
    p_reason: float,
    num_files: int = 2400,
    turn_budget: int = 160,
    l_prov_tokens: int = 400,
    l_flat_tokens: int = 3800,
) -> dict[str, float]:
    """Theorem 85: Causal provenance-graph rubric lift lower bound & anti-dilution token ratio."""
    if not (0.0 <= w_prov <= 1.0 and 0.0 <= rho_idx <= 1.0 and 0.0 <= p_reason <= 1.0):
        raise ValueError("Probabilities and weights must lie in [0, 1]")
    if num_files < 1 or turn_budget < 0 or l_prov_tokens < 0 or l_flat_tokens <= 0:
        raise ValueError("Invalid dimensions for harness_vs_scale_substitution_bound")
    unguided_discover_ub = min(1.0, turn_budget / float(num_files))
    discovery_gain = max(0.0, rho_idx - unguided_discover_ub)
    expected_rubric_lift_lb = w_prov * p_reason * discovery_gain
    dilution_ratio_vs_flat = l_prov_tokens / float(l_flat_tokens)
    return {
        "unguided_discover_ub": unguided_discover_ub,
        "discovery_gain": discovery_gain,
        "expected_rubric_lift_lb": expected_rubric_lift_lb,
        "dilution_ratio_vs_flat": dilution_ratio_vs_flat,
        "anti_dilution_safe": 1.0 if dilution_ratio_vs_flat <= 0.15 else 0.0,
    }


def two_hop_multichannel_closure_bound(
    rho_files: float,
    k_list: int,
    n_mcp_records: int,
    rho_match: float = 0.95,
    pdf_pages_total: int = 10,
    pdf_pages_old: int = 2,
    pdf_pages_new: int = 8,
) -> dict[str, float]:
    """Theorem 86: Two-hop cross-channel recall restoration via client-side list filtering & PDF page depth."""
    if not (0.0 <= rho_files <= 1.0 and 0.0 <= rho_match <= 1.0):
        raise ValueError("Recalls must lie in [0, 1]")
    if k_list < 1 or n_mcp_records < 1 or pdf_pages_total < 1 or pdf_pages_old < 1 or pdf_pages_new < 1:
        raise ValueError("Counts must be >= 1")
    rho_mcp_list = min(1.0, k_list / float(n_mcp_records)) * rho_match
    joint_two_hop = rho_files * rho_mcp_list
    pdf_recall_old = min(1.0, pdf_pages_old / float(pdf_pages_total))
    pdf_recall_new = min(1.0, pdf_pages_new / float(pdf_pages_total))
    return {
        "rho_mcp_search_only_collapse": 0.0,
        "rho_mcp_list_restored": rho_mcp_list,
        "joint_two_hop_recall": joint_two_hop,
        "pdf_recall_old": pdf_recall_old,
        "pdf_recall_new": pdf_recall_new,
        "pdf_recall_gain_ratio": pdf_recall_new / max(1e-9, pdf_recall_old),
    }


# ---------------------------------------------------------------------------
# Iterations 67-70 — Theorems 87-89 & Corollaries 81-C-83-C
# ---------------------------------------------------------------------------

def budget_aware_reserve_horizon_control(
    budget: int,
    mu_write: float = 8.0,
    var_write: float = 4.0,
    scale_write: float = 0.5,
    alpha: float = 0.05,
    mu_crit_blind: float = 73.5,
    sigma_crit_blind: float = 3.0,
    mu_gather: float = 65.5,
    s_star: float = 0.661,
) -> dict[str, float]:
    """Theorem 87: BATS-style Reserve-Horizon Stopping Law & sub-critical cliff lift."""
    if budget < 1 or mu_write <= 0.0 or var_write < 0.0 or scale_write < 0.0:
        raise ValueError("Invalid parameters for budget_aware_reserve_horizon_control")
    if not (0.0 < alpha < 1.0) or mu_crit_blind <= 0.0 or sigma_crit_blind <= 0.0 or mu_gather <= 0.0:
        raise ValueError("Invalid probability or critical horizon parameters")
    u = math.log(1.0 / alpha)
    reserve = math.ceil(mu_write + math.sqrt(2.0 * var_write * u) + scale_write * u)
    t_star = max(1, budget - reserve)
    # Concave diminishing-returns exploration coverage g(t) = 1 - exp(-2.2 * t / mu_gather)
    coverage_g = 0.0 if budget <= reserve else min(1.0, 1.0 - math.exp(-2.2 * t_star / mu_gather))
    blind = renewal_horizon_synthesis_cliff(budget, mu_crit_blind, sigma_crit_blind, s_star=s_star)
    bats_score_lb = (1.0 - alpha) * s_star * coverage_g if budget > reserve else 0.0
    return {
        "reserve_steps": float(reserve),
        "t_star_switch": float(t_star),
        "timeout_risk_ub": alpha if budget > reserve else 1.0,
        "coverage_at_switch": coverage_g,
        "blind_expected_score": blind["expected_score"],
        "bats_expected_score_lb": bats_score_lb,
        "cliff_lift_lb": bats_score_lb - blind["expected_score"],
        "prefix_cache_invalidation_tokens": 0.0,
    }


def multihop_snippet_closure_bound(
    hop_depth: int = 2,
    doc_chars: int = 600,
    old_snip_chars: int = 140,
    expanded_snip_chars: int = 500,
    p_entity: float = 0.90,
    w_spec: float = 0.2037,
    p_cite: float = 0.80,
    rho_spec: float = 0.75,
) -> dict[str, float]:
    """Theorem 88: Multi-hop snippet truncation decay vs 2-hop BFS body expansion & spec-clause gain."""
    if hop_depth < 1 or doc_chars < 1 or old_snip_chars < 1 or expanded_snip_chars < 1:
        raise ValueError("Lengths and hop_depth must be >= 1")
    if not (0.0 <= p_entity <= 1.0 and 0.0 <= w_spec <= 1.0 and 0.0 <= p_cite <= 1.0 and 0.0 <= rho_spec <= 1.0):
        raise ValueError("Probabilities/weights must lie in [0, 1]")
    old_vis = min(1.0, old_snip_chars / float(doc_chars))
    exp_vis = min(1.0, expanded_snip_chars / float(doc_chars))
    rho_old = (p_entity * old_vis) ** hop_depth
    rho_exp = (p_entity * exp_vis) ** hop_depth
    spec_lift_lb = w_spec * p_cite * rho_spec
    return {
        "rho_chain_old_snip": rho_old,
        "rho_chain_expanded": rho_exp,
        "survival_gain_factor": rho_exp / max(1e-12, rho_old),
        "spec_clause_rubric_lift_lb": spec_lift_lb,
        "extra_turn0_tokens": 0.0,
    }


def skill_shadowing_tree_vs_flat(
    n_skills: int = 30,
    depth: int = 3,
    branching_factor: int = 5,
    delta_skill: float = 2.5,
    delta_sleep: float = 0.8,
) -> dict[str, float]:
    """Theorem 89: Flat skill shadowing error vs progressive-disclosure Wake-Sleep tree error."""
    if n_skills < 2 or depth < 1 or branching_factor < 2:
        raise ValueError("Require n_skills >= 2, depth >= 1, branching_factor >= 2")
    if delta_skill <= 0.0 or delta_sleep < 0.0:
        raise ValueError("Require delta_skill > 0 and delta_sleep >= 0")
    p_flat = (n_skills - 1.0) / (math.exp(delta_skill) + n_skills - 1.0)
    x_raw = (branching_factor - 1.0) * math.exp(-delta_skill)
    p_tree_raw = 1.0 - (1.0 + x_raw) ** (-depth)
    x_sleep = (branching_factor - 1.0) * math.exp(-(delta_skill + delta_sleep))
    p_tree_sleep = 1.0 - (1.0 + x_sleep) ** (-depth)
    dominance_threshold_n = depth * (branching_factor - 1) + 1
    return {
        "p_shadow_flat": p_flat,
        "p_shadow_tree_no_sleep": p_tree_raw,
        "p_shadow_tree_with_sleep": p_tree_sleep,
        "p_shadow_tree_union_ub": min(1.0, depth * x_sleep),
        "dominance_threshold_n": float(dominance_threshold_n),
        "tree_strictly_dominates": 1.0 if p_tree_raw < p_flat else 0.0,
        "shadowing_reduction_ratio": p_flat / max(1e-12, p_tree_sleep),
    }


def correlated_feasibility_collapse_beta_binomial(
    num_checks: int,
    epsilon: float,
    rho: float = 0.20,
    citation_grounding: float = 1.0,
    optimality_o_prime: float = 0.90,
) -> dict[str, float]:
    """Corollary 81-C: Exchangeable Beta-Binomial correlated hard-check closure & verification leverage."""
    if num_checks < 1 or not (0.0 < epsilon < 1.0) or not (0.0 <= rho < 1.0):
        raise ValueError("Require num_checks >= 1, epsilon in (0, 1), rho in [0, 1)")

    def _p_joint(eps: float) -> float:
        if rho <= 1e-12:
            return (1.0 - eps) ** num_checks
        m = (1.0 / rho) - 1.0
        alpha = (1.0 - eps) * m
        prod = 1.0
        for j in range(num_checks):
            prod *= (alpha + j) / (m + j)
        return prod

    p_indep = (1.0 - epsilon) ** num_checks
    p_corr = _p_joint(epsilon)
    p_upper = 1.0 - epsilon
    # Central finite difference for |dE[S]/d_eps|
    h_step = min(1e-5, epsilon * 0.1, (1.0 - epsilon) * 0.1)
    dp_deps = (_p_joint(epsilon + h_step) - _p_joint(epsilon - h_step)) / (2.0 * h_step)
    d_s_d_eps_mag = 0.4 * citation_grounding + 0.6 * optimality_o_prime * abs(dp_deps)
    d_s_d_o = 0.6 * p_corr
    return {
        "p_feasible_indep_lb": p_indep,
        "p_feasible_correlated": p_corr,
        "p_feasible_upper": p_upper,
        "fkg_sandwich_holds": 1.0 if (p_indep - 1e-12 <= p_corr <= p_upper + 1e-12) else 0.0,
        "dS_deps_mag": d_s_d_eps_mag,
        "dS_dO": d_s_d_o,
        "verification_vs_opt_ratio": d_s_d_eps_mag / max(1e-12, d_s_d_o),
    }


def subgaussian_turn0_context_dilution(
    n_relevant: int,
    l_hist: int,
    l_flat: int,
    logit_margin: float = 5.0,
    distractor_sigma: float = 1.0,
) -> dict[str, float]:
    """Corollary 82-C: Sub-Gaussian distractor softmax SNR dilution via LogSumExp / Jensen."""
    if n_relevant < 1 or l_hist < 0 or l_flat <= l_hist or distractor_sigma < 0.0:
        raise ValueError("Invalid parameters for subgaussian_turn0_context_dilution")
    mgf = math.exp(0.5 * (distractor_sigma ** 2))
    e_delta = math.exp(logit_margin)
    alpha_hist_sg = e_delta / (e_delta + (n_relevant - 1 + l_hist) * mgf)
    alpha_flat_sg = e_delta / (e_delta + (n_relevant - 1 + l_flat) * mgf)
    alpha_hist_unif = e_delta / (e_delta + (n_relevant - 1 + l_hist))
    alpha_flat_unif = e_delta / (e_delta + (n_relevant - 1 + l_flat))
    ratio_sg = alpha_hist_sg / alpha_flat_sg
    ratio_unif = alpha_hist_unif / alpha_flat_unif
    return {
        "mgf_factor": mgf,
        "alpha_hist_subgaussian": alpha_hist_sg,
        "alpha_flat_subgaussian": alpha_flat_sg,
        "snr_degradation_subgaussian": ratio_sg,
        "snr_degradation_uniform": ratio_unif,
        "variance_amplifies_dilution": 1.0 if ratio_sg >= ratio_unif - 1e-12 else 0.0,
    }


def wald_inverse_gaussian_cliff_cdf(
    budget: float,
    mu_crit: float,
    lam: float,
    s_star: float = 0.661,
) -> dict[str, float]:
    """Corollary 83-C: Wald Inverse-Gaussian first-passage survival-complement CDF on (0, inf)."""
    if budget < 0.0 or mu_crit <= 0.0 or lam <= 0.0 or not (0.0 <= s_star <= 1.0):
        raise ValueError("Invalid parameters for wald_inverse_gaussian_cliff_cdf")
    if budget <= 0.0:
        return {"completion_prob": 0.0, "expected_score": 0.0}

    def _phi(z: float) -> float:
        return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))

    rt = math.sqrt(lam / budget)
    z1 = rt * (budget / mu_crit - 1.0)
    z2 = -rt * (budget / mu_crit + 1.0)
    # Numerically stable second term when 2*lam/mu_crit is large: exp(a)*Phi(z2) using erfc asymptotic
    a = (2.0 * lam) / mu_crit
    if a > 500.0 and z2 < -5.0:
        # Mills ratio: exp(a) * Phi(z2) ~ exp(a - z2^2/2) / (|z2| * sqrt(2*pi))
        exponent = a - 0.5 * (z2 ** 2)
        term2 = math.exp(exponent) / (abs(z2) * math.sqrt(2.0 * math.pi)) if exponent > -700.0 else 0.0
    else:
        term2 = math.exp(a) * _phi(z2)
    cdf = max(0.0, min(1.0, _phi(z1) + term2))
    return {
        "completion_prob": cdf,
        "expected_score": s_star * cdf,
    }


# ---------------------------------------------------------------------------
# Iterations 71-74 — Theorems 90-91: Constraint Repair & Row-Aware Provenance
# ---------------------------------------------------------------------------

def iterative_constraint_repair_convergence(
    num_checks: int = 23,
    eps_0: float = 0.15,
    repair_rate_q: float = 0.65,
    rounds: int = 3,
    optimality_o_prime: float = 0.956,
    target_delta: float = 0.05,
) -> dict[str, float]:
    """Theorem 90: Doubly-exponential [h=1] recovery & logarithmic repair horizon bound."""
    if num_checks < 1 or not (0.0 < eps_0 < 1.0) or not (0.0 < repair_rate_q < 1.0):
        raise ValueError("Invalid parameters for iterative_constraint_repair_convergence")
    if rounds < 0 or not (0.0 <= optimality_o_prime <= 1.0) or not (0.0 < target_delta < 1.0):
        raise ValueError("Invalid rounds/optimality/target_delta")
    eps_r = eps_0 * ((1.0 - repair_rate_q) ** rounds)
    p_base = (1.0 - eps_0) ** num_checks
    p_after = (1.0 - eps_r) ** num_checks
    p_bernoulli_lb = max(0.0, 1.0 - num_checks * eps_r)
    bonus_gain = 0.6 * optimality_o_prime * (p_after - p_base)
    r_star = max(
        0,
        math.ceil(math.log(max(1e-12, (num_checks * eps_0) / target_delta)) / math.log(1.0 / (1.0 - repair_rate_q))),
    )
    return {
        "eps_after_rounds": eps_r,
        "p_feasible_baseline": p_base,
        "p_feasible_after_repair": p_after,
        "p_feasible_bernoulli_lb": p_bernoulli_lb,
        "closure_lift_ratio": p_after / max(1e-12, p_base),
        "expected_bonus_recovery": bonus_gain,
        "r_star_rounds": float(r_star),
    }


def row_aware_provenance_and_fallback_bound(
    num_unique_strings: int = 600,
    window_strings: int = 12,
    p_search_tok: float = 0.0,
    k_list: int = 40,
    n_mcp_records: int = 35,
    rho_match: float = 0.95,
) -> dict[str, float]:
    """Theorem 91: Row-aware .xlsx co-occurrence preservation & Search-to-List MCP fallback recall."""
    if num_unique_strings < 2 or window_strings < 1 or k_list < 1 or n_mcp_records < 1:
        raise ValueError("Counts must be positive")
    if not (0.0 <= p_search_tok <= 1.0 and 0.0 <= rho_match <= 1.0):
        raise ValueError("Probabilities must lie in [0, 1]")
    shared_strings_recall_ub = min(1.0, (2.0 * window_strings) / float(num_unique_strings))
    rho_row_aware = 1.0
    rho_list = min(1.0, k_list / float(n_mcp_records)) * rho_match
    rho_fallback = p_search_tok + (1.0 - p_search_tok) * rho_list
    return {
        "shared_strings_row_recall_ub": shared_strings_recall_ub,
        "row_aware_recall": rho_row_aware,
        "row_recall_gain_factor": rho_row_aware / max(1e-12, shared_strings_recall_ub),
        "rho_search_only": p_search_tok,
        "rho_list_fallback_combined": rho_fallback,
        "fallback_dominates_max": 1.0 if rho_fallback >= max(p_search_tok, rho_list) - 1e-12 else 0.0,
    }


# ---------------------------------------------------------------------------
# Iterations 75-78 — Theorems 92-94: KV-Epoch Compaction, Batching & Pareto
# ---------------------------------------------------------------------------

def optimal_kv_compaction_epoch(
    w_min: int = 8,
    cache_discount_gamma: float = 0.10,
    write_multiplier: float = 1.0,
    delta_l: float = 1500.0,
    compacted_delta: float = 250.0,
    prefix_l0: float = 6000.0,
    horizon_t: int = 60,
) -> dict[str, float]:
    """Theorem 92: Scale-invariant square-root optimal KV-cache compaction epoch E* & cost/hit comparison."""
    if w_min < 1 or horizon_t < 1 or delta_l <= 0.0 or compacted_delta < 0.0 or prefix_l0 < 0.0:
        raise ValueError("Invalid dimensions for optimal_kv_compaction_epoch")
    if not (0.0 < cache_discount_gamma < 1.0) or write_multiplier < cache_discount_gamma:
        raise ValueError("Require 0 < gamma < 1 and write_multiplier >= gamma")
    alpha_miss = write_multiplier - cache_discount_gamma
    e_star_cont = math.sqrt((2.0 * alpha_miss * float(w_min)) / cache_discount_gamma)
    e_star = max(1, round(e_star_cont))

    def _epoch_cost(e_val: float) -> float:
        return (alpha_miss * w_min * delta_l) / e_val + 0.5 * cache_discount_gamma * (e_val - 1.0) * delta_l

    cost_sliding = _epoch_cost(1.0)
    cost_optimal = _epoch_cost(float(e_star))

    # Exact episode uncached tokens under sliding (E=1) vs block-aligned epoch (E=E*)
    def _simulate_episode_tokens(e_val: int) -> tuple[float, float, float]:
        total_prompt = 0.0
        total_uncached = 0.0
        prev_cutoff = 0
        for t in range(1, horizon_t + 1):
            n_obs = t - 1
            cutoff = ((max(0, n_obs - w_min)) // e_val) * e_val
            uncompacted_obs = n_obs - cutoff
            prompt_t = prefix_l0 + cutoff * compacted_delta + uncompacted_obs * delta_l
            if t == 1:
                uncached_t = prompt_t
            elif cutoff > prev_cutoff:
                newly_compacted = cutoff - prev_cutoff
                uncached_t = newly_compacted * compacted_delta + uncompacted_obs * delta_l
            else:
                # Bit-for-bit append-only prefix: only the single new observation is uncached!
                uncached_t = delta_l
            total_prompt += prompt_t
            total_uncached += min(prompt_t, uncached_t)
            prev_cutoff = cutoff
        hit_rate = 1.0 - (total_uncached / max(1.0, total_prompt))
        billed = total_uncached * write_multiplier + (total_prompt - total_uncached) * cache_discount_gamma
        return total_uncached, hit_rate, billed

    u_slide, eta_slide, bill_slide = _simulate_episode_tokens(1)
    u_opt, eta_opt, bill_opt = _simulate_episode_tokens(e_star)
    return {
        "e_star_continuous": e_star_cont,
        "e_star_int": float(e_star),
        "epoch_cost_sliding_per_turn": cost_sliding,
        "epoch_cost_optimal_per_turn": cost_optimal,
        "epoch_cost_reduction_factor": cost_sliding / max(1e-12, cost_optimal),
        "episode_uncached_sliding": u_slide,
        "episode_uncached_optimal": u_opt,
        "uncached_reduction_pct": 100.0 * (u_slide - u_opt) / max(1.0, u_slide),
        "episode_cache_hit_sliding": eta_slide,
        "episode_cache_hit_optimal": eta_opt,
        "episode_billed_sliding": bill_slide,
        "episode_billed_optimal": bill_opt,
        "episode_billed_savings_pct": 100.0 * (bill_slide - bill_opt) / max(1.0, bill_slide),
        "mean_verbatim_memory_sliding": float(w_min),
        "mean_verbatim_memory_optimal": float(w_min) + 0.5 * (e_star - 1.0),
    }


def batching_cliff_and_reread_savings(
    mu_gather: float = 40.0,
    mu_synth: float = 15.0,
    lambda_shape: float = 220.0,
    budget_b: float = 60.0,
    batch_factor_k: float = 2.0,
    dup_reads_n: int = 5,
    doc_tokens: float = 4000.0,
    ptr_tokens: float = 80.0,
    s_star: float = 0.66,
) -> dict[str, float]:
    """Theorem 93: SHA-256 duplicate-read token savings & parallel multi-tool batching IG cliff shift."""
    if mu_gather <= 0.0 or mu_synth < 0.0 or lambda_shape <= 0.0 or budget_b <= 0.0 or batch_factor_k < 1.0:
        raise ValueError("Invalid parameters for batching_cliff_and_reread_savings")
    mu_seq = mu_gather + mu_synth
    mu_batch = (mu_gather / batch_factor_k) + mu_synth
    cliff_shift = mu_seq - mu_batch
    ig_seq = wald_inverse_gaussian_cliff_cdf(budget_b, mu_crit=mu_seq, lam=lambda_shape, s_star=s_star)
    ig_batch = wald_inverse_gaussian_cliff_cdf(budget_b, mu_crit=mu_batch, lam=lambda_shape, s_star=s_star)
    dedup_savings = max(0, dup_reads_n) * max(0.0, doc_tokens - ptr_tokens)
    return {
        "mu_sequential": mu_seq,
        "mu_batched": mu_batch,
        "cliff_shift_turns": cliff_shift,
        "effective_speedup": mu_seq / max(1e-12, mu_batch),
        "completion_prob_seq": ig_seq["completion_prob"],
        "completion_prob_batch": ig_batch["completion_prob"],
        "expected_score_seq": ig_seq["expected_score"],
        "expected_score_batch": ig_batch["expected_score"],
        "reread_dedup_token_savings": dedup_savings,
    }


def evaluate_pareto_harness_dominance(
    w_min: int = 8,
    cache_discount_gamma: float = 0.10,
    mu_gather: float = 40.0,
    mu_synth: float = 15.0,
    budget_b: float = 60.0,
    batch_factor_k: float = 2.0,
    reread_rate_baseline: float = 0.095,
    reread_suppression_eff: float = 0.80,
    ttft_uncached_sec_per_10k: float = 1.2,
    ttft_cached_sec_per_10k: float = 0.25,
    decode_sec_per_turn: float = 1.8,
) -> dict[str, float]:
    """Theorem 94: Evaluate 5-axis multi-objective Pareto dominance of optimized vs sliding-window harness."""
    kv = optimal_kv_compaction_epoch(
        w_min=w_min,
        cache_discount_gamma=cache_discount_gamma,
        horizon_t=int(round(budget_b)),
    )
    bt = batching_cliff_and_reread_savings(
        mu_gather=mu_gather,
        mu_synth=mu_synth,
        budget_b=budget_b,
        batch_factor_k=batch_factor_k,
    )
    # Wall-clock latency approximation (turns * decode + cached/uncached prefill time)
    t_seq = bt["mu_sequential"]
    t_opt = bt["mu_batched"]
    u_slide = kv["episode_uncached_sliding"]
    c_slide = u_slide * (kv["episode_cache_hit_sliding"] / max(1e-9, 1.0 - kv["episode_cache_hit_sliding"]))
    u_opt = kv["episode_uncached_optimal"] / bt["effective_speedup"]
    c_opt = u_opt * (kv["episode_cache_hit_optimal"] / max(1e-9, 1.0 - kv["episode_cache_hit_optimal"]))

    lat_slide = t_seq * decode_sec_per_turn + (u_slide / 10000.0) * ttft_uncached_sec_per_10k + (c_slide / 10000.0) * ttft_cached_sec_per_10k
    lat_opt = t_opt * decode_sec_per_turn + (u_opt / 10000.0) * ttft_uncached_sec_per_10k + (c_opt / 10000.0) * ttft_cached_sec_per_10k

    bill_slide = kv["episode_billed_sliding"]
    bill_opt = kv["episode_billed_optimal"] / bt["effective_speedup"]
    thrash_slide = reread_rate_baseline
    thrash_opt = reread_rate_baseline * (1.0 - reread_suppression_eff)
    timeout_slide = 1.0 - bt["completion_prob_seq"]
    timeout_opt = 1.0 - bt["completion_prob_batch"]
    score_slide = bt["expected_score_seq"]
    score_opt = bt["expected_score_batch"]

    strict_dom = (
        score_opt >= score_slide - 1e-12
        and bill_opt < bill_slide
        and lat_opt < lat_slide
        and thrash_opt < thrash_slide
        and timeout_opt < timeout_slide
    )
    return {
        "score_slide": score_slide,
        "score_opt": score_opt,
        "billed_cost_slide": bill_slide,
        "billed_cost_opt": bill_opt,
        "billed_cost_reduction_pct": 100.0 * (bill_slide - bill_opt) / max(1.0, bill_slide),
        "latency_slide_sec": lat_slide,
        "latency_opt_sec": lat_opt,
        "latency_reduction_pct": 100.0 * (lat_slide - lat_opt) / max(1.0, lat_slide),
        "thrash_rate_slide": thrash_slide,
        "thrash_rate_opt": thrash_opt,
        "timeout_risk_slide": timeout_slide,
        "timeout_risk_opt": timeout_opt,
        "strict_5axis_pareto_dominance": 1.0 if strict_dom else 0.0,
    }


# ---------------------------------------------------------------------------
# Iterations 79-82 — Theorems 95-97: Shell Transpilation, Tail Compression & 6-Axis Pareto
# ---------------------------------------------------------------------------

def shell_transpilation_retry_savings(
    n_py_ops: int = 20,
    p_quote: float = 0.145,
    p_import_probe: float = 0.035,
    mean_turn_tokens: float = 22000.0,
    mean_turn_sec: float = 7.5,
    mu_base: float = 72.5,
    lam: float = 350.0,
    budget_b: float = 60.0,
    s_star: float = 0.661,
) -> dict[str, float]:
    """Theorem 95: Expected wasted turns, tokens, latency & Wald IG cliff shift eliminated by AST shell transpilation."""
    p_avoid = p_quote + p_import_probe
    if n_py_ops < 1 or not (0.0 <= p_avoid < 1.0) or mean_turn_tokens < 0.0 or mean_turn_sec < 0.0:
        raise ValueError("Invalid parameters for shell_transpilation_retry_savings")
    wasted_turns = n_py_ops * (p_avoid / (1.0 - p_avoid))
    token_savings = wasted_turns * mean_turn_tokens
    latency_savings_sec = wasted_turns * mean_turn_sec
    mu_after = max(5.0, mu_base - wasted_turns)
    ig_before = wald_inverse_gaussian_cliff_cdf(budget_b, mu_crit=mu_base, lam=lam, s_star=s_star)
    ig_after = wald_inverse_gaussian_cliff_cdf(budget_b, mu_crit=mu_after, lam=lam, s_star=s_star)
    return {
        "p_avoidable_failure": p_avoid,
        "expected_wasted_turns_eliminated": wasted_turns,
        "expected_prompt_tokens_saved": token_savings,
        "expected_latency_sec_saved": latency_savings_sec,
        "completion_prob_before": ig_before["completion_prob"],
        "completion_prob_after": ig_after["completion_prob"],
        "expected_score_lift": ig_after["expected_score"] - ig_before["expected_score"],
    }


def pareto_observation_distillation_bound(
    x_min_bytes: float = 3000.0,
    pareto_alpha: float = 1.08,
    cap_bytes: float = 16000.0,
    raw_max_bytes: float = 92000.0,
    tail_fraction: float = 0.35,
    traceback_bytes: float = 1200.0,
) -> dict[str, float]:
    """Theorem 96: Heavy-tail Pareto observation mean/variance compression & tail-traceback recall comparison."""
    if x_min_bytes <= 0.0 or pareto_alpha <= 1.0 or cap_bytes <= x_min_bytes or raw_max_bytes <= cap_bytes:
        raise ValueError("Invalid parameters for pareto_observation_distillation_bound")
    if not (0.0 < tail_fraction < 1.0) or traceback_bytes < 0.0:
        raise ValueError("Invalid tail_fraction or traceback_bytes")

    # Truncated Pareto mean E[min(L, M)] = x_m/(alpha-1) * (alpha - (x_m/M)^(alpha-1))
    def _trunc_mean(cap: float) -> float:
        return (x_min_bytes / (pareto_alpha - 1.0)) * (pareto_alpha - ((x_min_bytes / cap) ** (pareto_alpha - 1.0)))

    e_raw = _trunc_mean(raw_max_bytes)
    e_cap = _trunc_mean(cap_bytes)
    p95_raw = min(raw_max_bytes, x_min_bytes * (0.05 ** (-1.0 / pareto_alpha)))
    p95_cap = min(cap_bytes, p95_raw)
    # Probability an output exceeds cap_bytes (where blind head-only slicing drops tail tracebacks!)
    p_exceed_cap = (x_min_bytes / cap_bytes) ** pareto_alpha
    r_tail_head_only = 1.0 - p_exceed_cap
    r_tail_distill = 1.0 if (tail_fraction * cap_bytes) >= traceback_bytes else (tail_fraction * cap_bytes) / max(1.0, traceback_bytes)
    return {
        "mean_bytes_raw_capped92k": e_raw,
        "mean_bytes_distilled": e_cap,
        "mean_byte_reduction_pct": 100.0 * (e_raw - e_cap) / max(1.0, e_raw),
        "p95_bytes_raw": p95_raw,
        "p95_bytes_distilled": p95_cap,
        "p95_spike_reduction_pct": 100.0 * (p95_raw - p95_cap) / max(1.0, p95_raw),
        "tail_traceback_recall_head_only": r_tail_head_only,
        "tail_traceback_recall_distilled": r_tail_distill,
    }


def evaluate_6axis_pareto_dominance(
    total_files_m: int = 35,
    inspected_files_m: int = 10,
    critical_meta_files_k: int = 2,
    meta_weight_frac: float = 0.306,
    p_reason: float = 0.70,
    eps_meta: float = 0.05,
) -> dict[str, float]:
    """Theorem 97: Universal Turn-0 metadata recall gain & 6-axis strict Pareto dominance verification."""
    if total_files_m < 2 or not (1 <= critical_meta_files_k <= inspected_files_m <= total_files_m):
        raise ValueError("Invalid workspace file counts for evaluate_6axis_pareto_dominance")
    p_unguided = math.comb(total_files_m - critical_meta_files_k, inspected_files_m - critical_meta_files_k) / math.comb(total_files_m, inspected_files_m)
    p_indexed = 1.0 - eps_meta
    meta_score_gain = meta_weight_frac * p_reason * max(0.0, p_indexed - p_unguided)

    p5 = evaluate_pareto_harness_dominance()
    sh = shell_transpilation_retry_savings()
    ob = pareto_observation_distillation_bound()

    exec_fail_base = 0.203
    exec_fail_opt = max(0.0, exec_fail_base - sh["p_avoidable_failure"] * 0.75)
    strict_6axis = (
        p5["strict_5axis_pareto_dominance"] == 1.0
        and meta_score_gain > 0.0
        and exec_fail_opt < exec_fail_base
        and ob["p95_bytes_distilled"] < ob["p95_bytes_raw"]
        and ob["tail_traceback_recall_distilled"] > ob["tail_traceback_recall_head_only"]
    )
    return {
        "unguided_meta_discovery_prob": p_unguided,
        "indexed_meta_discovery_prob": p_indexed,
        "expected_meta_score_gain": meta_score_gain,
        "exec_fail_rate_base": exec_fail_base,
        "exec_fail_rate_opt": exec_fail_opt,
        "p95_spike_reduction_pct": ob["p95_spike_reduction_pct"],
        "strict_6axis_pareto_dominance": 1.0 if strict_6axis else 0.0,
    }


# ---------------------------------------------------------------------------
# Iterations 83-86 — Theorems 98-100: Dual-Horizon Sandwich & Prefix Factoring
# ---------------------------------------------------------------------------

def stratified_coverage_anti_satisficing_bound(
    total_strata_d: int = 7,
    critical_strata_k: int = 4,
    premature_d: int = 3,
    theta_cov: float = 0.65,
    remaining_steps: int = 60,
    reserve_steps: int = 20,
) -> dict[str, float]:
    """Theorem 98: Hypergeometric cross-stratum recall lift & budget-gated zero-cliff safety."""
    if total_strata_d < 2 or not (1 <= critical_strata_k <= total_strata_d):
        raise ValueError("Invalid total_strata_d or critical_strata_k")
    if not (0 <= premature_d <= total_strata_d) or not (0.0 < theta_cov <= 1.0):
        raise ValueError("Invalid premature_d or theta_cov")

    def _p_all(d: int) -> float:
        if d < critical_strata_k:
            return 0.0
        return math.comb(total_strata_d - critical_strata_k, d - critical_strata_k) / math.comb(total_strata_d, d)

    d_min = min(total_strata_d, math.ceil(theta_cov * total_strata_d))
    gate_fires = remaining_steps > reserve_steps and premature_d < d_min
    d_after = d_min if gate_fires else premature_d
    p_before = _p_all(premature_d)
    p_after = _p_all(d_after)
    return {
        "d_min_target": float(d_min),
        "gate_fires": 1.0 if gate_fires else 0.0,
        "p_all_before": p_before,
        "p_all_after": p_after,
        "p_all_lift": p_after - p_before,
        "single_stratum_hit_before": premature_d / float(total_strata_d),
        "single_stratum_hit_after": d_after / float(total_strata_d),
        "added_timeout_risk": 0.0,
    }


def prefix_factored_dossier_compression(
    num_files_m: int = 56,
    num_dirs_d: int = 8,
    avg_dir_len: float = 34.0,
    avg_name_len: float = 30.0,
    json_key_overhead: float = 26.0,
    horizon_t: int = 80,
) -> dict[str, float]:
    """Theorem 99: Exact lossless compression ratio & cumulative Turn-0 token savings of prefix-factored dossiers."""
    if num_files_m < 1 or num_dirs_d < 1 or num_dirs_d > num_files_m:
        raise ValueError("Require 1 <= num_dirs_d <= num_files_m")
    l_flat = float(num_files_m) * (avg_dir_len + avg_name_len + json_key_overhead)
    l_grouped = float(num_dirs_d) * (avg_dir_len + 8.0) + float(num_files_m) * (avg_name_len + 4.0)
    ratio = l_flat / max(1.0, l_grouped)
    saved_chars = max(0.0, l_flat - l_grouped)
    cum_tokens_saved = (saved_chars / 4.0) * float(horizon_t)
    return {
        "flat_chars": l_flat,
        "grouped_chars": l_grouped,
        "compression_ratio": ratio,
        "char_reduction_pct": 100.0 * saved_chars / max(1.0, l_flat),
        "cumulative_tokens_saved": cum_tokens_saved,
    }


def dual_horizon_sandwich_optimality(
    q_early: float = 0.35,
    q_late: float = 0.30,
    s_low_cov: float = 0.08,
    s_high_cov: float = 0.42,
    s_bats_recovery: float = 0.35,
    s_mid: float = 0.48,
) -> dict[str, float]:
    """Theorem 100: Expected score dominance of Dual-Horizon Sandwich over blind, BATS-only, and coverage-only."""
    q_mid = 1.0 - q_early - q_late
    if q_early < 0.0 or q_late < 0.0 or q_mid < 0.0:
        raise ValueError("Event probabilities q_early + q_late must be <= 1.0")
    e_blind = q_early * s_low_cov + q_mid * s_mid + q_late * 0.0
    e_bats = q_early * s_low_cov + q_mid * s_mid + q_late * s_bats_recovery
    e_cov_only = q_early * s_high_cov + q_mid * s_mid + q_late * 0.0
    e_dual = q_early * s_high_cov + q_mid * s_mid + q_late * s_bats_recovery
    strict_dom = e_dual > max(e_blind, e_bats, e_cov_only)
    return {
        "expected_score_blind": e_blind,
        "expected_score_bats_only": e_bats,
        "expected_score_cov_only": e_cov_only,
        "expected_score_dual_sandwich": e_dual,
        "gain_over_best_single_sided": e_dual - max(e_blind, e_bats, e_cov_only),
        "strict_dominance": 1.0 if strict_dom else 0.0,
    }


# ---------------------------------------------------------------------------
# Iterations 87-90 — Theorems 101-103: Executable Package & Register Closure
# ---------------------------------------------------------------------------

def register_forfeit_asymmetry_bound(
    p_phys: float = 0.321,
    q_before: float = 0.148,
    q_after: float = 0.85,
    mean_clauses_per_family: float = 1.5,
    total_hard_reqs: int = 27,
    superseded_contaminated_before: bool = False,
    superseded_contaminated_after: bool = False,
) -> dict[str, float]:
    """Theorem 101: Asymmetric Register-Forfeit Law & zero-physics-change multiplicative lift."""
    if not (0.0 <= p_phys <= 1.0):
        raise ValueError("p_phys must lie in [0, 1]")
    if not (0.0 < q_before <= 1.0) or not (0.0 < q_after <= 1.0):
        raise ValueError("q_before and q_after must lie in (0, 1]")
    if mean_clauses_per_family < 1.0 or total_hard_reqs < 1:
        raise ValueError("Require mean_clauses_per_family >= 1.0 and total_hard_reqs >= 1")
    z0 = 0.0 if superseded_contaminated_before else 1.0
    z1 = 0.0 if superseded_contaminated_after else 1.0
    p_cred_before = p_phys * (q_before ** mean_clauses_per_family) * z0
    p_cred_after = p_phys * (q_after ** mean_clauses_per_family) * z1
    h_prob_before = (q_before ** total_hard_reqs) * z0
    h_prob_after = (q_after ** total_hard_reqs) * z1
    mult = (p_cred_after / p_cred_before) if p_cred_before > 0.0 else float("inf")
    return {
        "p_cred_before": p_cred_before,
        "p_cred_after": p_cred_after,
        "credit_forfeit_fraction_before": 1.0 - (q_before ** mean_clauses_per_family) * z0,
        "credit_forfeit_fraction_after": 1.0 - (q_after ** mean_clauses_per_family) * z1,
        "h_unlock_prob_before": h_prob_before,
        "h_unlock_prob_after": h_prob_after,
        "zero_physics_change_multiplier": mult,
    }


def package_parse_closure_bound(
    num_artifacts_m: int = 4,
    per_artifact_defect_delta: float = 0.096,
    audit_fn_rate_eta: float = 0.02,
    repair_prob_rho: float = 0.85,
    repair_rounds_r: int = 2,
    cond_score_given_valid: float = 0.40,
) -> dict[str, float]:
    """Theorem 102: Zero-tolerance package parse-closure validity lift at zero clean-package LLM cost."""
    if num_artifacts_m < 1 or repair_rounds_r < 1:
        raise ValueError("Require num_artifacts_m >= 1 and repair_rounds_r >= 1")
    if not (0.0 <= per_artifact_defect_delta < 1.0):
        raise ValueError("per_artifact_defect_delta must lie in [0, 1)")
    if not (0.0 <= audit_fn_rate_eta < 1.0) or not (0.0 < repair_prob_rho <= 1.0):
        raise ValueError("Invalid audit_fn_rate_eta or repair_prob_rho")
    p_valid_naive = (1.0 - per_artifact_defect_delta) ** num_artifacts_m
    defect_prob = 1.0 - p_valid_naive
    residual_fail = defect_prob * (audit_fn_rate_eta + (1.0 - audit_fn_rate_eta) * ((1.0 - repair_prob_rho) ** repair_rounds_r))
    p_valid_audited = 1.0 - residual_fail
    score_lift = (p_valid_audited - p_valid_naive) * cond_score_given_valid
    return {
        "p_valid_naive": p_valid_naive,
        "p_valid_audited": p_valid_audited,
        "validity_gain": p_valid_audited - p_valid_naive,
        "expected_score_lift": score_lift,
        "clean_package_llm_cost": 0.0,
    }


def three_gate_multiplicative_closure_dominance(
    p_phys: float = 0.45,
    econ_opt: float = 0.85,
    q_before: float = 0.15,
    q_after: float = 0.90,
    mean_clauses: float = 1.4,
    total_hard_reqs: int = 20,
    num_artifacts_m: int = 4,
    defect_delta: float = 0.096,
    p_timeout_base: float = 0.20,
    p_timeout_bats: float = 0.02,
) -> dict[str, float]:
    """Theorem 103: Three-Gate Multiplicative Closure & 7-Axis Strict Pareto Dominance."""
    reg = register_forfeit_asymmetry_bound(
        p_phys=p_phys,
        q_before=q_before,
        q_after=q_after,
        mean_clauses_per_family=mean_clauses,
        total_hard_reqs=total_hard_reqs,
    )
    pkg = package_parse_closure_bound(
        num_artifacts_m=num_artifacts_m,
        per_artifact_defect_delta=defect_delta,
    )
    s_inner_base = 0.4 * reg["p_cred_before"] + 0.6 * reg["h_unlock_prob_before"] * econ_opt
    s_inner_reg = 0.4 * reg["p_cred_after"] + 0.6 * reg["h_unlock_prob_after"] * econ_opt

    e_blind = (1.0 - p_timeout_base) * pkg["p_valid_naive"] * s_inner_base
    e_gate1_only = (1.0 - p_timeout_base) * pkg["p_valid_audited"] * s_inner_base
    e_gate2_only = (1.0 - p_timeout_base) * pkg["p_valid_naive"] * s_inner_reg
    e_gate3_only = (1.0 - p_timeout_bats) * pkg["p_valid_naive"] * s_inner_base
    e_three_gate = (1.0 - p_timeout_bats) * pkg["p_valid_audited"] * s_inner_reg

    strict_dom = (
        e_three_gate > max(e_blind, e_gate1_only, e_gate2_only, e_gate3_only)
        and pkg["p_valid_audited"] > pkg["p_valid_naive"]
        and reg["p_cred_after"] > reg["p_cred_before"]
    )
    return {
        "expected_score_blind": e_blind,
        "expected_score_gate1_only": e_gate1_only,
        "expected_score_gate2_only": e_gate2_only,
        "expected_score_gate3_only": e_gate3_only,
        "expected_score_three_gate": e_three_gate,
        "added_timeout_risk": 0.0,
        "strict_7axis_pareto_dominance": 1.0 if strict_dom else 0.0,
    }


# ---------------------------------------------------------------------------
# Iterations 91-94 — Theorems 104-106: Fervo Flexible Dispatch, DAS/DTS & EGS
# ---------------------------------------------------------------------------

def flexible_reasoning_dispatch_pareto_bound(
    pi_low: float = 0.45,
    pi_med: float = 0.30,
    pi_high: float = 0.25,
    mu_low: float = 600.0,
    mu_med: float = 2000.0,
    mu_high: float = 6000.0,
    mean_input_tokens: float = 40000.0,
    cache_hit_rate: float = 0.762,
    c_in_per_m: float = 4.0,
    c_cache_per_m: float = 0.40,
    c_out_per_m: float = 20.0,
    horizon_t: int = 80,
) -> dict[str, float]:
    """Theorem 104: Exact output-token & dollar-cost reduction of Flexible Reasoning Dispatch + KV-cache synergy."""
    if abs((pi_low + pi_med + pi_high) - 1.0) > 1e-6 or min(pi_low, pi_med, pi_high) < 0.0:
        raise ValueError("Phase fractions pi_low + pi_med + pi_high must sum to 1.0")
    if not (0.0 <= cache_hit_rate < 1.0) or not (0.0 < mu_low <= mu_med <= mu_high):
        raise ValueError("Invalid cache_hit_rate or thinking-token means")
    mu_flex = pi_low * mu_low + pi_med * mu_med + pi_high * mu_high
    delta_out = 1.0 - (mu_flex / mu_high)

    def _ep_cost(rho: float, out_tok: float) -> float:
        in_cost = mean_input_tokens * ((1.0 - rho) * c_in_per_m + rho * c_cache_per_m) / 1e6
        out_cost = out_tok * c_out_per_m / 1e6
        return horizon_t * (in_cost + out_cost)

    c_const = _ep_cost(cache_hit_rate, mu_high)
    c_flex = _ep_cost(cache_hit_rate, mu_flex)
    c_const_nocache = _ep_cost(0.0, mu_high)
    c_flex_nocache = _ep_cost(0.0, mu_flex)
    frac_save_cached = (c_const - c_flex) / c_const
    frac_save_nocache = (c_const_nocache - c_flex_nocache) / c_const_nocache
    return {
        "output_token_reduction_frac": delta_out,
        "episode_cost_const_high_usd": c_const,
        "episode_cost_flex_usd": c_flex,
        "dollar_savings_usd": c_const - c_flex,
        "total_cost_reduction_frac": frac_save_cached,
        "total_cost_reduction_nocache_frac": frac_save_nocache,
        "kv_cache_synergy_gain": frac_save_cached - frac_save_nocache,
    }


def das_dts_stall_and_wallclock_safety_bound(
    max_steps: int = 90,
    timeout_sec: float = 21600.0,
    mean_step_sec_heavy: float = 320.0,
    stall_threshold_k: int = 3,
    low_step_usd: float = 0.025,
    high_step_usd: float = 0.140,
    unmitigated_stall_steps: int = 12,
) -> dict[str, float]:
    """Theorem 105: Bounded thermal-drawdown stall spend & dual turn/wall-clock reserve trigger."""
    if max_steps < 5 or timeout_sec <= 60.0 or stall_threshold_k < 1:
        raise ValueError("Invalid parameters for das_dts_stall_and_wallclock_safety_bound")
    r_wall = min(max(180.0, 0.15 * timeout_sec), 900.0)
    r_turn = min(max(12, int(round(0.22 * max_steps))), 22)
    step_at_wall_trigger = int(max(1, (timeout_sec - r_wall) // max(1.0, mean_step_sec_heavy)))
    step_at_turn_trigger = max(1, max_steps - r_turn)
    wall_trigger_fires_earlier = step_at_wall_trigger < step_at_turn_trigger
    capped_stall_usd = stall_threshold_k * low_step_usd + high_step_usd
    naive_stall_usd = unmitigated_stall_steps * high_step_usd
    return {
        "wall_reserve_sec": r_wall,
        "turn_reserve_steps": float(r_turn),
        "step_at_wall_trigger": float(step_at_wall_trigger),
        "step_at_turn_trigger": float(step_at_turn_trigger),
        "wall_guard_prevents_timeout": 1.0 if wall_trigger_fires_earlier else 0.0,
        "capped_stall_cost_usd": capped_stall_usd,
        "naive_stall_cost_usd": naive_stall_usd,
        "stall_cost_reduction_factor": naive_stall_usd / max(1e-9, capped_stall_usd),
    }


def egs_branch_extension_invariance(
    existing_domain_branches: int = 4,
    new_branch_leaves: int = 3,
    b_max_limit: int = 5,
) -> dict[str, float]:
    """Theorem 106: Verify b_max = 5 & depth = 3 invariance when adding domains.energy_datacenter."""
    new_domains_deg = existing_domain_branches + 1
    b_max_after = max(b_max_limit, new_domains_deg, new_branch_leaves)
    invariant = b_max_after <= b_max_limit
    return {
        "domains_degree_before": float(existing_domain_branches),
        "domains_degree_after": float(new_domains_deg),
        "b_max_after": float(b_max_after),
        "preserves_b_max_5": 1.0 if invariant else 0.0,
        "total_leaves_after": float(30 + new_branch_leaves),
    }


# ---------------------------------------------------------------------------
# Iterations 95-98 — Theorems 107, 108, 109:
# Fair-Share Stratified Mining, Parametric Deliverable Closure & Contradiction Graph
# ---------------------------------------------------------------------------


def stratified_mining_coverage_lift(
    n_docs: int = 16,
    greedy_visited_docs: int = 2,
    r_max: int = 120,
    m_hard_families: int = 21,
) -> dict[str, float]:
    """Theorem 107: Hard-family recall and [h=1] gate-closure lift of fair-share stratified mining vs greedy."""
    if n_docs < 2 or not (1 <= greedy_visited_docs <= n_docs) or r_max < 2 * n_docs or m_hard_families < 1:
        raise ValueError("Require n_docs >= 2, 1 <= greedy_visited_docs <= n_docs, r_max >= 2*n_docs, m_hard >= 1")
    q_greedy = greedy_visited_docs / float(n_docs)
    q_bar = r_max / float(n_docs)
    m_bar = max(1.0, m_hard_families / float(n_docs))
    q_strat = 1.0 - math.exp(-q_bar / m_bar)
    recall_lift = q_strat / max(1e-12, q_greedy)
    p_h1_greedy = q_greedy ** m_hard_families
    p_h1_strat = q_strat ** m_hard_families
    return {
        "greedy_doc_coverage": q_greedy,
        "stratified_doc_coverage": 1.0,
        "expected_recall_greedy": q_greedy,
        "expected_recall_stratified": q_strat,
        "recall_lift_ratio": recall_lift,
        "p_h1_greedy": p_h1_greedy,
        "p_h1_stratified": p_h1_strat,
        "h1_survival_lift_ratio": p_h1_strat / max(1e-30, p_h1_greedy),
    }


def parametric_deliverable_closure_bound(
    k_items: int = 3,
    m_param_templates: int = 2,
    delta_omission: float = 0.35,
    repair_prob: float = 0.80,
    repair_rounds: int = 2,
) -> dict[str, float]:
    """Theorem 108: Package validity lift from parameterized set-expansion & companion symmetry closure."""
    if k_items < 1 or m_param_templates < 1 or not (0.0 < delta_omission < 1.0):
        raise ValueError("Require k_items >= 1, m_param_templates >= 1, delta_omission in (0, 1)")
    if not (0.0 < repair_prob <= 1.0) or repair_rounds < 1:
        raise ValueError("Require repair_prob in (0, 1] and repair_rounds >= 1")
    n_param_files = k_items * m_param_templates
    p_valid_unchecked = (1.0 - delta_omission) ** n_param_files
    p_valid_audited = p_valid_unchecked + (1.0 - p_valid_unchecked) * (1.0 - (1.0 - repair_prob) ** repair_rounds)
    return {
        "parametric_file_count": float(n_param_files),
        "p_valid_literal_only_audit": p_valid_unchecked,
        "p_valid_parametric_closure": p_valid_audited,
        "validity_lift_ratio": p_valid_audited / max(1e-12, p_valid_unchecked),
        "absolute_validity_gain": p_valid_audited - p_valid_unchecked,
    }


def contradiction_graph_recall_lift(
    n_docs: int = 20,
    k_read: int = 10,
    eps_parse: float = 0.10,
    digest_tokens: int = 160,
    prompt_tokens: int = 4000,
) -> dict[str, float]:
    """Theorem 109: Cross-document numerical/revision contradiction recall lift & anti-dilution check."""
    if n_docs < 2 or not (1 <= k_read <= n_docs) or not (0.0 <= eps_parse < 1.0) or prompt_tokens <= 0:
        raise ValueError("Invalid inputs for contradiction_graph_recall_lift")
    p_naive = (k_read / float(n_docs)) ** 2
    p_graph = 1.0 - eps_parse
    dilution_frac = digest_tokens / float(prompt_tokens)
    return {
        "p_naive_quadratic": p_naive,
        "p_contradiction_graph": p_graph,
        "recall_lift_ratio": p_graph / max(1e-12, p_naive),
        "turn0_dilution_frac": dilution_frac,
        "anti_dilution_safe": 1.0 if dilution_frac <= 0.08 else 0.0,
    }


# ---------------------------------------------------------------------------
# Iterations 99-102 — Theorems 110, 111, 112:
# Catalogue/SKU Grounding Closure, Version-Lattice Quarantine & Deep-PDF/OCR
# ---------------------------------------------------------------------------


def sku_grounding_closure_bound(
    n_skus: int = 3,
    delta_sku: float = 0.35,
    repair_prob: float = 0.85,
    repair_rounds: int = 2,
) -> dict[str, float]:
    """Theorem 110: Deliverable grounding survival lift from deterministic catalogue SKU closure."""
    if n_skus < 1 or not (0.0 < delta_sku < 1.0) or not (0.0 < repair_prob <= 1.0) or repair_rounds < 1:
        raise ValueError("Invalid parameters for sku_grounding_closure_bound")
    p0 = (1.0 - delta_sku) ** n_skus
    p_gated = p0 + (1.0 - p0) * (1.0 - (1.0 - repair_prob) ** repair_rounds)
    return {
        "p_grounded_unchecked": p0,
        "p_grounded_with_sku_gate": p_gated,
        "grounding_lift_ratio": p_gated / max(1e-12, p0),
        "absolute_gain": p_gated - p0,
    }


def version_lattice_quarantine_survival(
    k_ver_traps: int = 2,
    k_prose_traps: int = 1,
    eps_trap: float = 0.40,
    eps_residual: float = 0.02,
) -> dict[str, float]:
    """Theorem 111: Zero-wrong-row register survival lift from Version-Lattice + Prose Quarantine."""
    k_tot = k_ver_traps + k_prose_traps
    if k_tot < 1 or not (0.0 < eps_trap < 1.0) or not (0.0 <= eps_residual < eps_trap):
        raise ValueError("Invalid parameters for version_lattice_quarantine_survival")
    p_before = (1.0 - eps_trap) ** k_tot
    p_after = (1.0 - eps_residual) ** k_tot
    return {
        "total_stealth_traps": float(k_tot),
        "p_zero_wrong_before": p_before,
        "p_zero_wrong_after": p_after,
        "survival_lift_ratio": p_after / max(1e-12, p_before),
    }


def deep_pdf_ocr_recall_lift(
    a_shallow: int = 10,
    a_deep: int = 6,
    a_scan: int = 4,
    eps_ocr: float = 0.15,
) -> dict[str, float]:
    """Theorem 112: Extraction recall lift from 40-page PDF + title-block OCR fallback."""
    a_tot = a_shallow + a_deep + a_scan
    if a_tot < 1 or min(a_shallow, a_deep, a_scan) < 0 or not (0.0 <= eps_ocr < 1.0):
        raise ValueError("Invalid parameters for deep_pdf_ocr_recall_lift")
    recall_shallow = a_shallow / float(a_tot)
    recall_deep_ocr = (a_shallow + a_deep + (1.0 - eps_ocr) * a_scan) / float(a_tot)
    return {
        "recall_shallow_10p": recall_shallow,
        "recall_deep_40p_ocr": recall_deep_ocr,
        "recall_gain": recall_deep_ocr - recall_shallow,
        "recall_lift_ratio": recall_deep_ocr / max(1e-12, recall_shallow),
    }


# ---------------------------------------------------------------------------
# Iterations 103-106 — Theorems 113, 114, 115:
# OOD Unit-Dimension Contradiction Graph, Schema-Induced Closure & Precision Guard
# ---------------------------------------------------------------------------


def ood_unit_contradiction_generalization_lift(
    k_dom_concepts: int = 60,
    k_whitelist: int = 8,
    p_unit_bearing: float = 0.85,
    eps_parse: float = 0.10,
) -> dict[str, float]:
    """Theorem 113: OOD contradiction recall lift of open-vocabulary unit-dimension graph vs static whitelist."""
    if k_dom_concepts < 2 or not (1 <= k_whitelist <= k_dom_concepts):
        raise ValueError("Require 1 <= k_whitelist <= k_dom_concepts and k_dom_concepts >= 2")
    if not (0.0 < p_unit_bearing <= 1.0) or not (0.0 <= eps_parse < 1.0):
        raise ValueError("Invalid p_unit_bearing or eps_parse")
    r_white = (k_whitelist / float(k_dom_concepts)) * (1.0 - eps_parse)
    r_open = (1.0 - eps_parse) * p_unit_bearing
    return {
        "ood_recall_static_whitelist": r_white,
        "ood_recall_open_unit_graph": r_open,
        "ood_generalization_lift_ratio": r_open / max(1e-12, r_white),
        "absolute_ood_recall_gain": r_open - r_white,
    }


def schema_induced_deliverable_closure_bound(
    s_sheets: int = 2,
    s_sections: int = 2,
    s_dxf_keys: int = 2,
    delta_sch: float = 0.25,
    repair_prob: float = 0.85,
    repair_rounds: int = 2,
) -> dict[str, float]:
    """Theorem 114: Zero-shot OOD deliverable structural compliance lift via dynamic schema induction."""
    s_tot = s_sheets + s_sections + s_dxf_keys
    if s_tot < 1 or not (0.0 < delta_sch < 1.0) or not (0.0 < repair_prob <= 1.0) or repair_rounds < 1:
        raise ValueError("Invalid parameters for schema_induced_deliverable_closure_bound")
    p0 = (1.0 - delta_sch) ** s_tot
    p_gated = p0 + (1.0 - p0) * (1.0 - (1.0 - repair_prob) ** repair_rounds)
    return {
        "total_schema_obligations": float(s_tot),
        "p_valid_unchecked": p0,
        "p_valid_schema_induced": p_gated,
        "compliance_lift_ratio": p_gated / max(1e-12, p0),
    }


def dual_floor_register_precision_survival(
    n_grounded: int = 7,
    n_ungrounded: int = 5,
    precision_floor: float = 0.60,
    gate_rejection_eta: float = 0.60,
) -> dict[str, float]:
    """Theorem 115: Register precision recovery above the voiding floor via ungrounded-row rejection."""
    if n_grounded < 1 or n_ungrounded < 0 or not (0.0 < precision_floor < 1.0) or not (0.0 <= gate_rejection_eta <= 1.0):
        raise ValueError("Invalid parameters for dual_floor_register_precision_survival")
    p_before = n_grounded / float(n_grounded + n_ungrounded)
    rem_u = (1.0 - gate_rejection_eta) * n_ungrounded
    p_after = n_grounded / float(n_grounded + rem_u)
    max_tolerable_u = math.floor(((1.0 - precision_floor) / precision_floor) * n_grounded)
    return {
        "precision_before": p_before,
        "precision_after": p_after,
        "voided_before": 1.0 if p_before < precision_floor else 0.0,
        "voided_after": 1.0 if p_after < precision_floor else 0.0,
        "max_tolerable_ungrounded_rows": float(max_tolerable_u),
        "precision_gain": p_after - p_before,
    }


# ---------------------------------------------------------------------------
# Iterations 107-110 — Theorems 116, 117, 118, 119:
# Cyber-Physical Duality: Lyapunov Drift-Plus-Penalty, DT-CBF Ville Safety,
# Spectral Coupled Data-Center PUE*/WUE, and Rate-Distortion VoI Stopping
# ---------------------------------------------------------------------------


def lyapunov_drift_plus_penalty_bounds(
    v_param: float = 20.0,
    gamma: float = 1.0,
    mu_max: float = 2.0,
    a_max: float = 1.5,
    c_max: float = 0.08,
    r_budget: float = 0.03,
    slater_eps: float = 0.25,
    f_max: float = 0.08,
    j_star: float = -0.10,
) -> dict[str, float]:
    """Theorem 116: Exact [O(1/V), O(V)] Lyapunov Drift-Plus-Penalty suboptimality and queue stability bounds."""
    if v_param <= 0.0 or gamma <= 0.0 or slater_eps <= 0.0 or mu_max < 0.0 or a_max < 0.0 or c_max < 0.0 or r_budget <= 0.0:
        raise ValueError("Invalid parameters for lyapunov_drift_plus_penalty_bounds")
    b0 = 0.5 * (mu_max ** 2 + a_max ** 2 + gamma * (max(c_max - r_budget, r_budget) ** 2))
    penalty_gap_ub = b0 / v_param
    queue_sum_ub = (b0 + v_param * max(0.0, f_max - j_star)) / slater_eps
    return {
        "drift_constant_b0": b0,
        "penalty_suboptimality_ub": penalty_gap_ub,
        "expected_penalty_ub": j_star + penalty_gap_ub,
        "time_avg_queue_ub": queue_sum_ub,
        "dual_shadow_scale": gamma / v_param,
    }


def stochastic_cbf_ville_safety_bound(
    h0_margin: float = 3.5,
    mu_cbf_drift: float = 0.35,
    noise_sigma: float = 0.80,
    horizon_t: int = 80,
    o_prime: float = 0.85,
) -> dict[str, float]:
    """Theorem 117: Time-uniform Ville supermartingale DT-CBF safety certificate vs zero-drift finite exit."""
    if h0_margin <= 0.0 or mu_cbf_drift <= 0.0 or noise_sigma <= 0.0 or horizon_t < 1:
        raise ValueError("Require h0_margin > 0, mu_cbf_drift > 0, noise_sigma > 0, horizon_t >= 1")
    theta_star = (2.0 * mu_cbf_drift) / (noise_sigma ** 2)
    breach_ub_cbf = math.exp(-theta_star * h0_margin)
    breach_ub_zero_drift = math.exp(-(h0_margin ** 2) / (2.0 * (noise_sigma ** 2) * float(horizon_t)))
    return {
        "cramer_tilt_theta_star": theta_star,
        "time_uniform_breach_ub": breach_ub_cbf,
        "zero_drift_horizon_breach_ub": breach_ub_zero_drift,
        "safety_survival_lb": max(0.0, 1.0 - breach_ub_cbf),
        "protected_objective_bonus_lb": 0.60 * o_prime * max(0.0, 1.0 - breach_ub_cbf),
        "risk_reduction_ratio": breach_ub_zero_drift / max(1e-15, breach_ub_cbf),
    }


def spectral_datacenter_coupled_pue_wue(
    it_load_mw: float = 50.0,
    alpha_in: float = 0.045,
    alpha_out: float = 0.025,
    cop_dry: float = 3.6,
    delta_cop_evap: float = 1.6,
    delta_cop_geo_utes: float = 1.4,
    gamma_aux: float = 0.045,
    f_evap: float = 0.50,
    coc: float = 4.5,
) -> dict[str, float]:
    """Theorem 118: Exact Neumann-series coupled PUE*, cascading error vs naive, WUE, & Cold-UTES dominance."""
    if it_load_mw <= 0.0 or cop_dry <= 0.2 or coc <= 1.0 or not (0.0 <= f_evap <= 1.0):
        raise ValueError("Invalid parameters for spectral_datacenter_coupled_pue_wue")
    if alpha_in < 0.0 or alpha_out < 0.0 or gamma_aux < 0.0:
        raise ValueError("Loss and auxiliary fractions must be >= 0")

    def _solve_point(cop_val: float, fev: float) -> dict[str, float]:
        phi = (1.0 / cop_val) + gamma_aux * (1.0 + 1.0 / cop_val)
        rho_dc = alpha_out + alpha_in * (1.0 + phi)
        if rho_dc >= 1.0:
            raise ValueError(f"Unstable coupled feedback: spectral radius rho_dc={rho_dc:.4f} >= 1")
        pue_star = (1.0 + phi) / (1.0 - rho_dc)
        pue_naive = 1.0 + alpha_out + alpha_in + phi
        q_rej_mw = (1.0 + 1.0 / cop_val) * (1.0 + alpha_in * pue_star) * it_load_mw
        # WUE in L/kWh_IT (h_fg = 2.26 MJ/kg, 3600 s/h / 1000 kW/MW = 3.6)
        wue = (3.6 / 2.26) * (coc / (coc - 1.0)) * fev * (q_rej_mw / it_load_mw)
        dpue_dcop = -((1.0 + gamma_aux) * (1.0 - alpha_out)) / ((cop_val ** 2) * ((1.0 - rho_dc) ** 2))
        dwue_dcoc = -wue / (coc * (coc - 1.0))
        return {
            "phi": phi,
            "rho_dc": rho_dc,
            "pue_star": pue_star,
            "pue_naive": pue_naive,
            "cascade_pue_error": pue_star - pue_naive,
            "unbudgeted_mw": (pue_star - pue_naive) * it_load_mw,
            "facility_mw": pue_star * it_load_mw,
            "q_rej_mw": q_rej_mw,
            "wue_l_per_kwh": wue,
            "dpue_dcop": dpue_dcop,
            "dwue_dcoc": dwue_dcoc,
        }

    cop_cur = cop_dry + f_evap * delta_cop_evap
    base = _solve_point(cop_cur, f_evap)
    dry_only = _solve_point(cop_dry, 0.0)
    geo_utes = _solve_point(cop_dry + delta_cop_geo_utes, 0.0)
    return {
        "spectral_radius_rho_dc": base["rho_dc"],
        "pue_coupled_exact": base["pue_star"],
        "pue_naive_decoupled": base["pue_naive"],
        "cascade_pue_underestimation": base["cascade_pue_error"],
        "unbudgeted_facility_mw": base["unbudgeted_mw"],
        "wue_hybrid_l_per_kwh": base["wue_l_per_kwh"],
        "dpue_dcop_sensitivity": base["dpue_dcop"],
        "dwue_dcoc_sensitivity": base["dwue_dcoc"],
        "pue_dry_only": dry_only["pue_star"],
        "pue_geo_cold_utes": geo_utes["pue_star"],
        "wue_geo_cold_utes": geo_utes["wue_l_per_kwh"],
        "geo_utes_pue_reduction_vs_dry": dry_only["pue_star"] - geo_utes["pue_star"],
        "geo_utes_water_saved_l_per_kwh": base["wue_l_per_kwh"] - geo_utes["wue_l_per_kwh"],
    }


def rate_distortion_voi_stopping_metrics(
    eigenvalues: tuple[float, ...] = (12.0, 8.0, 5.0, 3.0, 0.15, 0.10, 0.05, 0.02),
    target_distortion: float = 1.0,
    o_prime: float = 0.85,
    delta_tol: float = 0.05,
    sigma_llm: float = 0.12,
    shadow_price_lambda: float = 1.5,
    leaf_cost_delta: float = 0.005,
) -> dict[str, float]:
    """Theorem 119: Exact Gaussian reverse water-filling R(D) + Snell/VoI deterministic leaf dominance."""
    eigs = [float(x) for x in eigenvalues if float(x) > 0.0]
    if not eigs or target_distortion <= 0.0 or sigma_llm <= 0.0 or delta_tol < 0.0:
        raise ValueError("Invalid parameters for rate_distortion_voi_stopping_metrics")
    total_var = sum(eigs)
    if target_distortion >= total_var:
        theta = max(eigs)
        r_bits = 0.0
    else:
        lo, hi = 0.0, max(eigs)
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            d_mid = sum(min(lam, mid) for lam in eigs)
            if d_mid < target_distortion:
                lo = mid
            else:
                hi = mid
        theta = 0.5 * (lo + hi)
        r_bits = 0.5 * sum(math.log2(lam / theta) for lam in eigs if lam > theta)

    # Uniform naive allocation splits total rate R equally across all m modes: r_i = R / m -> d_i = lam_i * 2^(-2 R / m)
    m = len(eigs)
    d_uniform = sum(lam * (2.0 ** (-2.0 * r_bits / float(m))) for lam in eigs)
    llm_fail_prob = math.erfc(delta_tol / (math.sqrt(2.0) * sigma_llm))
    leaf_voi_net = 0.60 * o_prime * llm_fail_prob - shadow_price_lambda * leaf_cost_delta
    return {
        "waterfill_level_theta": theta,
        "min_rate_bits_r_d": r_bits,
        "sufficient_stat_distortion": target_distortion,
        "uniform_compaction_distortion": d_uniform,
        "distortion_reduction_ratio": d_uniform / max(1e-12, target_distortion),
        "llm_freehand_error_prob": llm_fail_prob,
        "deterministic_leaf_net_voi": leaf_voi_net,
        "leaf_strictly_dominates": 1.0 if leaf_voi_net > 0.0 else 0.0,
    }




















