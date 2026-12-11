# Iteration 2 — Mathematical Theory of Prior-Guided Contextual Tree Routing & Compositional Leaf Chains

> **Prior Iterations Recap:**
> - **Iteration 0** ([iteration_0_skill_tree_theory.md](iteration_0_skill_tree_theory.md)): Sublinear $O(k b \log_b N)$ context scaling ($b^* = e \approx 3$), exponential safety-gate leverage + strict-contract non-harmfulness ($\eta_j \to 0$), and uniform Kraft–Hoeffding MDL bound $G_n(\mathcal{T}; \delta)$.
> - **Iteration 1** ([iteration_1_routing_and_abstraction_theory.md](iteration_1_routing_and_abstraction_theory.md)): Supermartingale H-UCB regret $O((b\log_b N)\ln T)$ (Theorem 4), branch coherence splitting + paired variance reduction + exact Empirical-Bernstein/Hoeffding crossover $n_0^*(0.05) = 52$ (Theorem 5 & Cor. 5.3), and parametric abstraction threshold $m^*$ (Theorem 6).
>
> **Iteration 2 Goal:** Bridge single-context single-leaf bandits to **real multi-discipline, multi-step PLE engineering workflows**:
> 1. **Theorem 7 (Prior-Guided Contextual H-UCB — `PS-HUCB`):** Fuse frozen LLM semantic routing priors $p_0(u \mid z)$ with empirical tree rewards so accurate priors give near-zero regret *while* adversarially miscalibrated priors still provably recover with logarithmic regret.
> 2. **Theorem 8 (Compositional Leaf Chains & Macro-Leaf Compilation):** Prove exponential reliability leverage of compiling recurring $L$-step leaf pipelines into deterministic composite macro-leaves, plus the exact MDL compilation threshold.
> 3. **Theorem 9 (Prerequisite DAG Closure):** Prove exact context-token and routing-error savings of auto-mounting a leaf's prerequisite closure vs. repeated top-down tree traversals.

---

## 1. Theorem 7 — Prior-Guided Contextual Hierarchical UCB (`PS-HUCB`)

### Setup & Definition 7.1 (Contextual Tree Bandit with Frozen LLM Routing Priors)
Let each incoming PLE task $x_t \sim \mathcal{D}$ be mapped to a discrete context bucket $z_t = z(x_t) \in \{1, \dots, K_C\}$ (e.g., engineering discipline / deliverable modality). Within each context $z$, the balanced $b$-ary Skill Tree $\mathcal{T}$ of depth $D$ ($N = b^D$ leaves) satisfies $\Delta_{\text{sep}}(c \mid z)$-hierarchical separability along optimal path $(v_0^*, v_1^*(z), \dots, v_D^*(z))$:
$$\Delta_{\text{sep}}(c \mid z) := \underline{\mu}_{v_d^*(z) \mid z} - \overline{\mu}_{c \mid z} > 0 \qquad \forall d \in \{1, \dots, D\},\; c \in \operatorname{children}(v_{d-1}^*(z)) \setminus \{v_d^*(z)\}.$$

In addition, the frozen foundation model $\phi$ provides a bounded prior score $p_0(u \mid z) \in [0, 1]$ for every node $u \in V$ in context $z$, with unknown miscalibration bias $b(u \mid z) := p_0(u \mid z) - \mu(u \mid z) \in [-1, 1]$.

### Definition 7.2 (`PS-HUCB` Algorithm)
Fix prior pseudo-count weight $\kappa > 0$ and optimism bias margin $\bar{b} \in [0, 1]$ (setting $\bar{b} = 1$ requires *zero* assumptions on LLM prior calibration; setting $\bar{b} = \varepsilon_0 < 1$ exploits a known calibration guarantee $|p_0(u \mid z) - \mu(u \mid z)| \le \varepsilon_0$). At round $t$ with context $z = z_t$, starting from root $v_0 = r$, descend top-down choosing at each internal branch:
$$c = \arg\max_{u \in \operatorname{children}(v)} \mathrm{PS\text{-}UCB}_t(u \mid z),$$
where, for $s = n_{t-1}(u, z)$ prior pulls of node $u$ in context $z$ and cumulative reward $W_{t-1}(u, z) = \sum_{k=1}^{s} R^{(k)}$:
$$\mathrm{PS\text{-}UCB}_t(u \mid z) := \frac{\kappa\, \min\!\big(1,\, p_0(u \mid z) + \bar{b}\big) + W_{t-1}(u, z)}{\kappa + s} \;+\; \frac{\sqrt{2 s \ln(\max(2, t))}}{\kappa + s}.$$
Upon executing the reached leaf $\ell_t$ and observing reward $R_t \in [0, 1]$, update $n_t(u, z) \leftarrow n_{t-1}(u, z) + 1$ and $W_t(u, z) \leftarrow W_{t-1}(u, z) + R_t$ for every ancestor $u \in \mathrm{Path}(\ell_t)$.

