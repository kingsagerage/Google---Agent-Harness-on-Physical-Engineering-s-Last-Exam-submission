# Iteration 0 — Mathematical Theory of PLE-Coder (Wake–Sleep Hierarchical Skill Trees)

> **Methodology:** Every architectural decision in `ple_coder` must first be derived as a formal mathematical statement with an explicit proof and a **falsifiable empirical prediction**. Only after the theory predicts a measurable advantage do we implement and empirically test it.

---

## 1. Formal Problem Setup

### Definition 1.1 (Physical Engineering Task and Safety-Gated Reward)
Let $\mathcal{D}$ be an unknown distribution over physical engineering tasks $x = (I_x, W_x, S_x, U_x)$, where:
- $I_x$ is the natural-language specification (prompt),
- $W_x$ is the initial project workspace (files, CAD/BIM drawings, PDFs, codes, spreadsheets),
- $S_x: \mathcal{Y} \to \{0, 1\}$ is the **hard safety and code-compliance gate** ($S_x(y) = 1$ iff deliverable $y$ satisfies *every* mandatory physical and code constraint),
- $U_x: \mathcal{Y} \to [0, 1]$ is the **economic and rubric utility** of deliverable $y$.

Matching PLE's exact scoring specification, the task reward for a trajectory $\tau$ producing deliverable $y(\tau)$ is **safety-gated**:
$$R(\tau; x) = S_x\big(y(\tau)\big) \cdot U_x\big(y(\tau)\big) \in [0, 1].$$

### Definition 1.2 (Hierarchical Skill Tree)
A **Skill Tree** is a rooted, ordered tree $\mathcal{T} = (V, E, r, \mathcal{L}, \sigma, f, u)$ where:
- $V$ is a finite set of nodes with root (trunk) $r \in V$ and leaf set $\mathcal{L} \subset V$,
- Internal nodes $v \in V \setminus \mathcal{L}$ represent **skill abstractions** (disciplines, engineering phases, workflow families), each storing a concise routing summary $\sigma(v)$ of token length $c_{\text{int}}(v) = |\sigma(v)|$,
- Leaves $\ell \in \mathcal{L}$ represent **typed, deterministic executable code modules** $f_\ell: \mathcal{A}_\ell \to \mathcal{O}_\ell$ accompanied by a schema/contract specification $\sigma(\ell)$ of token length $c_{\text{leaf}}(\ell) = |\sigma(\ell)|$ and a unit test suite $T_\ell$,
- $u: V \to \mathbb{R}$ maps each node to an empirical utility / routing priority estimate updated during offline evolution.

Let $N = |\mathcal{L}|$ be the number of leaves, $D = \max_{\ell \in \mathcal{L}} \operatorname{depth}(\ell)$ be the tree depth, and $b = \max_{v \in V \setminus \mathcal{L}} |\operatorname{children}(v)|$ be the maximum branching factor.

### Definition 1.3 (Frozen-Weight Structural RL / Wake–Sleep Objective)
Under PLE competition rules, the underlying foundation model parameters $\phi$ are **frozen** (no weight updates on the dev set). Therefore, the harness policy is parameterized solely by the Skill Tree $\mathcal{T}$:
$$\pi_{\mathcal{T}}(\tau \mid x) = \pi_\phi\big(\tau \mid x,\, \mathrm{Nav}(\mathcal{T})\big),$$
where $\mathrm{Nav}(\mathcal{T})$ exposes progressive-disclosure tree-traversal tools (`tree_inspect`, `leaf_run`) rather than injecting all $N$ leaves into context.

