# Iteration 5 — Mathematical Theory of Error-Driven Guardrail Distillation & Closed-Loop Wake–Sleep Convergence

> **Goal:** Close the full autonomous Wake–Sleep loop for live LLM runs on PLE: when Wake episodes fail hard safety gates ($S_x = 0$) or trigger leaf `ContractError`s, **Sleep** automatically diagnoses recurring failure modes, distills concise structural guardrail lessons into the exact relevant tree nodes, and evolves the tree monotonically until reaching a provable **MDL equilibrium** without cycling or prompt bloat.

---

## 1. Theorem 15 — Failure-Mode Coverage & Distribution-Free Residual Failure Decay

### Setup
Suppose across the task distribution $\mathcal{D}$, baseline safety-gate failures ($S_x = 0$) decompose into $K \ge 1$ latent engineering failure modes $\mathcal{F} = \{f_1, \dots, f_K\}$ (e.g., missing imperial-to-SI conversion, omitted code-limit check, unparsed CSV schedule, ignored CAD clash) with occurrence weights $w_1 \ge w_2 \ge \dots \ge w_K > 0$ and baseline failure probability $p_{\text{fail}}^{(0)} = \sum_{j=1}^{K} w_j \le 1$.

During Sleep round $t \in \{1, \dots, R\}$, we run $n$ Wake episodes. Any previously unmitigated failure mode $f_j \notin \mathcal{G}_{t-1}$ observed in at least one failing trace is distilled into a targeted guardrail $g_j$ (either a deterministic `verify/` check or a concise structural failure-lesson attached to its branch) with:
- **Mitigation efficacy** $\gamma_j \in (0, 1]$ (reducing mode $f_j$'s failure probability from $w_j$ to $(1 - \gamma_j) w_j$),
- **False-alarm / skill-harm rate** $\psi_j \in [0, 1)$ (probability that guardrail $g_j$ induces a new failure on an otherwise passing task, capturing *Agent Skills Can Be Harmful*, arXiv:2608.11888).

### Statement (Theorem 15 — Exact Guardrail Net-Benefit & Residual Failure Decay)
1. **Exact Guardrail Acceptance Criterion:** Adding guardrail $g_j$ strictly reduces expected safety-gate failure rate iff:
   $$\gamma_j\, w_j \;>\; \psi_j \big(1 - p_{\text{fail}}^{(t-1)}\big).$$
   In particular, for deterministic contract-checked guardrails ($\psi_j = 0$), any positive-efficacy guardrail ($\gamma_j w_j > 0$) is strictly beneficial.
2. **Distribution-Free Closed-Loop Decay Bound:** Suppose all accepted guardrails satisfy $\psi_j = 0$ and uniform efficacy $\gamma \in (0, 1]$. Over $R \ge 1$ Wake–Sleep rounds drawing $n \ge 1$ i.i.d. episodes per round from $\mathcal{D}$, the expected residual safety-gate failure rate satisfies:
   $$\mathbb{E}\big[p_{\text{fail}}^{(R)}\big] \;=\; \sum_{j=1}^{K} w_j \Big( (1 - \gamma) + \gamma\,(1 - w_j)^{n R} \Big) \;\le\; (1 - \gamma)\, p_{\text{fail}}^{(0)} \;+\; \frac{\gamma\, K}{e\, n R}.$$
   Crucially, the **unseen-mode tail bound $\frac{\gamma K}{e n R}$ is completely independent of the failure-mode weights $\{w_j\}$** (holding identically for uniform or heavy-tailed Zipf failure distributions!).

### Proof
1. Before adding $g_j$, failure probability is $p_{\text{fail}}^{(t-1)}$ and pass probability is $1 - p_{\text{fail}}^{(t-1)}$. Guardrail $g_j$ prevents $\gamma_j w_j$ failures while introducing at most $\psi_j (1 - p_{\text{fail}}^{(t-1)})$ new failures on passing tasks. Net failure change is $\psi_j(1 - p_{\text{fail}}^{(t-1)}) - \gamma_j w_j < 0 \iff \gamma_j w_j > \psi_j(1 - p_{\text{fail}}^{(t-1)})$.
2. Across $n R$ i.i.d. episodes, failure mode $f_j$ fails to appear in every episode with probability $(1 - w_j)^{n R}$. If it never appears, it remains unmitigated (residual weight $w_j$); if it appears at least once (probability $1 - (1 - w_j)^{n R}$), it is mitigated to $(1 - \gamma) w_j$. Hence its expected residual contribution is:
   $$w_j (1 - w_j)^{n R} + (1 - \gamma) w_j \big(1 - (1 - w_j)^{n R}\big) = w_j \Big((1 - \gamma) + \gamma (1 - w_j)^{n R}\Big).$$
   Using $1 - w \le e^{-w}$, we have $w_j (1 - w_j)^{n R} \le w_j e^{-n R w_j}$. For any $m = n R \ge 1$, the function $h(w) = w e^{-m w}$ on $[0, 1]$ satisfies $h'(w) = (1 - m w) e^{-m w} = 0$ at $w^* = 1/m$, giving global maximum $h(1/m) = \frac{1}{e m} = \frac{1}{e n R}$. Summing over $j = 1, \dots, K$ yields:
   $$\mathbb{E}\big[p_{\text{fail}}^{(R)}\big] \le (1 - \gamma)\sum_{j=1}^K w_j + \gamma \sum_{j=1}^K \frac{1}{e n R} = (1 - \gamma)\, p_{\text{fail}}^{(0)} + \frac{\gamma K}{e n R}. \quad \blacksquare$$

---

## 2. Theorem 16 — Monotone Fixed-Point Convergence & Hard Anti-Bloat Ceiling

### Statement (Theorem 16 — Lyapunov Termination & Complexity Ceiling of MDL-Gated Sleep)
Consider an iterative Wake–Sleep optimizer over a fixed dev corpus $\mathcal{X}$ of size $n$ starting from $\mathcal{T}_0$, which accepts a candidate mutation $\mathcal{T}_t \to \mathcal{T}_{t+1}$ iff the Certified Generalization Score (Theorem 3) improves by at least $\eta > 0$:
$$G_n(\mathcal{T}_{t+1}; \delta) \;\ge\; G_n(\mathcal{T}_t; \delta) + \eta.$$
Then:
1. **Zero Cycling & Finite-Step Termination:** The trajectory $\{\mathcal{T}_t\}$ can never revisit any previous tree and MUST converge to an $\eta$-local MDL equilibrium in at most:
   $$T_{\max} \;\le\; \left\lfloor \frac{1 - G_n(\mathcal{T}_0; \delta)}{\eta} \right\rfloor \quad \text{accepted steps.}$$
2. **Hard A-Priori Description-Length Ceiling:** Every accepted tree $\mathcal{T}_t$ along the entire evolution trajectory obeys:
   $$\mathrm{DL}(\mathcal{T}_t) \;\le\; \mathrm{DL}_{\max} := \max\!\left(0,\; \frac{2n\big(1 - G_n(\mathcal{T}_0; \delta)\big)^2 - \ln(1/\delta)}{\beta \ln 2}\right),$$
   guaranteeing mathematically that the Skill Tree **cannot bloat unboundedly**.

### Proof
1. Since $\hat{R}_n(\mathcal{T}) \le 1$ and $\Psi_n(\mathcal{T}; \delta) > 0$, the Lyapunov potential $G_n(\mathcal{T}; \delta) = \hat{R}_n(\mathcal{T}) - \Psi_n(\mathcal{T}; \delta) < 1$ is strictly bounded above. Strict monotonicity $G_n(\mathcal{T}_{t+1}) \ge G_n(\mathcal{T}_t) + \eta$ makes revisiting any tree impossible, and $G_n(\mathcal{T}_0) + T \eta \le G_n(\mathcal{T}_T) < 1$ implies $T \le \lfloor (1 - G_n(\mathcal{T}_0)) / \eta \rfloor$.
2. For every accepted step $t$, $G_n(\mathcal{T}_0) \le G_n(\mathcal{T}_t) \le 1 - \Psi_n(\mathcal{T}_t) \implies \Psi_n(\mathcal{T}_t) \le 1 - G_n(\mathcal{T}_0)$. Squaring both sides gives $\frac{\beta\,\mathrm{DL}(\mathcal{T}_t)\ln 2 + \ln(1/\delta)}{2n} \le (1 - G_n(\mathcal{T}_0))^2$. Solving for $\mathrm{DL}(\mathcal{T}_t)$ yields $\mathrm{DL}_{\max}$. $\blacksquare$

---

## 3. Theorem 17 — Budgeted Context-Aware Failure-Lesson Packing

### Setup
To prevent guardrail lessons from bloating node prompts (which degrades attention per Theorem 1), each Skill Tree node $v$ enforces a hard **lesson token budget** $B_{\text{tok}}(v) > 0$. Given $L$ candidate failure lessons $\{g_1, \dots, g_L\}$ for node $v$, each with prevented-failure value $v_j = \gamma_j w_j > 0$ and token cost $c_j \in (0, B_{\text{tok}}(v)]$, let $V^* = \max\{\sum_{j \in S} v_j : \sum_{j \in S} c_j \le B_{\text{tok}}(v)\}$ be the exact 0–1 knapsack optimum.

### Statement (Theorem 17 — Density-Greedy Approximation Guarantee)
Sort lessons by value-per-token density $\rho_1 \ge \rho_2 \ge \dots \ge \rho_L$ ($\rho_j = v_j / c_j$), let $S_{\text{greedy}}$ be the maximal prefix fitting in $B_{\text{tok}}(v)$, and let $S_{\text{alg}} = \arg\max\{V(S_{\text{greedy}}),\, V(\{j_{\max}\})\}$ where $j_{\max} = \arg\max_j v_j$. Then:
1. **Worst-Case Approximation:** $V(S_{\text{alg}}) \ge \frac{1}{2} V^*$.
2. **Compact-Lesson Near-Optimality:** Whenever every individual lesson obeys $c_j \le \varepsilon\, B_{\text{tok}}(v)$ for $\varepsilon \in (0, 1)$, pure density-greedy packing already satisfies:
   $$V(S_{\text{greedy}}) \;\ge\; (1 - \varepsilon)\, V^*.$$

### Proof
Let $V_{\text{LP}}^* \ge V^*$ be the fractional knapsack optimum, which takes the exact greedy prefix $S_{\text{greedy}}$ plus a fraction $\lambda \in [0, 1)$ of the first non-fitting item $k$ (if all items fit, $V(S_{\text{greedy}}) = V^*$ trivially). Thus $V(S_{\text{greedy}}) + v_k > V_{\text{LP}}^* \ge V^*$, whence $\max(V(S_{\text{greedy}}), v_k) \ge \frac{1}{2} V^*$, proving Part 1 since $v_{j_{\max}} \ge v_k$. For Part 2, if $c_k \le \varepsilon B_{\text{tok}}(v)$, then the remaining unused budget is $< c_k \le \varepsilon B_{\text{tok}}(v)$, so the packed budget satisfies $C(S_{\text{greedy}}) > (1 - \varepsilon) B_{\text{tok}}(v)$. Because every item in $S_{\text{greedy}}$ has density $\ge \rho_k$ while every unpacked item has density $\le \rho_k$, the average density of $S_{\text{greedy}}$ is at least the average density of the fractional optimum: $\frac{V(S_{\text{greedy}})}{C(S_{\text{greedy}})} \ge \frac{V_{\text{LP}}^*}{B_{\text{tok}}(v)} \implies V(S_{\text{greedy}}) > (1 - \varepsilon) V_{\text{LP}}^* \ge (1 - \varepsilon) V^*$. $\blacksquare$

---

## 4. Falsifiable Empirical Predictions for Iteration 5

| Prediction | Theorem | Experimental Test (`experiments/iteration_5_validation.py`) | Pass Criterion |
| :--- | :---: | :--- | :--- |
| **P16 (Failure-Mode Decay & Harm Gate)** | Thm 15 | 200-trial simulation over $R=6$ rounds ($n=29, K=8$ Zipf modes, $\gamma=0.85$); also test harmful $\psi > 0$ guardrails. | Empirical residual failure matches exact Theorem 15.2 curve within $0.015$, stays strictly $\le (1-\gamma)p_{\text{fail}}^{(0)} + \frac{\gamma K}{e n R}$, and rejects harmful guardrails. |
| **P17 (Monotone MDL Convergence)** | Thm 16 | Run closed-loop $\eta$-monotone Sleep evolution over 30 candidate proposals (including duplicates/harmful mutations). | Zero cycles, finite termination $\le T_{\max}$, and $\mathrm{DL}(\mathcal{T}_t) \le \mathrm{DL}_{\max}$ at every step. |
| **P18 (Budgeted Distillation & Pass-Rate Lift)** | Thm 17 | Run `GuardrailDistiller` across 12 failing engineering traces under a strict 60-token/node cap, pack lessons, inject into `SkillNode.guardrail_lessons`, and measure multi-round safety pass rate. | Density packer achieves $\ge (1 - \varepsilon) V^*$ against exact brute-force knapsack; safety-gate pass rate jumps from $33.3\%$ to $\ge 90\%$ while respecting hard token budgets. |