### Statement (Theorem 7 — Dual Calibrated Jumpstart & Adversarial Recovery Guarantee)
Assume $|p_0(u \mid z) - \mu(u \mid z)| \le \bar{b}$ for all nodes $u$ along the optimal path (which holds **unconditionally for every possible prior $p_0 \in [0, 1]$** when $\bar{b} = 1$). For any suboptimal sibling $c \neq v_d^*(z)$ at depth $d$ in context $z$, define the **clamped prior-miscalibration overhang**:
$$A_{c \mid z} := \max\!\Big(0,\; \min\!\big(1,\, p_0(c \mid z) + \bar{b}\big) - \overline{\mu}_{c \mid z} - \Delta_{\text{sep}}(c \mid z)\Big) \;\le\; 1.$$
Then:
1. **Zero-Pull Instant Pruning Under Accurate Calibrated Priors:** If the LLM prior is $\bar{b}$-calibrated with $2\bar{b} < \Delta_{\text{sep}}(c \mid z)$, then $A_{c \mid z} = 0$ and at $s = 0$ we immediately have $\mathrm{PS\text{-}UCB}_t(c \mid z) = p_0(c \mid z) + \bar{b} < \underline{\mu}_{v_d^*(z) \mid z} \le \mathrm{PS\text{-}UCB}_t(v_d^*(z) \mid z)$ whenever the concentration event holds on $v_d^*(z)$, incurring **$O(1)$ pulls** of suboptimal branch $c$ instead of $\Theta(\ln T / \Delta_{\text{sep}}^2)$!
2. **Guaranteed Logarithmic Recovery Under Arbitrary / Adversarial Miscalibration ($\bar{b} = 1$):** Even if the LLM prior is 100% adversarially inverted ($p_0(c \mid z) = 1$, $p_0(v_d^* \mid z) = 0$), the expected cumulative regret of `PS-HUCB` across all $K_C$ contexts over horizon $T$ satisfies:
   $$\mathcal{R}_{\text{PS-HUCB}}(T) \;\le\; \sum_{z=1}^{K_C} \sum_{d=1}^{D} \sum_{\substack{c \in \operatorname{children}(v_{d-1}^*(z)) \\ c \neq v_d^*(z)}} \Delta_{\max}(c \mid z) \left( \frac{2\kappa\, A_{c \mid z}}{\Delta_{\text{sep}}(c \mid z)} + \frac{32 \ln T}{\Delta_{\text{sep}}(c \mid z)^2} + 1 + \frac{\pi^2}{3} \right).$$
   In contrast, a pure prior-trusting greedy LLM router without empirical shrinkage suffers **linear regret** $\Omega(T \cdot \Delta_{\max})$ whenever the prior misranks the optimal branch.

### Proof
Fix context $z$, depth $d$, optimal child $u^* = v_d^*(z)$, and suboptimal sibling $c \neq u^*$. Let $\Delta := \Delta_{\text{sep}}(c \mid z) = \underline{\mu}_{u^*} - \overline{\mu}_c > 0$.

**Step 1 (Optimism on $u^*$ despite adversarial prior):** After $r = n_{t-1}(u^*, z) \ge 0$ pulls of $u^*$, since $\underline{\mu}_{u^*} \le 1$ and $\underline{\mu}_{u^*} \le p_0(u^* \mid z) + \bar{b}$ (by hypothesis $|p_0(u^* \mid z) - \mu| \le \bar{b}$, and trivially for $\bar{b} = 1$ since $\min(1, p_0 + 1) = 1 \ge \underline{\mu}_{u^*}$):
$$\mathrm{PS\text{-}UCB}_t(u^* \mid z) = \frac{\kappa\,\min(1,\, p_0(u^* \mid z) + \bar{b}) + W_{t-1}(u^*, z)}{\kappa + r} + \frac{\sqrt{2 r \ln t}}{\kappa + r} \;\ge\; \underline{\mu}_{u^*} + \frac{\sum_{k=1}^{r}(R^{(k)} - \underline{\mu}_{u^*}) + \sqrt{2 r \ln t}}{\kappa + r}.$$
Define the bad event $E_2(t, r) := \left\{\sum_{k=1}^{r}(\underline{\mu}_{u^*} - R^{(k)}) \ge \sqrt{2 r \ln t}\right\}$. Exactly as in Theorem 4, $Y_k = \underline{\mu}_{u^*} - R^{(k)}$ is a supermartingale difference of range width $1$, so Azuma–Hoeffding gives $\mathbb{P}(E_2(t, r)) \le t^{-4}$ (and for $r = 0$, $E_2(t, 0) = \emptyset$ has probability $0$). Whenever $E_2(t, r)$ fails, $\mathrm{PS\text{-}UCB}_t(u^* \mid z) > \underline{\mu}_{u^*}$.