Given a finite development corpus $\mathcal{X} = \{x_1, \dots, x_n\} \sim \mathcal{D}^n$ (for PLE, $n = 29$), define the **Wake–Sleep Structural Objective**:
$$\mathcal{J}_{\text{WS}}(\mathcal{T}) = \underbrace{\frac{1}{n} \sum_{i=1}^{n} \mathbb{E}_{\tau \sim \pi_{\mathcal{T}}(\cdot \mid x_i)} \big[ R(\tau; x_i) \big]}_{\text{Empirical Reward } \hat{R}_n(\mathcal{T})} - \lambda_{\text{ctx}}\, \hat{C}_n(\mathcal{T}) - \lambda_{\text{MDL}}\, \mathrm{DL}(\mathcal{T}),$$
where:
- $\hat{C}_n(\mathcal{T})$ is the mean prompt-context token overhead incurred by traversing $\mathcal{T}$,
- $\mathrm{DL}(\mathcal{T}) > 0$ is the **prefix-free description length (in bits)** of the entire tree $\mathcal{T}$ (structure + node summaries + leaf source code).

---

## 2. Theorem 1 — Sublinear Context Scaling, Optimal Branching Factor, and Routing Dominance

### Statement (Theorem 1)
Consider a Skill Tree $\mathcal{T}$ with $N = |\mathcal{L}| \ge 2$ leaves, uniform branching factor $b \ge 2$, depth $D = \lceil \log_b N \rceil$, root summary cost $c_0$, uniform internal summary cost $c_{\text{int}}$, and leaf specification cost $c_{\text{leaf}}$.

1. **Sublinear Context Bound:** To locate and load $k \ge 1$ target leaves via top-down traversal, the maximum prompt context tokens loaded is:
   $$C_{\text{tree}}(N, b, k) \le c_0 + k \cdot b \cdot \Big((D - 1)c_{\text{int}} + c_{\text{leaf}}\Big) = O\!\big(k\, b \log_b N\big),$$
   compared to $C_{\text{flat}}(N) = N \cdot c_{\text{leaf}} = \Theta(N)$ for flat library injection.
2. **Optimal Branching Factor:** For uniform per-node summary cost ($c_{\text{int}} = c_{\text{leaf}} = c$), the worst-case single-leaf traversal cost $g(b) = c \cdot b \log_b N = c \ln N \cdot \frac{b}{\ln b}$ is strictly convex on $(1, \infty)$ and uniquely minimized at:
   $$b^* = e \approx 2.71828.$$
   Over integers $b \in \mathbb{Z}_{\ge 2}$, the minimum is uniquely achieved at $b = 3$ (with $b = 4$ within $5.6\%$ of $b = 3$ and $b = 2$ within $5.6\%$ of $b = 3$).
3. **Exact Dominance Condition over Flat Libraries:** Let $p_{\text{succ}}(C) \in (0, 1]$ denote the frozen LLM's conditional success probability when given prompt context overhead $C$ (monotone non-increasing in $C$), and let $p_{\text{hop}}(b) = 1 - \varepsilon_{\text{hop}}(b)$ be the probability of selecting the right child among $b$ siblings at each internal level. For a task requiring a single leaf, top-down tree navigation strictly outperforms flat injection in expected success iff:
   $$p_{\text{hop}}(b)^{D} \cdot p_{\text{succ}}\big(C_{\text{tree}}\big) > p_{\text{succ}}\big(N c_{\text{leaf}}\big),$$
   equivalently, the per-hop routing error must satisfy:
   $$\varepsilon_{\text{hop}}(b) < 1 - \left(\frac{p_{\text{succ}}(N c_{\text{leaf}})}{p_{\text{succ}}(C_{\text{tree}})}\right)^{1/D}.$$

### Proof
1. At depth $0$, the agent reads the trunk ($c_0$ tokens). For each of the $k$ target leaves, descending from root to leaf requires inspecting the children of $D - 1$ internal nodes (each revealing at most $b$ child summaries of size $c_{\text{int}}$) and at the final internal parent inspecting at most $b$ leaf contracts of size $c_{\text{leaf}}$. Summing over at most $k$ paths (ignoring shared prefixes, which only reduces tokens) yields
   $$C_{\text{tree}}(N, b, k) \le c_0 + k \cdot b \cdot \big((D - 1)c_{\text{int}} + c_{\text{leaf}}\big).$$
   Substituting $D = \lceil \log_b N \rceil$ gives $O(k b \log_b N)$.
