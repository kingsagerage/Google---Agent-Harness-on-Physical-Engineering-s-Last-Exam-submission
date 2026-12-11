# Iteration 1 — Mathematical Theory of Hierarchical Tree Routing, Counterfactual Credit Assignment, and Parametric Abstraction

> **Iteration 0 Recap:** In [iteration_0_skill_tree_theory.md](iteration_0_skill_tree_theory.md), we proved (1) sublinear $O(k b \log_b N)$ context scaling with optimal integer branching $b^* = 3$, (2) exponential safety-gate leverage and strict-contract non-harmfulness ($\eta_j \to 0$), and (3) a uniform Kraft–Hoeffding MDL generalization bound $G_n(\mathcal{T}; \delta)$ for $n = 29$ tasks.
>
> **Iteration 1 Goal:** Prove *why and when* top-down RL routing on a Skill Tree learns exponentially faster than flat libraries (**Theorem 4**), *how* to split incoherent branches and assign low-variance counterfactual credit on small $n = 29$ dev sets (**Theorem 5**), and *exact compression thresholds* governing when Sleep-phase parametric refactoring improves held-out generalization (**Theorem 6**).

---

## 1. Theorem 4 — Exponential Sample-Complexity Advantage of Hierarchical Tree-UCB (H-UCB)

### Setup & Definition 4.1 (Subtree-Separable Skill Tree Bandit)
Consider a balanced $b$-ary Skill Tree $\mathcal{T}$ of depth $D \ge 1$ with $N = b^D$ executable leaves $\mathcal{L}$. For a fixed task family (context cluster), pulling leaf $\ell \in \mathcal{L}$ yields an i.i.d. safety-gated reward $R \in [0, 1]$ with unknown mean $\mu_\ell \in [0, 1]$, and unique optimal leaf $\ell^*$ with root-to-leaf path $(v_0^*, v_1^*, \dots, v_D^* = \ell^*)$ and optimal reward $\mu^* = \mu_{\ell^*}$.

For every node $v \in V$, denote the leaf reward envelope of its subtree $\mathcal{L}(v)$ by
$$\underline{\mu}_v := \min_{\ell \in \mathcal{L}(v)} \mu_\ell, \qquad \overline{\mu}_v := \max_{\ell \in \mathcal{L}(v)} \mu_\ell.$$
We say $\mathcal{T}$ is **$\Delta_{\text{sep}}$-hierarchically separable** if at every depth $d \in \{1, \dots, D\}$ and for every suboptimal sibling $c \in \operatorname{children}(v_{d-1}^*) \setminus \{v_d^*\}$, the **subtree separation margin** is strictly positive:
$$\Delta_{\text{sep}}(c) := \underline{\mu}_{v_d^*} - \overline{\mu}_c > 0.$$
*(Intuition: every skill inside the right engineering discipline/sub-branch beats every skill in an irrelevant sibling branch; e.g., electrical leaves outperform structural leaves on an electrical feeder task.)*

### Definition 4.2 (Top-Down Hierarchical UCB — H-UCB)
At round $t = 1, \dots, T$:
1. Start at root $v_0 = r$.
2. While $v$ is an internal branch, select child
   $$c = \arg\max_{u \in \operatorname{children}(v)} \mathrm{UCB}_t(u), \qquad \mathrm{UCB}_t(u) := \begin{cases} +\infty & \text{if } n_{t-1}(u) = 0, \\ \hat{\mu}_{t-1}(u) + \sqrt{\dfrac{2 \ln t}{n_{t-1}(u)}} & \text{otherwise.} \end{cases}$$
3. Execute the reached leaf $\ell_t = v_D$, observe reward $R_t \in [0, 1]$, and update $n_t(v) \leftarrow n_{t-1}(v) + 1$ and running mean $\hat{\mu}_t(v)$ for **every ancestor** $v \in \mathrm{Path}(\ell_t)$.

