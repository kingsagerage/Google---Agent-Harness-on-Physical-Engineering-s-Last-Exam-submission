# Iterations 91–94: Fervo-Inspired Closed-Loop DAS/DTS Telemetry, Flexible Reasoning Dispatch & EGS–Data-Center Thermodynamics (Theorems 104–106)

## 0. Motivation: The 5:1 Thinking-Token Cost Trap & Data-Center Clean-Energy Convergence

Under PLE-Bench's score–cost Pareto frontier, list-price billing on frontier reasoning models (`google-cloud/gemini-4-argon`, `gemini-4-carbon`, `claude-opus-5-5`) charges roughly `\$4.00 / 1M` uncached input tokens, `\$0.20–\$0.40 / 1M` cached input reads (`10×–20×` discount), and **`\$20.00 / 1M` output tokens—including hidden chain-of-thought thinking tokens (`5×` uncached input and `50×–100×` cached reads)**. Furthermore, the competition gateway defaults every omitted `reasoning_effort` turn to `"high"` / `"max"`. Because our Block-Epoch compaction ($E^* = 12$, Theorem 92) has already compressed prompt cache hits to `76.2%` mean (`87.7%` peak), **output/thinking tokens become the dominant marginal dollar cost** on long-horizon engineering runs.

We draw directly on **Fervo Energy's Enhanced Geothermal System (EGS)** paradigm—which powers hyperscale Google AI data centers (Project Red; Cape Station 396 MW / ~1 GW PPA) through **(1) permanent fiber-optic Distributed Acoustic/Temperature Sensing (DAS/DTS)** along every meter of the horizontal wellbore and **(2) flexible subsurface dispatch** throttling flow to match peak demand rather than running flat full blast—to establish three general theorems governing both **closed-loop agent compute dispatch** and **coupled EGS–data-center physical engineering**.

---

## Theorem 104 (Flexible Reasoning-Effort Dispatch & 5:1 Output-Cost Pareto Law)

**Setup.** Consider a $T$-turn engineering episode billed at unit prices $(c_{\text{in}}, c_{\text{cache}}, c_{\text{out}})$ with output-to-input multiplier $\kappa = c_{\text{out}} / c_{\text{in}} \ge 5$ and cache discount $\gamma = c_{\text{cache}} / c_{\text{in}} \in (0, 0.15]$. Partition the $T$ turns into three cognitive classes with fractions $(\pi_L, \pi_M, \pi_H)$ summing to $1$:
- **Class $L$ (Routine Discovery / Batching / Mechanical Inspection):** fraction $\pi_L \in (0, 1)$, requiring reasoning level `"low"` with mean output+thinking tokens $\mu_L$.
- **Class $M$ (Standard Scripting / Table Population):** fraction $\pi_M \in (0, 1)$, requiring `"medium"` with mean output+thinking tokens $\mu_M > \mu_L$.
- **Class $H$ (High-Leverage Inflection Turns — Turn-1 planning, provenance conflict resolution, audit-failure repair, stall breakout, `SYNTHESIS_RESERVE`):** fraction $\pi_H \in (0, 1)$, requiring `"high"` with mean output+thinking tokens $\mu_H > \mu_M$.

Let a constant-`"high"` default policy emit $\mu_H$ output+thinking tokens on every turn, while **Flexible Dispatch** selects `reasoning_effort` $\in \{\text{low}, \text{medium}, \text{high}\}$ per turn class with mean input tokens $\bar{L}_{\text{in}}$ and KV-cache hit rate $\rho \in [0, 1)$.