2. For $c_{\text{int}} = c_{\text{leaf}} = c$, ignoring the ceiling rounding, $g(b) = c \ln N \cdot h(b)$ where $h(b) = b / \ln b$ for $b > 1$. Differentiating:
   $$h'(b) = \frac{\ln b - 1}{(\ln b)^2}, \qquad h''(b) = \frac{2 - \ln b}{b (\ln b)^3}.$$
   Setting $h'(b) = 0$ gives the unique critical point $b^* = e$. Since $h'(b) < 0$ for $1 < b < e$ and $h'(b) > 0$ for $b > e$, $b^* = e$ is the unique global minimum on $(1, \infty)$. Evaluating integers: $h(2) = 2/\ln 2 \approx 2.8854$, $h(3) = 3/\ln 3 \approx 2.7307$, $h(4) = 4/\ln 4 \approx 2.8854$, $h(5) = 5/\ln 5 \approx 3.1067$. Thus $b = 3$ is the unique integer optimum, with $b \in \{3, 4\}$ forming the tight near-optimal plateau.
3. Under conditional independence of level-wise routing errors along the $D$ internal hops, the probability of reaching the target leaf is $p_{\text{hop}}(b)^D$. Conditioned on reaching it with context load $C_{\text{tree}}$, success occurs with probability $p_{\text{succ}}(C_{\text{tree}})$. Comparing $p_{\text{hop}}(b)^D p_{\text{succ}}(C_{\text{tree}}) > p_{\text{succ}}(N c_{\text{leaf}})$ and solving for $\varepsilon_{\text{hop}}(b) = 1 - p_{\text{hop}}(b)$ gives the stated threshold directly. $\blacksquare$

### Architectural Consequence & Falsifiable Prediction (P1)
- **Design rule:** Enforce **Tree Shaping** in the Sleep phase with target branching factor $b \in [3, 5]$; whenever a branch exceeds $b_{\max} = 5$ children, automatically cluster and introduce an intermediate abstraction node.
- **Prediction P1:** On a synthetic routing benchmark scaling $N \in \{5, 15, 45, 135\}$ leaves, a $b=3$ tree will exhibit logarithmic token growth and maintain higher routing precision than a flat skill list once $N \ge 15$, provided per-hop routing accuracy exceeds $95\%$.

---

## 3. Theorem 2 — Safety-Gate Multiplicative Leverage & Harm Threshold of Deterministic Leaves

### Statement (Theorem 2)
Suppose an engineering task requires $M \ge 1$ independent hard safety checks to pass for $S_x(y) = 1$.
- Under the **baseline LLM** (no leaves), each check $j \in \{1, \dots, M\}$ fails with probability $\delta_j \in (0, 1)$, so baseline gate passage is $P_{\text{base}} = \prod_{j=1}^M (1 - \delta_j)$.
- Suppose a verified deterministic code leaf $\ell_j$ replaces check $j$:
  - With probability $q_j$, the agent routes to $\ell_j$ correctly and passes valid arguments, achieving failure probability $\delta_j^{\text{leaf}} \ll \delta_j$ (arising only from upstream parameter extraction, as deterministic execution has $0$ calculation error).
  - With probability $1 - q_j - \eta_j$, the agent falls back to baseline LLM execution (failure probability $\delta_j$).
  - With probability $\eta_j$, the agent **misroutes** or misapplies the leaf (introducing skill-induced failure probability $\delta_j^{\text{mis}} \in [0, 1]$, capturing the failure mode of *Agent Skills Can Be Harmful*, arXiv:2608.11888).

Then:
1. **Exact Single-Check Harm/Benefit Criterion:** Check $j$'s pass probability strictly improves iff
   $$q_j (\delta_j - \delta_j^{\text{leaf}}) \;>\; \eta_j (\delta_j^{\text{mis}} - \delta_j).$$
   In particular, when $\eta_j = 0$ (contract-validated refusal on schema mismatch so misrouting safely falls back), any leaf with $\delta_j^{\text{leaf}} < \delta_j$ and $q_j > 0$ is **strictly non-harmful**.