### Statement (Theorem 4 — Finite-Time Regret of H-UCB vs. Flat UCB1)
Under $\Delta_{\text{sep}}$-hierarchical separability, let $\Delta_{\max}(c) := \mu^* - \underline{\mu}_c \le 1$ be the worst-case instantaneous regret of entering suboptimal sibling $c$. Then for any horizon $T \ge 1$, the expected cumulative regret $\mathcal{R}_{\text{H-UCB}}(T) = \mathbb{E}\!\left[\sum_{t=1}^T (\mu^* - R_t)\right]$ satisfies:
$$\mathcal{R}_{\text{H-UCB}}(T) \;\le\; \sum_{d=1}^{D} \sum_{\substack{c \in \operatorname{children}(v_{d-1}^*) \\ c \neq v_d^*}} \Delta_{\max}(c) \left( \frac{8 \ln T}{\Delta_{\text{sep}}(c)^2} + 1 + \frac{\pi^2}{3} \right) \;=\; O\!\left(\frac{b \log_b N}{\Delta_{\text{sep}}^2} \ln T\right).$$
By contrast, **Flat UCB1** over the $N = b^D$ unstructured leaves requires exploring every suboptimal leaf individually, incurring regret $\Theta\!\left(\frac{N}{\Delta} \ln T\right) = \Theta\!\left(\frac{b^D}{\Delta} \ln T\right)$. Thus, H-UCB achieves an **exponential reduction** in arm-count dependence from $N = b^D$ to $b \log_b N$.

### Proof
Every suboptimal pull $\ell_t \neq \ell^*$ diverges from the optimal path $(v_0^*, \dots, v_D^*)$ at a **unique** first depth $d \in \{1, \dots, D\}$, entering a unique suboptimal sibling $c \in \operatorname{children}(v_{d-1}^*) \setminus \{v_d^*\}$. Therefore,
$$\mathcal{R}_{\text{H-UCB}}(T) \le \sum_{d=1}^{D} \sum_{c \neq v_d^*} \Delta_{\max}(c)\, \mathbb{E}\big[n_T(c)\big].$$
Fix a suboptimal sibling $c$ at depth $d$ and let $u^* := v_d^*$. Let $m_0 := \left\lceil \frac{8 \ln T}{\Delta_{\text{sep}}(c)^2} \right\rceil$. Decompose $n_T(c)$:
$$n_T(c) \le m_0 + \sum_{t=1}^{T} \mathbb{I}\!\Big\{c_t = c,\; n_{t-1}(c) \ge m_0\Big\}.$$
If $c$ is chosen at round $t$ over $u^*$, then $\mathrm{UCB}_t(c) \ge \mathrm{UCB}_t(u^*)$. Whenever $n_{t-1}(c) \ge m_0$, we have $2\sqrt{\frac{2 \ln t}{n_{t-1}(c)}} \le 2\sqrt{\frac{2 \ln T}{m_0}} \le \Delta_{\text{sep}}(c) = \underline{\mu}_{u^*} - \overline{\mu}_c$. Consequently, the event $\{c_t = c,\; n_{t-1}(c) \ge m_0\}$ implies that at least one of the following two bad concentration events occurs:
- **Event $E_1(t, s)$** (for some $s \in [m_0, t]$): $\hat{\mu}_{s}(c) - \overline{\mu}_c \ge \sqrt{\frac{2 \ln t}{s}}$,
- **Event $E_2(t, r)$** (for some $r \in [1, t]$): $\underline{\mu}_{u^*} - \hat{\mu}_{r}(u^*) \ge \sqrt{\frac{2 \ln t}{r}}$,

because if neither holds, then
$$\mathrm{UCB}_t(c) < \overline{\mu}_c + 2\sqrt{\frac{2 \ln t}{n_{t-1}(c)}} \le \overline{\mu}_c + \Delta_{\text{sep}}(c) = \underline{\mu}_{u^*} < \hat{\mu}_{t-1}(u^*) + \sqrt{\frac{2 \ln t}{n_{t-1}(u^*)}} = \mathrm{UCB}_t(u^*),$$
contradicting $c_t = c$.

