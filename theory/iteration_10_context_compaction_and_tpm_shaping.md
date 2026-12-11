# Iteration 10 Mathematical Theory: Sliding-Window Observation Compaction, TPM-Window Backoff Survival, and Token-Efficiency Frontier

> **Motivation (Empirical Findings from Iteration 9 Real PLE Harbor Run on `wind-diaphragm-shear`):**
> In Iteration 9, our cryptographic anti-shortcut and input-coverage gates drove the agent to read 9 real engineering documents (5 PDFs, 3 XLSX schedules, 1 DOCX Basis of Design) and caught Goodhart shortcuts cold — until step 62 (`139 s`), when uncompacted conversation history hit the **250,000 input-tokens/minute (TPM)** ceiling (`HTTP 429`) and `OpenAICompatibleLLMClient` exhausted its short 28-second retry horizon before the 60-second TPM window could refill. Furthermore, `results.json` showed `"tokens": null` because Protocol v1 `usage` frames were not yet emitted.
>
> Below we prove **Theorems 30–32** formalizing sliding-window observation compaction, TPM window survival, and cross-task token-efficiency gains, yielding falsifiable Predictions **P31–P33**.

---

## Theorem 30 (Quadratic-to-Linear Sliding-Window Observation Compaction)

Consider a $T$-turn tool-using episode with fixed system + initial task prompt cost $T_0 > 0$, where each turn appends an observation of average size $\bar{\tau} > 0$ tokens (plus pinned critical instructions/spec of size $T_{\text{pin}} \ge 0$).

Compare:
1. **Uncompacted History:** Every past observation remains verbatim across all subsequent turns.
2. **Sliding-Window Compaction ($W, \tau_{\text{sum}}$):** The most recent $W \in \{1, \dots, T\}$ observations remain verbatim ($\bar{\tau}$ tokens each), while every older observation ($t - W$ turns old) is compacted into a structured receipt of $\tau_{\text{sum}} \ll \bar{\tau}$ tokens (retaining path, status, byte size, and summary preview).

### Claims
1. **(Exact Cumulative Input Tokens):** For $T \ge W$,
   $$C_{\text{uncomp}}(T) = T (T_0 + T_{\text{pin}}) + \frac{T(T - 1)}{2} \bar{\tau},$$
   $$C_{\text{comp}}(T, W) = T (T_0 + T_{\text{pin}}) + \left(\frac{W(W - 1)}{2} + W(T - W)\right)\bar{\tau} + \frac{(T - W)(T - W - 1)}{2}\tau_{\text{sum}}.$$
2. **(Exact Token Savings & Asymptotic Compression Ratio):** Compaction saves exactly
   $$\Delta C(T, W) = C_{\text{uncomp}}(T) - C_{\text{comp}}(T, W) = \frac{(T - W)(T - W - 1)}{2} (\bar{\tau} - \tau_{\text{sum}}) > 0 \quad (\forall T > W + 1, \; \bar{\tau} > \tau_{\text{sum}}),$$
   and as $T \gg W$, the cumulative token ratio approaches $\tau_{\text{sum}} / \bar{\tau}$ (e.g., an $8\times$ reduction when $\bar{\tau} = 2400$ and $\tau_{\text{sum}} = 150$, or $3\text{--}5\times$ at practical $T = 40\text{--}80$ turns).

### Proof
At turn $t \in \{1, \dots, T\}$, uncompacted history carries $t - 1$ prior observations of size $\bar{\tau}$, summing to $\sum_{t=1}^T (t - 1)\bar{\tau} = \frac{T(T-1)}{2}\bar{\tau}$. Under sliding-window compaction, for $t \le W + 1$ all $t - 1$ prior observations are verbatim; for $t > W + 1$, exactly $W$ prior observations are verbatim and $t - 1 - W$ are compacted to $\tau_{\text{sum}}$. Summing verbatim counts over $t = 1, \dots, T$ gives $\sum_{k=0}^{W-1} k + (T - W)W = \frac{W(W-1)}{2} + W(T-W)$, and summing compacted counts gives $\sum_{m=1}^{T-W-1} m = \frac{(T-W)(T-W-1)}{2}$. Subtracting $C_{\text{comp}}$ from $C_{\text{uncomp}}$ yields $\frac{T(T-1) - W(W-1) - 2W(T-W)}{2}\bar{\tau} - \frac{(T-W)(T-W-1)}{2}\tau_{\text{sum}} = \frac{(T-W)(T-W-1)}{2}(\bar{\tau} - \tau_{\text{sum}})$. $\square$

---

## Theorem 31 (Sliding-Window TPM Backoff Horizon & Zero-Crash Guarantee)

Suppose an API endpoint enforces a sliding-window token-per-minute (TPM) cap $M_{\text{cap}}$ over window length $P = 60\text{ s}$. Suppose an agent bursts requests and triggers an HTTP `429` TPM exhaustion at time $t_0$ when the oldest token chunk needed to admit the next request expires after residual wait $U \in (0, P]$.

Let a client execute retry sleeps $d_1, d_2, \dots, d_K > 0$ with total backoff horizon $B_{\text{tot}} = \sum_{k=1}^{K} d_k$.