2. **Exponential Safety-Gate Leverage:** When $K \le M$ homogeneous checks ($\delta_j = \delta$, $\delta_j^{\text{leaf}} = \delta_{\text{leaf}}$, $q_j = q$, $\eta_j = 0$) are covered by verified leaves, the expected PLE reward ratio (holding economic utility $U_x$ constant conditional on $S_x = 1$) satisfies:
   $$\frac{\mathbb{E}[R \mid K \text{ leaves}]}{\mathbb{E}[R \mid \text{baseline}]} = \left(1 + \frac{q(\delta - \delta_{\text{leaf}})}{1 - \delta}\right)^K \;\ge\; \exp\!\left( \frac{K\, q (\delta - \delta_{\text{leaf}})}{1 - \delta + q(\delta - \delta_{\text{leaf}})} \right).$$

### Proof
1. The failure probability of check $j$ with leaf $\ell_j$ is
   $$\delta_j' = q_j \delta_j^{\text{leaf}} + (1 - q_j - \eta_j)\delta_j + \eta_j \delta_j^{\text{mis}} = \delta_j - q_j(\delta_j - \delta_j^{\text{leaf}}) + \eta_j(\delta_j^{\text{mis}} - \delta_j).$$
   Hence $\delta_j' < \delta_j \iff q_j(\delta_j - \delta_j^{\text{leaf}}) > \eta_j(\delta_j^{\text{mis}} - \delta_j)$.