**Handling Non-Stationarity Inside Subtrees (Supermartingale Azuma–Hoeffding):**
Even though the policy *inside* subtree $c$ is adaptive and non-stationary, let $\mathcal{F}_{k-1}$ be the history immediately prior to the $k$-th entry into subtree $c$, and let $R^{(k)}$ be the reward obtained on that $k$-th entry from leaf $\ell^{(k)} \in \mathcal{L}(c)$. Then $\mathbb{E}[R^{(k)} \mid \mathcal{F}_{k-1}] = \mu_{\ell^{(k)}} \le \overline{\mu}_c$, so $X_k := R^{(k)} - \overline{\mu}_c$ satisfies $\mathbb{E}[X_k \mid \mathcal{F}_{k-1}] \le 0$ and $X_k \in [-\overline{\mu}_c, 1 - \overline{\mu}_c]$ (range width $1$). Hence $S_s = \sum_{k=1}^s X_k$ is a supermartingale with bounded differences of width $1$. By the **Azuma–Hoeffding inequality**:
$$\mathbb{P}\big(E_1(t, s)\big) = \mathbb{P}\!\left(S_s \ge \sqrt{2 s \ln t}\right) \le \exp\!\left(-\frac{2 (2 s \ln t)}{s \cdot 1^2}\right) = t^{-4}.$$
Symmetrically, on the $k$-th entry into $u^*$, $Y_k := \underline{\mu}_{u^*} - R^{(k)}$ satisfies $\mathbb{E}[Y_k \mid \mathcal{F}_{k-1}] = \underline{\mu}_{u^*} - \mu_{\ell^{(k)}} \le 0$ and has bounded range width $1$, so Azuma–Hoeffding yields $\mathbb{P}(E_2(t, r)) \le t^{-4}$.

Taking a union bound over $s \in [1, t]$ and $r \in [1, t]$:
$$\mathbb{E}[n_T(c)] \le m_0 + \sum_{t=1}^{T} \sum_{s=1}^{t} \sum_{r=1}^{t} \big(\mathbb{P}(E_1(t,s)) + \mathbb{P}(E_2(t,r))\big) \le \frac{8 \ln T}{\Delta_{\text{sep}}(c)^2} + 1 + 2\sum_{t=1}^{\infty} t^{-2} = \frac{8 \ln T}{\Delta_{\text{sep}}(c)^2} + 1 + \frac{\pi^2}{3}.$$
Summing over all $D(b - 1)$ suboptimal siblings along the optimal path completes the proof. $\blacksquare$

### Critical Boundary Insight (When Does H-UCB Break?)
Notice that Theorem 4 **requires $\Delta_{\text{sep}}(c) > 0$**. If an internal branch $v$ mixes heterogeneous leaves (some high-reward, some irrelevant/zero-reward), then $\underline{\mu}_{v^*}$ drops and $\overline{\mu}_c$ rises until $\Delta_{\text{sep}}(c) \le 0$, breaking coarse pruning! This directly motivates **Theorem 5**.

---

## 2. Theorem 5 — Branch Coherence Splitting & Paired Counterfactual Variance Reduction

### Statement (Theorem 5.1 — Exact Variance Reduction from Coherent Branch Splitting)
Let an internal branch $v$ contain a mixture of children partitioned into two disjoint sub-groups $A$ and $B$ with empirical routing weights $w_A, w_B > 0$ ($w_A + w_B = 1$) and conditional mean rewards $\mu_A, \mu_B$. Then partitioning $v$ into two sub-branches $(v_A, v_B)$ reduces the expected within-branch reward variance by *exactly*:
$$\Delta \mathrm{Var}(v \to \{v_A, v_B\}) := \mathrm{Var}(R \mid v) - \Big(w_A \mathrm{Var}(R \mid A) + w_B \mathrm{Var}(R \mid B)\Big) = w_A w_B (\mu_A - \mu_B)^2 \ge 0.$$

