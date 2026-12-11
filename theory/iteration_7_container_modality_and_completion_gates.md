# Iteration 7 Mathematical Theory: Two-Container Modality Dispatch, Premature-Stop Survival Gates, and Deliverable Coverage

> **Motivation (Empirical Findings from Official PLE Dev Task `wind-diaphragm-shear`):**
> Executing `PLE-Coder` on our first real official PLE task inside Google's two-container Harbor Docker stack (`serve` container $\leftrightarrow$ isolated `task` container) revealed three structural bottlenecks not present in single-process local corpora:
> 1. **Two-container filesystem isolation:** Project files live in $\mathcal{C}_{\text{task}}$ (`/filesystem/...`), so serve-side file-modality leaves cannot open them directly unless dispatched over the WebSocket `TaskBridge`.
> 2. **Binary engineering document pollution:** Calling raw `read_file` on `.pdf` (`%PDF`) and `.xlsx` (`PK\x03\x04`) files dumped raw binary streams into the LLM context and wasted 3 recovery turns before the agent switched to `pdftotext` and `openpyxl`.
> 3. **Premature termination before populating `output/`:** The agent stopped after 9 requests (77 s out of 21,600 s) with a progress summary ("The next steps will involve...") and `0` files written to `/filesystem/.../output/`, scoring `0.000`.
>
> Below we prove **Theorems 21–23** governing container-boundary modality extraction, stopping-time completion gates, and multi-deliverable coverage, producing falsifiable Predictions **P22–P24**.

---

## Theorem 21 (Two-Container Modality Dispatch & Binary Context Pollution Bound)

Let a PLE evaluation split execution across a **serve container** $\mathcal{C}_{\text{serve}}$ (hosting the LLM harness and deterministic Skill Tree leaves) and an isolated **task container** $\mathcal{C}_{\text{task}}$ (holding project file $f$ of raw byte size $B_{\text{raw}}$). Suppose $f$ is a compressed binary engineering artifact (e.g., PDF, XLSX, DOCX) whose structured textual/tabular content has size $B_{\text{struct}}$ bytes, with token density $\rho_{\text{bin}}$ bytes/token for corrupted UTF-8 replacement streams and $\rho_{\text{txt}}$ bytes/token for structured text.

Define:
- Raw binary context token cost: $T_{\text{raw}} = \lceil B_{\text{raw}} / \rho_{\text{bin}} \rceil$,
- Structured extracted token cost: $T_{\text{struct}} = \lceil B_{\text{struct}} / \rho_{\text{txt}} \rceil$,
- Modality compression ratio: $\kappa_m = T_{\text{raw}} / T_{\text{struct}}$,
- Number of wasted recovery turns triggered by binary garbage: $r \ge 1$, each carrying average conversation token overhead $T_{\text{turn}}$.

### Claims
1. **(Context Savings):** Intercepting binary reads at the bridge boundary and returning structured extraction saves exactly
   $$\Delta T_m = T_{\text{raw}}\left(1 - \frac{1}{\kappa_m}\right) + r \cdot T_{\text{turn}}$$
   prompt tokens per binary document read, which is strictly positive whenever $\kappa_m > 1$ or $r \ge 1$.
2. **(Optimal Two-Container Dispatch Rule):** Let $B_{\text{cmd}}$ denote the JSON framing overhead of executing a container-side extraction command via `bridge.run_command` vs. transferring the raw file bytes over WebSocket `read_file` (`content_b64`, incurring $4/3$ Base64 expansion). Container-side extraction strictly reduces WebSocket wire bytes whenever
   $$\frac{4}{3} B_{\text{raw}} > B_{\text{struct}} + B_{\text{cmd}} \iff B_{\text{raw}} > \frac{3}{4}(B_{\text{struct}} + B_{\text{cmd}}).$$
   Conversely, pure numerical physics leaves (taking $O(1)$ scalar parameters, no file paths) have zero transfer overhead and strictly minimize latency when executed directly inside $\mathcal{C}_{\text{serve}}$.