2. By definition of safety-gated reward $R = S_x \cdot U_x$, holding $\mathbb{E}[U_x \mid S_x = 1]$ fixed, the expected reward ratio equals the safety-gate pass ratio:
   $$\frac{P_{\text{tree}}}{P_{\text{base}}} = \left(\frac{1 - \delta'}{1 - \delta}\right)^K = \left(\frac{1 - \delta + q(\delta - \delta_{\text{leaf}})}{1 - \delta}\right)^K = \left(1 + \frac{q(\delta - \delta_{\text{leaf}})}{1 - \delta}\right)^K.$$
   Using the elementary inequality $1 + z \ge \exp\!\left(\frac{z}{1 + z}\right)$ for all $z > -1$ with $z = \frac{q(\delta - \delta_{\text{leaf}})}{1 - \delta} \ge 0$ yields the stated exponential lower bound. $\blacksquare$

### Architectural Consequence & Falsifiable Prediction (P2)
- **Design rule 1 (Strict Schema Guard):** Every code leaf MUST enforce strict input validation (types, physical units, domain bounds) and return a structured `ContractError` on mismatch rather than silently emitting garbage—driving $\eta_j \to 0$ so leaves cannot cause silent skill-induced failures!
- **Design rule 2 (Priority Ordering):** In Iteration 1+, prioritize discovering leaves for deterministic multi-step safety calculations and physical unit checks (highest $K \cdot \delta$), because reward leverage is **exponential in $K$**.
- **Prediction P2:** On a multi-constraint engineering check benchmark ($M = 6$, baseline per-check error $\delta = 0.15$), offloading $K=4$ checks to contract-validated Python leaves ($q = 0.90, \delta_{\text{leaf}} = 0.02, \eta = 0$) raises end-to-end safety-gate passage from $(0.85)^6 \approx 37.7\%$ to $(0.967)^4 (0.85)^2 \approx 63.2\%$ (an exact $1.675\times$ reward multiplier).

---

## 4. Theorem 3 — Finite-Sample Generalization Bound & Sleep-Phase MDL Acceptance Criterion

Because PLE provides only **$n = 29$ public dev tasks** to generalize to **$56$ hidden test tasks**, naive tree growth will memorize dev quirks. We derive an exact, distribution-free generalization bound that governs the Sleep phase.

### Statement (Theorem 3 — Occam / MDL Skill-Tree Generalization Bound)
Let $\mathfrak{T}$ be the countable set of all valid Skill Trees, encoded by a prefix-free code of bit-length $\mathrm{DL}(\mathcal{T})$ (so Kraft's inequality holds: $\sum_{\mathcal{T} \in \mathfrak{T}} 2^{-\mathrm{DL}(\mathcal{T})} \le 1$). Suppose $\mathcal{X} = \{x_1, \dots, x_n\} \stackrel{\text{i.i.d.}}{\sim} \mathcal{D}$ and $R(\pi_{\mathcal{T}}; x) \in [0, 1]$.

1. **Simultaneous Generalization Lower Bound:** For any confidence level $\delta \in (0, 1)$, with probability at least $1 - \delta$ simultaneously over *all* $\mathcal{T} \in \mathfrak{T}$:
   $$\mathbb{E}_{x \sim \mathcal{D}}[R(\pi_{\mathcal{T}}; x)] \;\ge\; \hat{R}_n(\mathcal{T}) \;-\; \underbrace{\sqrt{\frac{\mathrm{DL}(\mathcal{T}) \ln 2 + \ln(1/\delta)}{2n}}}_{\Psi_n(\mathcal{T}; \delta)}.$$
2. **Sleep-Phase Monotonicity & Abstraction Acceptance Rule:** Let a Sleep-phase proposal transform $\mathcal{T} \to \mathcal{T}'$ (by adding a leaf, refactoring $m$ leaves into a shared parent abstraction, or pruning a leaf). Define the **Certified Generalization Score**:
   $$G_n(\mathcal{T}; \delta) = \hat{R}_n(\mathcal{T}) - \Psi_n(\mathcal{T}; \delta).$$
   - **Growth move** ($\mathrm{DL}(\mathcal{T}') = \mathrm{DL}(\mathcal{T}) + \Delta L$, $\Delta L > 0$): Strictly improves the generalization bound iff
     $$\hat{R}_n(\mathcal{T}') - \hat{R}_n(\mathcal{T}) \;>\; \Psi_n(\mathcal{T}'; \delta) - \Psi_n(\mathcal{T}; \delta).$$
   - **Abstraction / Compression move** ($\mathrm{DL}(\mathcal{T}') = \mathrm{DL}(\mathcal{T}) - \Delta L$, $\Delta L > 0$, e.g., factoring $m \ge 2$ similar scripts into one shared parameterized leaf): Strictly improves the generalization bound even if empirical dev reward is merely preserved (or drops by at most $\epsilon < \Psi_n(\mathcal{T}; \delta) - \Psi_n(\mathcal{T}'; \delta)$)!

### Proof
Fix any tree $\mathcal{T} \in \mathfrak{T}$. Since $R_i = R(\pi_{\mathcal{T}}; x_i) \in [0, 1]$ are i.i.d. random variables with mean $\mu(\mathcal{T}) = \mathbb{E}[R(\pi_{\mathcal{T}}; x)]$, Hoeffding's inequality gives, for any $\varepsilon_{\mathcal{T}} > 0$:
$$\mathbb{P}\Big(\hat{R}_n(\mathcal{T}) - \mu(\mathcal{T}) > \varepsilon_{\mathcal{T}}\Big) \le \exp\!\big(-2 n \varepsilon_{\mathcal{T}}^2\big).$$
Set $\delta_{\mathcal{T}} = \delta \cdot 2^{-\mathrm{DL}(\mathcal{T})}$ and solve $\exp(-2 n \varepsilon_{\mathcal{T}}^2) = \delta_{\mathcal{T}}$:
$$\varepsilon_{\mathcal{T}} = \sqrt{\frac{\ln(1/\delta_{\mathcal{T}})}{2n}} = \sqrt{\frac{\mathrm{DL}(\mathcal{T}) \ln 2 + \ln(1/\delta)}{2n}} = \Psi_n(\mathcal{T}; \delta).$$
Applying the union bound over all $\mathcal{T} \in \mathfrak{T}$ and Kraft's inequality for prefix-free codes:
$$\mathbb{P}\Big(\exists \mathcal{T} \in \mathfrak{T}: \hat{R}_n(\mathcal{T}) - \mu(\mathcal{T}) > \Psi_n(\mathcal{T}; \delta)\Big) \le \sum_{\mathcal{T} \in \mathfrak{T}} \delta \cdot 2^{-\mathrm{DL}(\mathcal{T})} \le \delta.$$
Hence $\mu(\mathcal{T}) \ge \hat{R}_n(\mathcal{T}) - \Psi_n(\mathcal{T}; \delta) = G_n(\mathcal{T}; \delta)$ holds uniformly with probability $\ge 1 - \delta$. Part 2 follows immediately by comparing $G_n(\mathcal{T}'; \delta) > G_n(\mathcal{T}; \delta)$. $\blacksquare$

### Corollary 3.1 (Effective Description Length via Structural Prefix Coding)
If $\mathrm{DL}(\mathcal{T})$ is computed in raw source bytes, $\Psi_n$ is conservative for $n = 29$. In practice, we encode $\mathcal{T}$ relative to a fixed base language model / Python stdlib prior (using compressed AST/zlib bit-length scaled by an effective complexity temperature $\beta \in (0, 1]$, i.e., **Generalized MDL / Gibbs-Bayes penalty**), AND pair it with **Paired Differential Ablation**:
For a single candidate leaf $\ell$ evaluated on $n$ paired tasks with reward differences $d_i = R(\mathcal{T} \cup \{\ell\}; x_i) - R(\mathcal{T}; x_i) \in [-1, 1]$, we accept $\ell$ only if both:
1. **No catastrophic regressions:** $\min_i d_i \ge -\tau_{\text{reg}}$ (safety-gate protection), and
2. **Positive paired lower confidence bound (Hoeffding / Bernstein):**
   $$\bar{d} - \sqrt{\frac{2 \ln(1/\alpha)}{n}} > \lambda_{\text{MDL}} \cdot \Delta \mathrm{DL}(\ell)$$
   (or in small-$n$ development mode, a calibrated effective complexity margin $\Delta \Psi_{\text{eff}}(\ell)$ tracked alongside exact $G_n$).

### Architectural Consequence & Falsifiable Prediction (P3)
- **Design rule:** The Sleep engine (`ple_coder/sleep/sleep_engine.py`) implements `CertifiedGeneralizationScore` directly from Theorem 3 (`ple_coder/sleep/theory_metrics.py`). Every candidate tree mutation (Add Leaf, Abstract/Merge Leaves, Prune Leaf, Re-shape Branch) is scored by $\Delta G_n$ and paired ablation before committing.
- **Prediction P3:** On a train/held-out split of synthetic engineering tasks (e.g., 20 train / 20 held-out), MDL-gated Sleep evolution will outperform unconstrained greedy leaf addition on the **held-out** split by pruning task-overfit leaves and favoring shared abstractions.

---

## 5. Summary of Theory-to-Code Mapping (Iteration 0)

| Mathematical Result | Implementation Module | Empirical Validation Target |
| :--- | :--- | :--- |
| **Theorem 1** ($b^* = e \Rightarrow b \in [3, 5]$, $O(kb\log_b N)$ context) | `ple_coder/tree/router.py`, `ple_coder/sleep/sleep_engine.py` | Unit tests verifying $b^* = 3$ optimality + routing token scaling benchmark |
| **Theorem 2** (Safety-gate exponential leverage + $\eta_j \to 0$ schema guard) | `ple_coder/tree/schema.py`, `ple_coder/leaves/*` | Unit tests verifying strict `ContractError` refusal + multiplicative pass-rate simulation |
| **Theorem 3** (Uniform MDL bound $G_n$ + paired ablation gate) | `ple_coder/sleep/theory_metrics.py`, `ple_coder/sleep/sleep_engine.py` | Unit tests verifying bound monotonicity, compression acceptance, and anti-overfitting pruning |
