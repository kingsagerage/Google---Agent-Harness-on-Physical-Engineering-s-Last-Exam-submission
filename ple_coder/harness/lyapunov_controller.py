"""Primal-Dual Lyapunov Drift-Plus-Penalty & Stochastic DT-CBF Controller (Theorems 116, 117 & 119).

Implements the exact online mathematical control operators shared between:
  1. The AI Agent Harness (governing reasoning effort, verification backlog Q_t,
     USD budget virtual queue Z_t, and safe-set barrier invariance h_t >= 0), and
  2. Coupled Hyperscale Data-Center + Fervo EGS / Cold-UTES microgrids.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass
class LyapunovEffortController:
    """Theorem 116: Online Primal-Dual Lyapunov Drift-Plus-Penalty reasoning-effort dispatcher.

    Tracks two coupled Lindley virtual queues:
      - Q_t (obligation_queue): unresolved hard verification gates, contradictions, or stall pressure.
      - Z_t (budget_deficit_queue): cumulative USD spend excess above target per-turn budget rate r_B.
    Minimizes the exact one-step drift-plus-penalty upper bound with trade-off parameter V > 0:
      e_t* = argmax_e { Q_t * mu(e) + V * alpha * dI_t(e) - (V + gamma * Z_t) * c_t(e) }.
    """

    v_param: float = 20.0
    gamma: float = 25.0
    alpha_info: float = 0.045
    target_turn_usd: float = 0.025
    obligation_queue: float = 0.0
    budget_deficit_queue: float = 0.0
    step_count: int = 0
    _effort_cost_mult: dict[str, float] = field(
        default_factory=lambda: {"low": 0.35, "medium": 0.60, "high": 1.00}
    )
    _effort_service_mu: dict[str, float] = field(
        default_factory=lambda: {"low": 0.25, "medium": 0.65, "high": 0.90}
    )

    def shadow_price(self) -> float:
        """Exact dual multiplier lambda_t = gamma * Z_t / V >= 0."""
        return (self.gamma * self.budget_deficit_queue) / max(1e-9, self.v_param)

    def lyapunov_energy(self) -> float:
        """Quadratic Lyapunov energy L(Theta_t) = 0.5 * (Q_t^2 + gamma * Z_t^2)."""
        return 0.5 * (
            self.obligation_queue ** 2
            + self.gamma * (self.budget_deficit_queue ** 2)
        )

    def update(
        self,
        *,
        effort_used: str,
        turn_usd: float,
        arrivals_a: float = 0.0,
        cleared_mu: float | None = None,
    ) -> dict[str, float]:
        """Advance virtual queues (Q_t, Z_t) via exact Lindley recursions."""
        eff = effort_used if effort_used in self._effort_service_mu else "medium"
        mu = self._effort_service_mu[eff] if cleared_mu is None else max(0.0, float(cleared_mu))
        a = max(0.0, float(arrivals_a))
        c = max(0.0, float(turn_usd))

        self.obligation_queue = max(0.0, self.obligation_queue - mu + a)
        self.budget_deficit_queue = max(0.0, self.budget_deficit_queue + c - self.target_turn_usd)
        self.step_count += 1
        return {
            "q_obligation": round(self.obligation_queue, 4),
            "z_budget_deficit": round(self.budget_deficit_queue, 5),
            "shadow_lambda": round(self.shadow_price(), 4),
            "lyapunov_energy": round(self.lyapunov_energy(), 4),
        }

    def select_effort(
        self,
        *,
        step_idx: int,
        budget_phase: str,
        action_context: str = "",
        last_ok: bool = True,
        last_finish_blocked: bool = False,
        last_provenance_hit: bool = False,
        stall_streak: int = 0,
        stall_threshold: int = 3,
        base_high_turn_usd: float = 0.05,
    ) -> str:
        """Solve the closed-form Drift-Plus-Penalty argmax over {'low', 'medium', 'high'}."""
        # Hard DT-CBF safety overrides (Theorem 117): never throttle cognitive inflection turns
        if step_idx <= 1:
            return "high"
        if budget_phase in ("SYNTHESIS_RESERVE", "FINAL_EMIT"):
            return "high"
        if last_finish_blocked or stall_streak >= stall_threshold or last_provenance_hit:
            return "high"

        # Phase-specific marginal information gain profile Delta_I(e)
        routine_discovery = last_ok and action_context in (
            "read_file", "tree_inspect", "mcp_list_tools", "inspect_visual"
        )
        if routine_discovery:
            # Flat info gain across efforts on mechanical reads -> shadow cost dominates -> 'low'
            info_profile = {"low": 0.92, "medium": 0.96, "high": 1.00}
            mu_eff = {"low": 0.25, "medium": 0.35, "high": 0.45}
        else:
            # Engineering calculation/scripting/debugging -> medium/high yield higher closure rate
            info_profile = {"low": 0.45, "medium": 0.88, "high": 1.00}
            mu_eff = self._effort_service_mu

        cost_weight = self.v_param + self.gamma * self.budget_deficit_queue
        best_e = "medium"
        best_val = -1e18
        for e in ("low", "medium", "high"):
            c_e = max(1e-6, base_high_turn_usd * self._effort_cost_mult[e])
            score_e = (
                self.obligation_queue * mu_eff[e]
                + self.v_param * self.alpha_info * info_profile[e]
                - cost_weight * c_e
            )
            if score_e > best_val:
                best_val = score_e
                best_e = e
        return best_e


@dataclass
class StochasticBarrierCertificate:
    """Theorem 117: Discrete-Time Control Barrier Function (DT-CBF) & Ville Supermartingale Monitor.

    Tracks normalized safety margin h_t = min(turn_margin, wall_margin, precision_margin) in [-1, 1],
    empirical restorative drift mu_cbf, and time-uniform Cramér-Lundberg / Ville breach bound:
        P(exists t >= 1 : h_t < 0) <= exp(-2 * mu_cbf * h_t / sigma^2).
    """

    h_current: float = 1.0
    mu_cbf_assumed: float = 0.08
    sigma_assumed: float = 0.18
    _history: list[float] = field(default_factory=list)

    def evaluate_margin(
        self,
        *,
        turns_remaining: int,
        max_steps: int,
        reserve_turns: int,
        wall_remaining_sec: float,
        timeout_sec: float,
        wall_reserve_sec: float,
        register_precision: float | None = None,
        precision_floor: float = 0.60,
    ) -> dict[str, float]:
        """Compute composite DT-CBF barrier value h_t and live Ville breach probability certificate."""
        m_turn = (turns_remaining - reserve_turns) / max(1.0, float(max_steps))
        if timeout_sec > 0.0:
            m_wall = (wall_remaining_sec - wall_reserve_sec) / max(1.0, float(timeout_sec))
        else:
            m_wall = 1.0
        m_prec = (
            (register_precision - precision_floor) / max(0.05, 1.0 - precision_floor)
            if register_precision is not None
            else 1.0
        )
        h_val = min(m_turn, m_wall, m_prec)
        self.h_current = h_val
        self._history.append(h_val)

        # Estimate empirical noise scale if >= 4 observations exist, bounded away from 0
        sigma = self.sigma_assumed
        if len(self._history) >= 4:
            diffs = [self._history[i] - self._history[i - 1] for i in range(1, len(self._history))]
            mean_d = sum(diffs) / len(diffs)
            var_d = sum((d - mean_d) ** 2 for d in diffs) / max(1, len(diffs) - 1)
            sigma = max(0.05, min(0.50, math.sqrt(var_d)))

        if h_val <= 0.0:
            breach_ub = 1.0
        else:
            breach_ub = min(1.0, math.exp(-(2.0 * self.mu_cbf_assumed * h_val) / max(1e-6, sigma ** 2)))

        return {
            "h_cbf": round(h_val, 4),
            "turn_margin": round(m_turn, 4),
            "wall_margin": round(m_wall, 4),
            "prec_margin": round(m_prec, 4),
            "ville_breach_ub": round(breach_ub, 5),
            "safe_invariant": 1.0 if h_val >= 0.0 else 0.0,
        }


def compute_voi_stop_signal(
    *,
    expected_h_gain: float,
    expected_cred_gain: float,
    o_prime_est: float,
    action_cost_usd: float,
    shadow_lambda: float,
) -> dict[str, float]:
    """Theorem 119: Snell one-step Value-of-Information continuation vs stopping decision."""
    gross_voi = 0.60 * max(0.0, o_prime_est) * max(0.0, expected_h_gain) + 0.40 * max(0.0, expected_cred_gain)
    priced_cost = max(0.0, shadow_lambda) * max(0.0, action_cost_usd)
    net_voi = gross_voi - priced_cost
    return {
        "gross_voi": round(gross_voi, 5),
        "priced_cost": round(priced_cost, 5),
        "net_voi": round(net_voi, 5),
        "continue_optimal": 1.0 if net_voi > 0.0 else 0.0,
    }
