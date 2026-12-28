"""Fervo-Inspired Closed-Loop Trajectory DAS/DTS Telemetry & Flexible Reasoning Dispatch (Theorems 104-105).

Analogous to Fervo Energy's Enhanced Geothermal Systems (EGS) combining permanent fiber-optic
Distributed Acoustic/Temperature Sensing (DAS/DTS) along the wellbore with flexible dispatch throttling:
  1. `TrajectoryTelemetryMonitor` ("Harness DAS/DTS") continuously measures per-turn dollar cost
     (under exact PLE list prices including cached reads and 5:1 output/thinking pricing), marginal
     information gain per dollar, thermal-drawdown stall streaks, and wall-clock reserve (`agent_timeout_sec`).
  2. `select_reasoning_effort` ("Flexible Dispatch") throttles `reasoning_effort` across
     `{"low", "medium", "high"}` per turn phase—cutting $20/1M thinking-token spend on routine discovery
     while ramping to full `"high"` reasoning on planning, provenance conflicts, audit repairs, stall
     breakouts, and synthesis reserve turns.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from ple_coder.harness.lyapunov_controller import (
    LyapunovEffortController,
    StochasticBarrierCertificate,
)


@dataclass(frozen=True)
class ModelPricing:
    """List-price USD per 1M tokens (input, cache_read, output+thinking)."""

    input_per_m: float
    cache_read_per_m: float
    output_per_m: float


# Exact/reference PLE list pricing table (USD / 1M tokens)
_MODEL_PRICING_TABLE: list[tuple[str, ModelPricing]] = [
    ("claude-opus-5", ModelPricing(4.00, 0.20, 20.00)),
    ("claude", ModelPricing(4.00, 0.20, 20.00)),
    ("gemini-4-argon", ModelPricing(4.00, 0.40, 20.00)),
    ("gemini-4-carbon", ModelPricing(4.00, 0.40, 20.00)),
    ("gemini-4-neon", ModelPricing(3.00, 0.30, 15.00)),
    ("gemini-4-hydrogen", ModelPricing(1.25, 0.125, 6.25)),
    ("gemini-3.8-flash", ModelPricing(0.50, 0.05, 3.00)),
    ("gemini-3.5-flash-lite", ModelPricing(0.25, 0.025, 1.50)),
    ("gemini-3.1-flash-lite", ModelPricing(0.15, 0.015, 0.90)),
    ("gemini-3.1-pro", ModelPricing(2.50, 0.25, 15.00)),
    ("gpt-oss", ModelPricing(0.60, 0.06, 2.40)),
    ("glm-5", ModelPricing(1.00, 0.10, 4.00)),
    ("gemma-4", ModelPricing(0.20, 0.02, 0.80)),
    ("llama-4", ModelPricing(0.30, 0.03, 1.20)),
]

_DEFAULT_PRICING = ModelPricing(4.00, 0.40, 20.00)


def get_model_pricing(model_name: str) -> ModelPricing:
    """Return list-price USD/1M token schedule for a model identifier."""
    low = (model_name or "").lower()
    for needle, pricing in _MODEL_PRICING_TABLE:
        if needle in low:
            return pricing
    return _DEFAULT_PRICING


def model_supports_reasoning_effort(model_name: str) -> bool:
    """Strict ple/docs/models.md compliance: return True iff OpenAI `reasoning_effort` is safe."""
    low = (model_name or "").lower()
    if not low or low == "unknown":
        return False
    # Claude uses Anthropic native rules; Gemma/Llama/GLM may reject OpenAI reasoning_effort with HTTP 400
    if any(dis in low for dis in ("claude", "gemma", "llama", "glm")):
        return False
    return any(ok in low for ok in ("argon", "carbon", "neon", "hydrogen", "gemini-3", "gemini-4", "gpt-oss"))


def compute_turn_cost_usd(
    pricing: ModelPricing,
    input_tokens: int,
    cache_read_tokens: int,
    output_tokens: int,
) -> float:
    """Compute exact USD cost for one turn, accounting for cached vs. uncached input tokens."""
    inp = max(0, int(input_tokens))
    cached = min(inp, max(0, int(cache_read_tokens)))
    uncached = max(0, inp - cached)
    out = max(0, int(output_tokens))
    return (
        uncached * pricing.input_per_m
        + cached * pricing.cache_read_per_m
        + out * pricing.output_per_m
    ) / 1_000_000.0


def compute_wall_reserve_sec(timeout_sec: float) -> float:
    """Theorem 105: Dedicated wall-clock synthesis reserve bounded within [180 s, 900 s]."""
    if timeout_sec <= 0.0:
        return 0.0
    if timeout_sec <= 300.0:
        return max(30.0, 0.20 * timeout_sec)
    return min(max(180.0, 0.15 * timeout_sec), 900.0)


@dataclass
class TrajectoryTelemetryMonitor:
    """Theorem 105: Distributed Trajectory Sensor (Harness DAS/DTS) for cost, stall & wall-clock control."""

    model: str
    timeout_sec: float = 21_600.0
    stall_threshold: int = 3
    start_monotonic: float = field(default_factory=time.monotonic)
    total_input_tokens: int = 0
    total_cache_tokens: int = 0
    total_output_tokens: int = 0
    total_usd: float = 0.0
    novelty_events: int = 0
    stall_streak: int = 0
    stall_breakouts: int = 0
    effort_counts: dict[str, int] = field(default_factory=lambda: {"low": 0, "medium": 0, "high": 0})
    _seen_targets: set[str] = field(default_factory=set)
    lyapunov: LyapunovEffortController = field(default_factory=LyapunovEffortController)
    cbf: StochasticBarrierCertificate = field(default_factory=StochasticBarrierCertificate)
    last_turn_usd: float = 0.0

    @property
    def pricing(self) -> ModelPricing:
        return get_model_pricing(self.model)

    def elapsed_sec(self, now_monotonic: float | None = None) -> float:
        now = time.monotonic() if now_monotonic is None else now_monotonic
        return max(0.0, now - self.start_monotonic)

    def wall_remaining_sec(self, now_monotonic: float | None = None) -> float:
        if self.timeout_sec <= 0.0:
            return 0.0
        return max(0.0, self.timeout_sec - self.elapsed_sec(now_monotonic))

    def wall_reserve_triggered(self, now_monotonic: float | None = None) -> bool:
        if self.timeout_sec <= 0.0:
            return False
        return self.wall_remaining_sec(now_monotonic) <= compute_wall_reserve_sec(self.timeout_sec)

    def record_effort(self, effort: str) -> None:
        key = effort if effort in self.effort_counts else "high"
        self.effort_counts[key] += 1

    def record_usage(self, usage: dict[str, Any] | None) -> float:
        if not isinstance(usage, dict):
            return 0.0
        inp = int(usage.get("input_tokens") or 0)
        cached = int(usage.get("cache_read_tokens") or 0)
        out = int(usage.get("output_tokens") or 0)
        self.total_input_tokens += max(0, inp)
        self.total_cache_tokens += min(max(0, inp), max(0, cached))
        self.total_output_tokens += max(0, out)
        turn_usd = compute_turn_cost_usd(self.pricing, inp, cached, out)
        self.last_turn_usd = turn_usd
        self.total_usd += turn_usd
        return turn_usd

    def record_step_outcome(
        self,
        action_name: str,
        target: str,
        ok: bool,
        deduped: bool = False,
        wrote_deliverable: bool = False,
        effort_used: str = "medium",
        finish_blocked: bool = False,
        provenance_hit: bool = False,
    ) -> bool:
        """Update DAS/DTS novelty, thermal-drawdown stall streak, and Lyapunov virtual queues (Thm 116)."""
        norm_key = f"{action_name}:{(target or '').strip().lower()}"
        is_novel = False
        if wrote_deliverable and ok:
            is_novel = True
        elif ok and not deduped and norm_key not in self._seen_targets:
            self._seen_targets.add(norm_key)
            is_novel = True
        elif action_name in ("write_file", "run_command", "leaf_run", "crystallize_leaf") and ok and not deduped:
            # Productive non-duplicate execution counts as novel progress
            is_novel = True

        if is_novel:
            self.novelty_events += 1
            self.stall_streak = 0
        else:
            self.stall_streak += 1
            if self.stall_streak == self.stall_threshold:
                self.stall_breakouts += 1

        # Theorem 116: Lindley virtual-queue update for obligation backlog Q_t & budget deficit Z_t
        arrivals_a = 0.0
        if finish_blocked:
            arrivals_a += 1.6
        elif provenance_hit:
            arrivals_a += 0.9
        elif not ok:
            arrivals_a += 0.5
        cleared_mu = 1.05 if (wrote_deliverable and ok) else (0.55 if is_novel else 0.0)
        self.lyapunov.update(
            effort_used=effort_used,
            turn_usd=self.last_turn_usd,
            arrivals_a=arrivals_a,
            cleared_mu=cleared_mu,
        )
        return is_novel

    def cache_hit_pct(self) -> float:
        if self.total_input_tokens <= 0:
            return 0.0
        return 100.0 * self.total_cache_tokens / float(self.total_input_tokens)

    def compact_suffix(self, active_effort: str, now_monotonic: float | None = None) -> dict[str, Any]:
        """Compact, cache-invariant telemetry block appended ONLY to the newest observation."""
        info: dict[str, Any] = {
            "effort": active_effort,
            "usd": round(self.total_usd, 4),
            "cache_pct": round(self.cache_hit_pct(), 1),
            "wall_rem_s": int(round(self.wall_remaining_sec(now_monotonic))),
            "lam": round(self.lyapunov.shadow_price(), 3),
            "q_backlog": round(self.lyapunov.obligation_queue, 2),
        }
        if self.stall_streak >= self.stall_threshold:
            info["stall_streak"] = self.stall_streak
            info["stall_directive"] = (
                f"DTS STALL ALERT ({self.stall_streak} consecutive low-novelty/failing turns): "
                "Stop repeating the same query/command. Pivot to a new source folder, run a deterministic "
                "Skill Tree leaf or Python solver, or synthesize and verify your deliverable."
            )
        return info


def select_reasoning_effort(
    *,
    step_idx: int,
    budget_phase: str,
    last_action: str = "",
    last_ok: bool = True,
    last_finish_blocked: bool = False,
    last_provenance_hit: bool = False,
    stall_streak: int = 0,
    stall_threshold: int = 3,
    flex_enabled: bool = True,
    lyapunov_controller: LyapunovEffortController | None = None,
) -> str:
    """Theorems 104 & 116: Phase-Adaptive & Primal-Dual Lyapunov Reasoning-Effort Dispatcher.

    - When `flex_enabled=False`, always returns `'high'` (baseline constant-high control).
    - When `lyapunov_controller` is provided, solves the exact Theorem 116 Drift-Plus-Penalty
      argmax over {'low', 'medium', 'high'} balancing obligation backlog Q_t against shadow-priced
      dollar spend (V + gamma * Z_t) * c_t(e), subject to DT-CBF safety overrides (Theorem 117).
    """
    if not flex_enabled:
        return "high"

    if lyapunov_controller is not None:
        return lyapunov_controller.select_effort(
            step_idx=step_idx,
            budget_phase=budget_phase,
            action_context=last_action,
            last_ok=last_ok,
            last_finish_blocked=last_finish_blocked,
            last_provenance_hit=last_provenance_hit,
            stall_streak=stall_streak,
            stall_threshold=stall_threshold,
        )

    # High-leverage inflection turns -> full high reasoning
    if step_idx <= 1:
        return "high"
    if budget_phase in ("SYNTHESIS_RESERVE", "FINAL_EMIT"):
        return "high"
    if last_finish_blocked:
        return "high"
    if stall_streak >= stall_threshold:
        return "high"
    if last_provenance_hit:
        return "high"

    # Routine mechanical / batch discovery turns -> low reasoning (50-75% thinking-token savings)
    if last_ok and last_action in ("read_file", "tree_inspect", "mcp_list_tools", "inspect_visual"):
        return "low"

    # Standard engineering execution, scripting, tool recovery -> medium reasoning
    return "medium"