### Proof
By the Law of Total Variance over the binary indicator $Z \in \{A, B\}$ with $\mathbb{P}(Z = A) = w_A$, $\mathbb{P}(Z = B) = w_B$, and overall mean $\mu_v = w_A \mu_A + w_B \mu_B$:
$$\mathrm{Var}(R \mid v) - \mathbb{E}[\mathrm{Var}(R \mid Z)] = \mathrm{Var}(\mathbb{E}[R \mid Z]) = w_A (\mu_A - \mu_v)^2 + w_B (\mu_B - \mu_v)^2.$$
Substituting $\mu_A - \mu_v = w_B(\mu_A - \mu_B)$ and $\mu_B - \mu_v = -w_A(\mu_A - \mu_B)$ yields:
$$w_A w_B^2 (\mu_A - \mu_B)^2 + w_B w_A^2 (\mu_A - \mu_B)^2 = w_A w_B (w_B + w_A)(\mu_A - \mu_B)^2 = w_A w_B (\mu_A - \mu_B)^2. \quad \blacksquare$$

*Architectural Consequence:* During Sleep, whenever a branch exhibits high reward dispersion ($\Delta \mathrm{Var} > \tau_{\text{coh}}$) — even if its child count is $\le b_{\max}$ — splitting along the maximal-$\Delta \mathrm{Var}$ partition restores **hierarchical separability** ($\Delta_{\text{sep}} > 0$) for Theorem 4!

### Statement (Theorem 5.2 — Paired Counterfactual Credit Assignment & Empirical-Bernstein Gate)
Consider evaluating a candidate tree mutation $\mathcal{T} \to \mathcal{T}'$ on $n$ i.i.d. tasks $x_1, \dots, x_n \sim \mathcal{D}$ with paired rewards $(R_0(x_i), R_1(x_i)) \in [0, 1]^2$, paired differences $d_i := R_1(x_i) - R_0(x_i) \in [-1, 1]$, true causal gain $\tau := \mathbb{E}[d_i]$, sample mean $\bar{d}_n = \frac{1}{n}\sum_{i=1}^n d_i$, and unbiased sample variance $\hat{V}_n = \frac{1}{n-1}\sum_{i=1}^n (d_i - \bar{d}_n)^2$ ($n \ge 2$).

1. **Exact Variance Reduction vs. Unpaired Evaluation:**
   $$\mathrm{Var}(\bar{d}_n) = \frac{\mathrm{Var}(R_1) + \mathrm{Var}(R_0) - 2\,\mathrm{Cov}(R_1, R_0)}{n} = \mathrm{Var}(\hat{\tau}_{\text{unpaired}})\cdot (1 - \rho_{\text{eff}}),$$
   where $\rho_{\text{eff}} = \frac{2\,\mathrm{Cov}(R_1, R_0)}{\mathrm{Var}(R_1) + \mathrm{Var}(R_0)}$. Whenever shared task difficulty induces $\rho_{\text{eff}} > 0$, paired rollouts shrink sample variance by factor $(1 - \rho_{\text{eff}})^{-1}$.
2. **Empirical-Bernstein Paired Lower Confidence Bound:** By Maurer & Pontil (2009, Theorem 4) applied to the rescaled variables $Z_i = (d_i + 1)/2 \in [0, 1]$ (range width $B = 2$), for any $\alpha \in (0, 1)$, with probability at least $1 - \alpha$:
   $$\tau \;\ge\; \bar{d}_n \;-\; \sqrt{\frac{2 \hat{V}_n \ln(2/\alpha)}{n}} \;-\; \frac{7 \cdot 2 \ln(2/\alpha)}{3(n - 1)} \;=\; \bar{d}_n \;-\; \sqrt{\frac{2 \hat{V}_n \ln(2/\alpha)}{n}} \;-\; \frac{14 \ln(2/\alpha)}{3(n - 1)}.$$
   Whenever $\hat{V}_n \ll 1$ (typical on paired PLE rollouts where a leaf only perturbs a subset of tasks and leaves others unchanged), this Empirical-Bernstein LCB is **strictly tighter** than Hoeffding's worst-case range bound $\sqrt{\frac{2 \ln(1/\alpha)}{n}}$.