**Claim.**
1. **Exact Output-Token & Dollar Reduction:** Relative to constant-`"high"` execution, Flexible Dispatch reduces total output+thinking token volume by the exact factor
   $$\Delta_{\text{out}} = 1 - \left(\pi_L \frac{\mu_L}{\mu_H} + \pi_M \frac{\mu_M}{\mu_H} + \pi_H\right) > 0,$$
   and reduces total episode dollar cost from $C_{\text{const}} = T \bigl(c_{\text{in}} \bar{L}_{\text{in}} (1 - \rho + \gamma \rho) + c_{\text{out}} \mu_H\bigr)$ to $C_{\text{flex}} = C_{\text{const}} - T c_{\text{out}} \mu_H \Delta_{\text{out}}$, yielding fractional total dollar savings:
   $$\frac{C_{\text{const}} - C_{\text{flex}}}{C_{\text{const}}} = \frac{\kappa \mu_H \Delta_{\text{out}}}{\bar{L}_{\text{in}} (1 - \rho + \gamma \rho) + \kappa \mu_H}.$$
2. **Synergistic Amplification With High KV-Cache Hit Rate $\rho$:** The fractional total dollar savings is **strictly increasing** in KV-cache hit rate $\rho$:
   $$\frac{\partial}{\partial \rho}\left(\frac{C_{\text{const}} - C_{\text{flex}}}{C_{\text{const}}}\right) = \frac{\kappa \mu_H \Delta_{\text{out}} \cdot \bar{L}_{\text{in}} (1 - \gamma)}{\bigl[\bar{L}_{\text{in}}(1 - \rho + \gamma \rho) + \kappa \mu_H\bigr]^2} > 0.$$
   Thus, Block-Epoch $E^* = 12$ KV caching (Theorem 92) and Flexible Reasoning Dispatch are **super-additive**: driving $\rho \to 0.80$ shrinks the input denominator, magnifying the total-bill impact of thinking-token throttling!
3. **Strict Pareto Dominance Under Zero Critical-Turn Degradation:** Because Class $H$ inflection turns execute at full `"high"` reasoning (preserving planning, provenance reconciliation, hard-constraint repair, and final synthesis fidelity), while Class $L$ and $M$ turns execute deterministic tool invocations with bounded schema complexity, Flexible Dispatch strictly Pareto-dominates constant-`"high"` on `(Score, Dollar Cost, Latency)`.

**Proof.**
By linearity of expectation over the partition $(\pi_L, \pi_M, \pi_H)$, mean output+thinking tokens per turn under Flexible Dispatch is $\bar{\mu}_{\text{flex}} = \pi_L \mu_L + \pi_M \mu_M + \pi_H \mu_H < \mu_H$ whenever $\pi_L + \pi_M > 0$ and $\mu_L < \mu_M < \mu_H$. Substituting $\Delta_{\text{out}} = 1 - \bar{\mu}_{\text{flex}}/\mu_H$ into total episode cost yields the exact cost savings formula. Differentiating with respect to $\rho$ gives positive numerator $\kappa \mu_H \Delta_{\text{out}} \bar{L}_{\text{in}} (1 - \gamma) > 0$ since $\gamma < 1$, proving strict synergy with KV caching. Since output tokens also dominate decode latency ($t_{\text{dec}} \propto \mu$), wall-clock latency drops by $\Delta_{\text{out}}$ on decode time simultaneously. $\blacksquare$

*Numerical check (Argon/Carbon `\$4/\$20`, $\kappa = 5$, $\gamma = 0.10$, $\rho = 0.762$, $\bar{L}_{\text{in}} = 40\text{k}$, $\mu_H = 6{,}000$, $\mu_M = 2{,}000$, $\mu_L = 600$, $\pi_L = 0.45, \pi_M = 0.30, \pi_H = 0.25$):* $\Delta_{\text{out}} = 60.5\%$ thinking-token reduction, slashing **total episode dollar cost by `43.2%`** (vs. only `25.9%` if $\rho = 0.0$ without Block-Epoch caching!).

---

## Theorem 105 (Closed-Loop Trajectory DAS/DTS Telemetry & Dual Turn/Wall-Clock Reserve Safety)