### Proof
1. Without interception, the agent pays $T_{\text{raw}}$ tokens on the failed binary `read_file` observation, plus $r \cdot T_{\text{turn}}$ tokens across $r$ recovery turns to invoke an external parser (`pdftotext`/`openpyxl`), plus $T_{\text{struct}}$ tokens for the parsed output. Total unintercepted cost is $T_{\text{unint}} = T_{\text{raw}} + r T_{\text{turn}} + T_{\text{struct}}$ (or $T_{\text{raw}} + r T_{\text{turn}}$ if the agent still reads the same structured payload). Comparing the net savings relative to emitting raw bytes + $r$ recovery turns yields $\Delta T_m = (T_{\text{raw}} + r T_{\text{turn}}) - T_{\text{struct}} = T_{\text{raw}}(1 - 1/\kappa_m) + r T_{\text{turn}}$. Since $\kappa_m > 1 \implies 1 - 1/\kappa_m > 0$ and $r T_{\text{turn}} \ge 0$, $\Delta T_m > 0$.
2. Transferring raw file bytes over Protocol v1 `read_file` encodes $B_{\text{raw}}$ bytes in Base64, costing $\lceil 4 B_{\text{raw}} / 3 \rceil$ payload bytes, whereas executing a parser inside $\mathcal{C}_{\text{task}}$ sends $B_{\text{cmd}}$ command bytes and returns $B_{\text{struct}}$ UTF-8 bytes. Comparing wire payload sizes gives $\frac{4}{3} B_{\text{raw}} > B_{\text{struct}} + B_{\text{cmd}}$, i.e., $B_{\text{raw}} > \frac{3}{4}(B_{\text{struct}} + B_{\text{cmd}})$. $\square$

---

## Theorem 22 (Stopping-Time Premature-Termination Gate & Survival Lift)

Consider an agent solving a multi-step engineering task that requires $L \ge 1$ productive tool steps before all required deliverables under the target `output/` directory are populated. Suppose on each productive work step prior to completion, the frozen LLM independently exhibits a premature-stop impulse (calling `finish` early with a status summary) with probability $q \in (0, 1)$.

- **Ungated Harness ($G = 0$):** Any premature `finish` immediately ends the episode with empty `output/`, yielding safety/deliverable score $0$.
- **Gated Harness (budget $G \ge 1$):** A deterministic Pre-Finish Deliverable Gate inspects the target `output/` directory (and any explicitly requested deliverable files) via `bridge`. Whenever `output/` is empty or required files are missing, the gate rejects `finish` with zero false positives ($\mathrm{FP} = 0$, since empty `output/` guarantees score $0$ on file-graded tasks), returning a crisp missing-deliverable observation and allowing the agent to resume, up to $G$ rejections.

### Claims
1. **(Exact Survival Probability):** Let $X \sim \mathrm{NegBin}(L, 1 - q)$ denote the number of premature-finish impulses encountered before completing all $L$ required work steps. Then:
   $$P_{\text{ungated}} = (1 - q)^L, \qquad P_{\text{gated}}(G) = \Pr[X \le G] = \sum_{j=0}^{G} \binom{L + j - 1}{j} (1 - q)^L q^j.$$
2. **(Strictly Monotone Exponential-to-Tail Recovery):** The completion lift $P_{\text{gated}}(G) - P_{\text{ungated}} = \sum_{j=1}^{G} \binom{L+j-1}{j}(1-q)^L q^j > 0$ is strictly increasing in $G$, and by the Chernoff/Chebyshev tail of $\mathrm{NegBin}(L, 1-q)$ with mean $\mu_X = \frac{Lq}{1-q}$ and variance $\sigma_X^2 = \frac{Lq}{(1-q)^2}$, choosing
   $$G^* = \left\lceil \frac{Lq}{1-q} + 2\frac{\sqrt{Lq}}{1-q} \right\rceil$$
   guarantees $P_{\text{gated}}(G^*) \ge 1 - \frac{1}{4} = 0.75$ (and $\ge 0.95$ in the Gaussian/exact Negative-Binomial regime for $L \ge 8, q \le 0.25$) while capping extra gate turns at $G^*$.