### Claims
1. **(Zero-Crash Horizon Condition):** If $B_{\text{tot}} \ge P$ (and the single request itself satisfies $T_{\text{req}} \le M_{\text{cap}}$), then **every** transient sliding-window TPM 429 is guaranteed to clear before retries exhaust ($\Pr[\text{TPM crash}] = 0$).
2. **(Crash Risk Under Sub-Window Backoff):** Conversely, if $B_{\text{tot}} < P$ and $U \sim \mathrm{Uniform}(0, P]$, then a transient TPM burst causes an unrecoverable episode crash with probability at least
   $$p_{\text{crash}}(B_{\text{tot}}) = 1 - \frac{B_{\text{tot}}}{P} > 0.$$
   For Iteration 9's 3-retry schedule ($4 + 8 + 16 = 28\text{ s}$), $p_{\text{crash}} = 1 - 28/60 = 53.3\%$, whereas a 5-retry schedule ($3 + 6 + 12 + 20 + 30 = 71\text{ s} > 60\text{ s}$) drives $p_{\text{crash}} \to 0\%$.

### Proof
By definition of a sliding window of length $P$, every token consumed at or before $t_0$ exits the window by $t_0 + P$, restoring available capacity to $M_{\text{cap}} \ge T_{\text{req}}$. If $\sum_{k=1}^K d_k \ge P$, the final retry executes at $t_0 + B_{\text{tot}} \ge t_0 + P$, so it is admitted deterministically. If $B_{\text{tot}} < P$, any residual expiry $U \in (B_{\text{tot}}, P]$ remains blocked through all $K$ retries, occurring with probability $(P - B_{\text{tot}})/P = 1 - B_{\text{tot}}/P$. $\square$

---

## Theorem 32 (Compacted TPM Headroom & Sustainable Turn Rate)

Given a TPM cap $M_{\text{cap}}$ and mean turn latency $\Delta t_{\text{turn}}$ seconds, the maximum sustainable turn index $T_{\text{crit}}$ before hitting the TPM ceiling satisfies:
$$T_{\text{crit}} = \sup\left\{T \ge 1 : \frac{60}{\Delta t_{\text{turn}}} \cdot \tau_{\text{ctx}}(T) \le M_{\text{cap}}\right\},$$
where $\tau_{\text{ctx}}(T)$ is the single-turn prompt token count at turn $T$.

### Claim
Under uncompacted history ($\tau_{\text{ctx}}(T) = T_0 + (T-1)\bar{\tau}$), TPM saturation occurs early at $T_{\text{crit}}^{\text{uncomp}} \approx \frac{M_{\text{cap}} \Delta t_{\text{turn}} / 60 - T_0}{\bar{\tau}}$. Under sliding-window compaction ($\tau_{\text{ctx}}(T) = T_0 + W\bar{\tau} + (T - 1 - W)\tau_{\text{sum}}$), the sustainable turn horizon expands by approximately the **compression factor** $\bar{\tau} / \tau_{\text{sum}}$ (e.g., from ~15–25 turns to > 100 turns on a 250k TPM free-tier quota!).

### Proof
Setting $\frac{60}{\Delta t_{\text{turn}}} \tau_{\text{ctx}}(T) = M_{\text{cap}}$ and solving for $T$ gives $T_{\text{crit}}^{\text{uncomp}} = 1 + \frac{B_{\text{turn}} - T_0}{\bar{\tau}}$ vs. $T_{\text{crit}}^{\text{comp}} = 1 + W + \frac{B_{\text{turn}} - T_0 - W\bar{\tau}}{\tau_{\text{sum}}}$, where $B_{\text{turn}} = M_{\text{cap}}\Delta t_{\text{turn}}/60$. For $B_{\text{turn}} > T_0 + W\bar{\tau}$ and $\tau_{\text{sum}} \ll \bar{\tau}$, the second term scales by $\bar{\tau}/\tau_{\text{sum}} \gg 1$. $\square$

---

## Falsifiable Predictions for Iteration 10 Validation

- **P31 (Theorem 30 — Compaction Savings):** Over a 60-turn PLE episode ($T_0 = 1500, T_{\text{pin}} = 2000, \bar{\tau} = 2200, W = 8, \tau_{\text{sum}} = 150$), sliding-window compaction cuts cumulative input tokens by **$> 65\%$** (from $\sim 4.1\text{M} \to \sim 1.3\text{M}$ tokens), matching the exact closed-form formula identically.
- **P32 (Theorem 31 — TPM Survival Monte Carlo):** Over 10,000 simulated sliding-window TPM burst events ($P = 60\text{ s}$), the old 28 s backoff suffers $\approx 53.3\% \pm 1.5\%$ crashes whereas our upgraded 71 s backoff achieves **$0.0\%$ crashes** ($100\%$ survival).
- **P33 (Theorem 32 + Real PLE Harbor Validation):** Re-running `wind-diaphragm-shear` (and testing a second official dev task, `roof-deck-design`) in real Docker Harbor with Iteration 10 eliminates the HTTP 429 TPM crash, emits real non-null token `usage` counts into Harbor's `results.json`, and keeps the harness alive through full completion!