**Step 2 (Upper bound on suboptimal sibling $c$):** After $s = n_{t-1}(c, z) \ge 0$ pulls of $c$, define the bad event $E_1(t, s) := \left\{\sum_{k=1}^{s}(R^{(k)} - \overline{\mu}_c) \ge \sqrt{2 s \ln t}\right\}$. Again by Azuma–Hoeffding, $\mathbb{P}(E_1(t, s)) \le t^{-4}$ (and $0$ for $s = 0$). Whenever $E_1(t, s)$ fails, setting $p_0^+(c) := \min(1, p_0(c \mid z) + \bar{b}) \le 1$:
$$\mathrm{PS\text{-}UCB}_t(c \mid z) < \frac{\kappa\, p_0^+(c) + s \overline{\mu}_c + 2\sqrt{2 s \ln t}}{\kappa + s} = \overline{\mu}_c + \frac{\kappa(p_0^+(c) - \overline{\mu}_c) + 2\sqrt{2 s \ln t}}{\kappa + s}.$$

**Step 3 (Pull threshold for $\mathrm{PS\text{-}UCB}_t(c \mid z) < \mathrm{PS\text{-}UCB}_t(u^* \mid z)$):**
When neither $E_1(t, s)$ nor $E_2(t, r)$ occurs, $\mathrm{PS\text{-}UCB}_t(c \mid z) < \underline{\mu}_{u^*} < \mathrm{PS\text{-}UCB}_t(u^* \mid z)$ holds whenever
$$\frac{\kappa(p_0^+(c) - \overline{\mu}_c) + 2\sqrt{2 s \ln t}}{\kappa + s} \le \Delta \iff \kappa\big(p_0^+(c) - \overline{\mu}_c - \Delta\big) + 2\sqrt{2 s \ln t} \le s \Delta.$$
- **Part 1 (Calibrated Prior):** If $p_0(c \mid z) - \overline{\mu}_c \le \bar{b}$ and $2\bar{b} < \Delta$, then $p_0^+(c) - \overline{\mu}_c - \Delta \le p_0(c \mid z) + \bar{b} - \overline{\mu}_c - \Delta < 0$, so at $s = 0$ the LHS is strictly negative while the RHS is $0$; thus $c$ is never selected unless $E_2(t, r)$ occurs (probability $\le \sum_{t,r} t^{-4} \le \pi^2 / 6 = O(1)$).
- **Part 2 (Arbitrary Prior):** Replacing $p_0^+(c) - \overline{\mu}_c - \Delta$ by $A_{c \mid z} \in [0, 1]$, it suffices that BOTH $\kappa A_{c \mid z} \le \frac{s \Delta}{2}$ AND $2\sqrt{2 s \ln T} \le \frac{s \Delta}{2}$. The first holds for $s \ge \frac{2 \kappa A_{c \mid z}}{\Delta}$; the second holds for $s \ge \frac{32 \ln T}{\Delta^2}$ (since $\frac{s \Delta}{2} \ge \sqrt{8 s \ln T} \iff s \ge \frac{32 \ln T}{\Delta^2}$). Thus $s \ge m_0^{\text{PS}} := \left\lceil \frac{2\kappa A_{c \mid z}}{\Delta} + \frac{32 \ln T}{\Delta^2} \right\rceil$ guarantees neither bad event can allow selecting $c$. Union-bounding $\mathbb{P}(E_1(t, s)) + \mathbb{P}(E_2(t, r)) \le 2 t^{-4}$ over $s, r \le t$ adds at most $2 \sum_{t=1}^{\infty} t^{-2} = \pi^2 / 3$ expected pulls. Summing across contexts, depths, and siblings completes the proof. $\blacksquare$