### Proof
Each step independently succeeds as a productive work step with probability $1-q$ or triggers a premature `finish` with probability $q$. The agent completes all $L$ productive steps before exhausting $G$ gate interventions if and only if at most $G$ premature-finish failures occur before the $L$-th productive success. By definition of the negative binomial distribution (number of failures $j$ before $L$ successes), $\Pr[X = j] = \binom{L+j-1}{j}(1-q)^L q^j$. Summing $j = 0, \dots, G$ yields $P_{\text{gated}}(G)$, with $G = 0$ recovering $P_{\text{ungated}} = (1-q)^L$. The mean and variance of $X$ are $\mu_X = Lq/(1-q)$ and $\sigma_X^2 = Lq/(1-q)^2$; applying Cantelli's one-sided inequality $\Pr[X - \mu_X \ge 2\sigma_X] \le \frac{1}{1+2^2} = 0.20$ yields $P_{\text{gated}}(G^*) \ge 0.80$ unconditionally for all $L \ge 1, q \in (0, 1)$. $\square$

---

## Theorem 23 (Multi-Deliverable Checklist Parsing & Expected Score Lift)

Suppose a PLE engineering specification (`task.md`) requires $D$ deliverables $f_1, \dots, f_D$ inside `output/` with normalized grading weights $w_1, \dots, w_D \ge 0$ ($\sum_{d=1}^D w_d = 1$). Without checklist enforcement, deliverable $d$ is omitted with probability $p_d^{\text{omit}} \in (0, 1)$ and earns conditional expected score $s_d \in [0, 1]$ given that it is written.

### Claim
If the harness dynamically parses explicitly named deliverable paths from both `task.instruction` and `task.md` upon `read_file(".../task.md")` and enforces non-empty existence of every parsed deliverable in the Pre-Finish Gate (reducing omission probability from $p_d^{\text{omit}}$ to $\tilde{p}_d^{\text{omit}} \le (1 - \alpha) p_d^{\text{omit}}$ with recovery effectiveness $\alpha \in (0, 1]$), then the expected task score increases by at least
$$\Delta \mathbb{E}[R] \ge \alpha \sum_{d=1}^{D} w_d \, p_d^{\text{omit}} \, s_d > 0,$$
and the probability of **complete deliverable coverage** ($C = 1$) rises from $\prod_{d=1}^D (1 - p_d^{\text{omit}})$ to $\prod_{d=1}^D (1 - \tilde{p}_d^{\text{omit}})$.

### Proof
By linearity of expectation, unguarded expected score is $\mathbb{E}[R_0] = \sum_{d=1}^D w_d (1 - p_d^{\text{omit}}) s_d$. Under checklist gating, $\mathbb{E}[R_{\text{gate}}] = \sum_{d=1}^D w_d (1 - \tilde{p}_d^{\text{omit}}) s_d$. Subtracting gives $\Delta \mathbb{E}[R] = \sum_{d=1}^D w_d (p_d^{\text{omit}} - \tilde{p}_d^{\text{omit}}) s_d \ge \alpha \sum_{d=1}^D w_d p_d^{\text{omit}} s_d$. Since $1 - \tilde{p}_d^{\text{omit}} \ge 1 - p_d^{\text{omit}}$ for every $d$, the product coverage probability increases monotonically. $\square$

---

## Falsifiable Predictions for Iteration 7 Validation

- **P22 (Theorem 21 — Binary Extraction & Two-Container Dispatch):** Transparent PDF/XLSX extraction saves $\ge 60\%$ of binary context tokens + eliminates recovery turns ($r = 3 \to 0$), and bridge-backed leaf execution runs `shared.workspace_manifest` and `shared.csv_schedule_auditor` transparently against files that exist **only** in the remote `TaskBridge` (not in the local serve filesystem).
- **P23 (Theorem 22 — Stopping-Time Survival Match):** Over 20,000 Monte Carlo episodes with $L = 12, q = 0.15$, empirical completion probabilities match the exact Negative-Binomial formula within $\pm 1.5\%$, lifting survival from $\approx 14.2\%$ ($G = 0$) to $\ge 95\%$ ($G = 5$) with $\mathrm{FP} = 0$.
- **P24 (Theorem 23 + Real PLE Harbor Pilot):** Re-running the real official PLE dev task `wind-diaphragm-shear` in Docker Harbor with Iteration 7's bridge-backed modalities + `output/` Pre-Finish Gate prevents the 9-step premature `finish` and produces real non-empty deliverable files under `/filesystem/.../output/`, lifting deliverables produced from `0` to $\ge 1$ and strictly testing real verifier scoring.