### Proof
Part 1 follows immediately from $\mathrm{Var}(R_1 - R_0) = \mathrm{Var}(R_1) + \mathrm{Var}(R_0) - 2\,\mathrm{Cov}(R_1, R_0)$ divided by $n$. For Part 2, define $Z_i = (d_i + 1)/2 \in [0, 1]$ with sample mean $\bar{Z}_n = (\bar{d}_n + 1)/2$, true mean $\mu_Z = (\tau + 1)/2$, and unbiased sample variance $V_Z = \hat{V}_n / 4$. Maurer & Pontil (2009, Theorem 4) establishes that with probability $\ge 1 - \alpha$:
$$\bar{Z}_n - \mu_Z \le \sqrt{\frac{2 V_Z \ln(2/\alpha)}{n}} + \frac{7 \ln(2/\alpha)}{3(n - 1)}.$$
Multiplying both sides by $2$ and substituting $2\sqrt{V_Z} = \sqrt{\hat{V}_n}$ yields $\tau \ge \bar{d}_n - \sqrt{\frac{2 \hat{V}_n \ln(2/\alpha)}{n}} - \frac{14 \ln(2/\alpha)}{3(n - 1)}$. $\blacksquare$

### Corollary 5.3 (Exact Finite-Sample Crossover $n_0^*(\alpha)$ Between Empirical-Bernstein and Hoeffding)
For paired differences $d_i$ of range width $B$ (e.g., $B = 2$ for $d_i \in [-1, 1]$), Hoeffding's one-sided radius is $r_{\text{H}} = B\sqrt{\frac{\ln(1/\alpha)}{2n}}$, whereas Maurer–Pontil's Empirical-Bernstein radius is $r_{\text{EB}} = \sqrt{\frac{2\hat{V}_n \ln(2/\alpha)}{n}} + \frac{7B\ln(2/\alpha)}{3(n-1)}$. Even in the best case ($\hat{V}_n = 0$), the range width $B$ cancels out:
$$r_{\text{EB}}(\hat{V}_n = 0) < r_{\text{H}} \iff \frac{n}{(n-1)^2} < \frac{9 \ln(1/\alpha)}{98 \ln^2(2/\alpha)} \implies n > n_0^*(\alpha) \approx 2 + \frac{98 \ln^2(2/\alpha)}{9 \ln(1/\alpha)}.$$
At $\alpha = 0.05$, $n_0^*(0.05) \approx 51.5$ ($n \ge 52$). **Practical consequence for PLE:** on the $n = 29$ public dev set ($29 < 52$), Hoeffding is strictly tighter than Maurer–Pontil Empirical-Bernstein (while still benefiting fully from paired variance reduction in point estimation), whereas for $n \ge 60$ (e.g., synthetic/multi-seed evaluation sweeps) Empirical-Bernstein dominates. Our Sleep gate therefore selects the regime-optimal bound deterministically by comparing $n$ against $n_0^*(\alpha)$ (no data snooping / no union-bound penalty).

---

## 3. Theorem 6 — Sleep-Phase Parametric Abstraction & Minimum Reuse Threshold $m^*$

### Setup
Across $m \ge 2$ distinct Wake episodes, the agent writes $m$ ad-hoc Python routines $p_1, \dots, p_m$ of average compressed bit-length $L > 0$. In the Sleep phase, a **Parameterized Abstraction** factors their shared AST body into one reusable leaf $f_{\text{abs}}$ of bit-length
$$L_{\text{abs}} = \alpha L + \gamma \qquad (\alpha \ge 1,\; \gamma \ge 0),$$
where $\alpha$ is parameterization overhead and $\gamma$ is the strict `LeafContract` schema metadata, plus $m$ lightweight call invocations of bit-length $L_{\text{call}} < L$ each.

### Statement (Theorem 6 — Exact Reuse & Generalization Thresholds)
1. **Strict Compression Threshold ($m^*$):** Net description-length savings $\Delta \mathrm{DL}(m) := m L - (L_{\text{abs}} + m L_{\text{call}})$ is strictly positive iff:
   $$m \;>\; m^* := \frac{\alpha L + \gamma}{L - L_{\text{call}}}.$$