---

## 2. Theorem 8 — Compositional Leaf Chains & Macro-Leaf Compilation Threshold

### Setup
Real PLE tasks frequently execute ordered $L$-step deterministic leaf pipelines $\pi = (\ell_1 \to \ell_2 \to \dots \to \ell_L)$ (e.g., `unit_converter` $\to$ `voltage_drop` $\to$ `safety_gate_checker`).
- Under **Atomic Chaining**, the LLM performs $L$ separate tool invocations. Step $k \in \{1, \dots, L\}$ succeeds with probability $(1 - \varepsilon_{\text{route}, k})(1 - \delta_{\text{glue}, k})$, where $\varepsilon_{\text{route}, k}$ is routing error and $\delta_{\text{glue}, k}$ is intermediate argument-transcription/glue error.
- Under a **Compiled Composite Macro-Leaf** $\ell_{1:L} = \ell_L \circ \dots \circ \ell_1$, the LLM performs only **1** routing decision and **1** entry-argument extraction; all $L - 1$ internal data handoffs are deterministic Python calls ($\varepsilon_{\text{route}, k} = \delta_{\text{glue}, k} = 0$ for $k \ge 2$).

### Statement (Theorem 8 — Exponential Composition Gain & MDL Compilation Rule)
1. **Exponential Reliability Leverage:** Under independent handoff errors, the ratio of end-to-end chain success probabilities satisfies:
   $$\frac{P_{\text{macro}}(L)}{P_{\text{atom}}(L)} = \prod_{k=2}^{L} \frac{1}{(1 - \varepsilon_{\text{route}, k})(1 - \delta_{\text{glue}, k})} \;\ge\; \exp\!\left( \sum_{k=2}^{L} (\varepsilon_{\text{route}, k} + \delta_{\text{glue}, k}) \right).$$
   For uniform per-handoff failure rate $e = 1 - (1 - \varepsilon)(1 - \delta) \in (0, 1)$, the absolute success-rate gain $\Delta P(L) = P_{\text{macro}}(L) - P_{\text{atom}}(L) = (1 - e)\big(1 - (1 - e)^{L - 1}\big)$ is strictly increasing and concave in chain length $L$.
2. **Exact Sleep-Phase Macro Compilation Criterion:** Suppose chain $\pi$ occurs on a fraction $f_\pi \in (0, 1]$ of tasks with conditional utility $\bar{U}_\pi = \mathbb{E}[U_x \mid \pi, \text{pass}]$, and compiling $\pi$ into a call-by-reference macro-leaf increases tree description length by $\Delta \mathrm{DL}_{\text{macro}} > 0$ bits. Then compiling $\pi$ strictly improves Theorem 3's Certified Generalization Score $G_n(\mathcal{T}; \delta)$ iff:
   $$f_\pi \cdot \bar{U}_\pi \cdot \Big(P_{\text{macro}}(L) - P_{\text{atom}}(L)\Big) \;>\; \Psi_n\big(\mathrm{DL}(\mathcal{T}) + \Delta \mathrm{DL}_{\text{macro}}\big) - \Psi_n\big(\mathrm{DL}(\mathcal{T})\big).$$

### Proof
1. Directly $P_{\text{atom}}(L) = \prod_{k=1}^{L} (1 - \varepsilon_{\text{route}, k})(1 - \delta_{\text{glue}, k})$ while $P_{\text{macro}}(L) = (1 - \varepsilon_{\text{route}, 1})(1 - \delta_{\text{glue}, 1})$. Dividing cancels the $k = 1$ factor. Since $(1 - a)(1 - b) \le e^{-(a + b)}$ for all $a, b \in [0, 1)$, taking reciprocals gives $\prod_{k=2}^L [(1 - \varepsilon_k)(1 - \delta_k)]^{-1} \ge \exp(\sum_{k=2}^L (\varepsilon_k + \delta_k))$. Monotonicity and concavity of $1 - (1 - e)^{L-1}$ follow from its first difference $e(1-e)^{L-1} > 0$ and second difference $-e^2(1-e)^{L-1} < 0$.
2. The expected reward gain across the task distribution is $\Delta \hat{R}_n = f_\pi \bar{U}_\pi (P_{\text{macro}}(L) - P_{\text{atom}}(L))$. Comparing $G_n(\mathcal{T} \cup \{\ell_{1:L}\}) > G_n(\mathcal{T})$ yields the stated inequality immediately. $\blacksquare$