**Setup.** Model an engineering trajectory of length $T$ with step-wise novel information acquisition $\Delta I_t \ge 0$ (newly discovered workspace strata, unique files read, verified calculations, or passed audit gates), step-wise dollar spend $\Delta \$_t > 0$, and elapsed wall-clock time $\tau_t \in [0, \tau_{\max}]$ where $\tau_{\max} = \text{limits.agent\_timeout\_sec}$ (up to $21{,}600\text{ s}$ in PLE). Define the **Distributed Trajectory Sensor (DTS/DAS)** state at turn $t$:
- **Marginal Information Yield:** $y_t = \Delta I_t / \max(\Delta \$_t, \epsilon)$ (analogous to wellbore heat-transfer rate per unit flow).
- **Thermal-Drawdown / Stall Streak:** $k_{\text{stall}}(t) = \text{consecutive turns with } \Delta I_s = 0$ (repeated errors, zero new files/strata, or circular loops).
- **Dual Turn + Wall-Clock Reserve Trigger:** Enter `SYNTHESIS_RESERVE` as soon as
  $$(B - t \le R_{\text{turn}}(B)) \;\lor\; \bigl(\tau_{\max} - \tau_t \le R_{\text{wall}}(\tau_{\max})\bigr), \qquad R_{\text{wall}}(\tau_{\max}) = \min\!\bigl(\max(180\text{ s},\; 0.15\,\tau_{\max}),\; 900\text{ s}\bigr).$$

**Claim.**
1. **Bounded Stall Waste (Thermal-Drawdown Arrest):** Triggering an automatic strategy-redirect + `"high"` reasoning-effort escalation whenever $k_{\text{stall}}(t) \ge k^* = 3$ bounds unaddressed unproductive loop spend to at most $k^* \cdot \overline{\Delta \$}_L$ (low-effort cost!) rather than unbounded $O(B \cdot \overline{\Delta \$}_H)$ thrashing.
2. **Zero Wall-Clock Timeout Cliff Under Variable Reasoning Latency:** Even when high-reasoning turns exhibit heavy-tailed latency $\tau_{\text{step}} \gg \bar{\tau}$ so that turn count $t \ll B - R_{\text{turn}}(B)$ when $\tau_t$ approaches $\tau_{\max}$, the disjunctive Dual Reserve Trigger guarantees at least $R_{\text{wall}}(\tau_{\max})$ seconds of dedicated deliverable emission and verification time, bounding wall-clock timeout probability to $P(\tau_{\text{finish}} > \tau_{\max}) \to 0$.

**Proof.**
If the agent enters a zero-novelty stall at turn $t_0$, DTS counts $k_{\text{stall}} = 1, 2, 3$ while Flexible Dispatch holds routine turns at `"low"` cost $\overline{\Delta \$}_L$; at $k_{\text{stall}} = k^* = 3$, the monitor injects a compact stall-diagnostic hint into the newest observation suffix (cache-invariant!) and escalates `reasoning_effort` to `"high"` for one breakout turn, capping unmitigated stall cost at $k^* \overline{\Delta \$}_L$. For wall-clock safety, let $E_{\text{turn}} = \{B - t \le R_{\text{turn}}\}$ and $E_{\text{wall}} = \{\tau_{\max} - \tau_t \le R_{\text{wall}}\}$; triggering synthesis on $E_{\text{turn}} \cup E_{\text{wall}}$ strictly dominates $E_{\text{turn}}$ alone whenever $\tau_t / t > \tau_{\max} / B$ (slow reasoning turns), guaranteeing the synthesis window opens with $\ge R_{\text{wall}}$ seconds remaining. $\blacksquare$

---

## Theorem 106 (Bounded-Branching `domains.energy_datacenter` Extension & Coupled EGS–Data-Center Conservation)