2. **Certified Generalization Gain Under Imperfect Abstraction:** Suppose refactoring $\mathcal{T} \to \mathcal{T}'$ saves $\Delta \mathrm{DL} > 0$ bits while incurring empirical reward loss at most $\epsilon_{\text{abs}} := \hat{R}_n(\mathcal{T}) - \hat{R}_n(\mathcal{T}') \ge 0$. Under Theorem 3's generalized MDL penalty $\Psi_n(\mathcal{T}) = \sqrt{\frac{\beta\,\mathrm{DL}(\mathcal{T})\ln 2 + \ln(1/\delta)}{2n}}$, the Certified Generalization Score strictly improves ($G_n(\mathcal{T}') > G_n(\mathcal{T})$) iff $\epsilon_{\text{abs}} < \Psi_n(\mathcal{T})$ and:
   $$\Delta \mathrm{DL} \;>\; \frac{2n}{\beta \ln 2} \Big( 2\,\Psi_n(\mathcal{T})\,\epsilon_{\text{abs}} - \epsilon_{\text{abs}}^2 \Big).$$
   In particular, for lossless refactoring ($\epsilon_{\text{abs}} = 0$), **any** $m > m^*$ strictly improves the generalization bound!

### Proof
1. Setting $\Delta \mathrm{DL}(m) = m(L - L_{\text{call}}) - (\alpha L + \gamma) > 0$ and dividing by $L - L_{\text{call}} > 0$ gives $m > m^*$.
2. We require $G_n(\mathcal{T}') > G_n(\mathcal{T}) \iff \Psi_n(\mathcal{T}) - \Psi_n(\mathcal{T}') > \epsilon_{\text{abs}} \iff \Psi_n(\mathcal{T}') < \Psi_n(\mathcal{T}) - \epsilon_{\text{abs}}$. Because both sides are non-negative when $\epsilon_{\text{abs}} < \Psi_n(\mathcal{T})$, squaring both sides yields:
   $$\Psi_n(\mathcal{T})^2 - \frac{\beta \ln 2}{2n}\Delta \mathrm{DL} \;<\; \Psi_n(\mathcal{T})^2 - 2\Psi_n(\mathcal{T})\epsilon_{\text{abs}} + \epsilon_{\text{abs}}^2.$$
   Canceling $\Psi_n(\mathcal{T})^2$ and solving for $\Delta \mathrm{DL}$ gives the stated exact threshold. $\blacksquare$

---

## 4. Falsifiable Empirical Predictions for Iteration 1

| Prediction | Theorem | Experimental Test (`experiments/iteration_1_validation.py`) | Pass Criterion |
| :--- | :---: | :--- | :--- |
| **P4 (Exponential Regret Scaling)** | Thm 4 | Scale separable $b=3$ Skill Trees $N \in \{9, 27, 81, 243\}$ over $T = 3000$ rounds; compare Flat UCB1 vs. H-UCB. | H-UCB cumulative regret grows $O(\log N)$ while Flat UCB1 grows $\Theta(N)$; at $N=243$, H-UCB achieves $> 4\times$ lower regret AND $> 10\times$ fewer context tokens. |
| **P5 (Coherence Split + Paired Variance + Crossover)** | Thm 5 & Cor 5.3 | (a) Trigger $\Delta \mathrm{Var}$-split on an incoherent branch; (b) Compare paired vs. unpaired variance on $n = 29$ tasks ($\rho_{\text{eff}} \ge 0.7$); (c) Verify Corollary 5.3 crossover ($n=29$ vs. $n=100$). | (a) Splitting restores separability & lowers regret; (b) Paired variance shrinks by $> 3\times$ matching $(1-\rho_{\text{eff}})^{-1}$; (c) Empirical-Bernstein beats Hoeffding at $n=100 > n_0^*(0.05)=52$ with $\ge 95\%$ coverage. |
| **P6 (Parametric Abstraction Generalization)** | Thm 6 | Train/Held-out split ($20/20$ synthetic engineering tasks) comparing Baseline, Greedy Memorization, and MDL + $m^*$ Parameterized Sleep. | Parameterized AST normalizer unifies variable/constant-renamed helpers; MDL + $m^*$ Sleep beats Greedy Memorization on **held-out** tasks while keeping tree DL compact. |