---

## 3. Theorem 9 — Dependency-Aware Prerequisite Closure Savings (Tree + DAG Edges)

### Statement (Theorem 9)
Suppose a target leaf $\ell$ at depth $D \ge 2$ in a $b$-ary Skill Tree has a prerequisite DAG closure $\mathrm{Anc}_{\text{dep}}(\ell)$ containing $r = |\mathrm{Anc}_{\text{dep}}(\ell)| \ge 1$ prerequisite leaves (e.g., `voltage_drop` $\to$ `unit_converter`), each of spec token cost $c_{\text{leaf}}$, with internal branch summary cost $c_{\text{int}}$ and per-hop routing success $p_{\text{hop}} = 1 - \varepsilon_{\text{hop}} \in (0, 1)$.
Comparing **$r + 1$ independent top-down traversals** against **1 traversal to $\ell$ + automatic topological prerequisite mounting**:
1. **Context Token Savings:** Prerequisite auto-mounting eliminates all $r$ redundant internal-branch descents, saving
   $$\Delta C_{\text{prereq}} = r \cdot b (D - 1) c_{\text{int}} \quad \text{tokens per task}$$
   (strictly positive whenever $r \ge 1$ and $D \ge 2$).
2. **Routing Reliability Gain:** Jointly locating $\ell$ and its $r$ prerequisites succeeds with probability $p_{\text{hop}}^D$ instead of $p_{\text{hop}}^{(r+1)D}$, a multiplicative success gain of:
   $$\frac{p_{\text{hop}}^{D}}{p_{\text{hop}}^{(r+1)D}} = p_{\text{hop}}^{-r D} \;\ge\; \exp\!\big(r D \varepsilon_{\text{hop}}\big).$$

### Proof
Each independent top-down traversal from root to a depth-$D$ leaf inspects $D - 1$ internal levels of $b$ children ($b(D-1)c_{\text{int}}$ tokens) plus the target leaf level. Auto-mounting loads only the $r$ prerequisite leaf specs directly from the DAG edges without inspecting internal siblings, saving exactly $r \cdot b(D - 1)c_{\text{int}}$ internal tokens. Similarly, reducing $D(r + 1)$ stochastic routing hops to $D$ hops multiplies routing success probability by $p_{\text{hop}}^{-r D} = (1 - \varepsilon_{\text{hop}})^{-r D} \ge \exp(r D \varepsilon_{\text{hop}})$ since $1 - x \le e^{-x}$. $\blacksquare$

---

## 4. Falsifiable Empirical Predictions for Iteration 2

| Prediction | Theorem | Experimental Test (`experiments/iteration_2_validation.py`) | Pass Criterion |
| :--- | :---: | :--- | :--- |
| **P7 (`PS-HUCB` Jumpstart & Recovery)** | Thm 7 | 4-context ($K_C = 4$), $N = 81$ ($b=3, D=4$) tree over $T = 4000$ rounds comparing Cold H-UCB, Calibrated `PS-HUCB`, Adversarial `PS-HUCB`, and Pure Greedy Prior. | (a) Calibrated `PS-HUCB` achieves $> 10\times$ lower regret than Cold H-UCB (near-zero); (b) Under an adversarially inverted prior, Pure Prior suffers linear regret while `PS-HUCB` recovers with $> 3\times$ lower regret, $< 1.35\times$ Cold-HUCB overhead, and strictly below Theorem 7's bound. |
| **P8 (Macro-Leaf Composition)** | Thm 8 | (a) 20,000-trial simulation for chain lengths $L \in \{2, 3, 4, 5\}$ ($e = 0.14$); (b) MDL compilation gate accepts frequent $L=3$ chain & rejects rare chain; (c) Real end-to-end execution of `imperial_electrical_check` macro-leaf. | Empirical reliability ratio matches $(1-e)^{-(L-1)}$ within $0.03$; MDL gate discriminates frequent vs. rare chains; real macro-leaf executes cleanly with strict `ContractError` propagation. |
| **P9 (Prerequisite Closure Savings)** | Thm 9 | Measure tokens & simulated routing success across $r \in \{1, 2, 3\}$ prerequisites on Depth-4 ($N=81$) tree. | Exact token savings match $r \cdot b(D-1)c_{\text{int}}$ and routing success gain matches $p_{\text{hop}}^{-r D}$. |