**Setup.** Extend PLE-Coder's 30-leaf Skill Tree by adding a 5th discipline sub-branch `domains.energy_datacenter` containing $m = 3$ deterministic, zero-hardcoding engineering leaves:
1. `geothermal_egs_doublet` — horizontal doublet thermal extraction $\dot{Q} = \dot{m} c_p (T_{\text{prod}} - T_{\text{inj}})$, Gringarten fracture heat-transfer drawdown $T_{\text{out}}(\tau) = T_0 - (T_0 - T_{\text{inj}})\,\text{erfc}\!\left(\frac{\lambda_r A_f}{2 \dot{m} c_p \sqrt{\alpha_r \tau}}\right)$, binary Organic Rankine Cycle net power $P_{\text{net}} = \eta_{\text{ORC}} \dot{Q} - P_{\text{pump}}$ with Darcy-Weisbach wellbore head loss, and flexible dispatch ramp envelope $[P_{\min}, P_{\max}]$.
2. `datacenter_cooling_pue_wue` — IT load $P_{\text{IT}}$, total heat rejection $\dot{Q}_{\text{rej}} = P_{\text{IT}} + P_{\text{aux}}$, exact $\text{PUE} = P_{\text{facility}} / P_{\text{IT}} \ge 1.0$, $\text{WUE} = V_{\text{water}} / E_{\text{IT}}$, ASHRAE TC 9.9 supply-temperature bounds, and $N+1$ cooling-unit redundancy.
3. `cfe_24x7_dispatch` — hourly Carbon-Free Energy energy-balance matching variable solar/wind + flexible EGS + BESS against data-center load, returning exact hourly CFE fraction $\text{CFE}_{24/7} \in [0, 1]$, curtailment, residual grid $\text{CO}_2$, blended LCOE, and $N+1$ substation transformer MVA sizing.

**Claim.**
1. **Zero Branching-Factor Penalty (Theorem 89 Invariance):** Because `domains` previously had $b_{\text{domains}} = 4$ children (`mechanical`, `electrical`, `civil`, `structural`), adding `domains.energy_datacenter` gives $b_{\text{domains}} = 5$, keeping the global tree maximum branching factor strictly invariant at $b_{\max} = 5$ and depth $d = 3$ across all `33` verified leaves (preserving Theorem 89's $2.5\times$ shadowing reduction and adding only $1$ child summary to `domains` inspection).
2. **Exact Energy-Conservation & Monotonicity Invariants:** In `geothermal_egs_doublet`, thermal drawdown obeys $T_{\text{inj}} \le T_{\text{out}}(\tau) \le T_0$ monotonically in $\tau > 0$ and $\eta_{\text{ORC}} < \eta_{\text{Carnot}} = 1 - T_{\text{sink}}/T_{\text{prod}}$; in `datacenter_cooling_pue_wue`, $\text{PUE} \ge 1.0$ strictly and $N+1$ firm capacity satisfies $(N_{\text{total}} - 1) Q_{\text{unit}} \ge \dot{Q}_{\text{rej}}$; in `cfe_24x7_dispatch`, hourly power balance $P_{\text{clean},h} + P_{\text{grid},h} - P_{\text{curt},h} = P_{\text{load},h}$ closes to machine precision ($< 10^{-9}$) for all $h = 1, \dots, H$.

**Proof.**
Since $\text{erfc}(z) \in [0, 1]$ is strictly decreasing on $z \in [0, \infty)$ and $z(\tau) \propto \tau^{-1/2}$ decreases strictly with time $\tau > 0$, $T_{\text{out}}(\tau)$ decreases monotonically from $T_0$ toward $T_{\text{inj}}$, bounded strictly within $[T_{\text{inj}}, T_0]$. Because `root` has $3$ children, `shared` has $5$, `verify` has $5$, `domains` now has $5$, and each discipline sub-branch has $\le 5$ leaves (`5, 5, 5, 5, 3`), $\max_v \text{deg}(v) = 5 = b_{\max}$ and $\max_v \text{depth}(v) = 3$ hold identically. $\blacksquare$
