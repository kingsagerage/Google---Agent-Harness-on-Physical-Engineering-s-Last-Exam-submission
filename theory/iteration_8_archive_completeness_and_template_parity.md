# Iteration 8 Mathematical Theory: Archive Packaging Bottlenecks, Template-Parity Completeness, and Anti-Deferral Gates

> **Motivation (Empirical Findings from Iteration 7 Real PLE Harbor Run on `wind-diaphragm-shear`):**
> Iteration 7 eliminated binary PDF context pollution (`3` wasted turns $\to 0$) and produced real files in `output/` (`0` $\to 2$ files), yet still scored `0.000` (`empty: 0 file(s)`) for three concrete, general reasons observable across PLE tasks:
> 1. **Packaging-Gate Collapse:** Many PLE `checks` tasks declare an archive or script entrypoint (`.../output/submission.zip` or `.../output/solution.py`) as their graded deliverable. Omitting `.zip`/`.py` from deliverable extraction let the agent exit without creating `submission.zip`, collapsing graded score to `0.0`.
> 2. **Template-Parity Violation:** The workspace provided 3 templates (`lateral_schedule_template.xlsx`, `constraint_register_template.xlsx`, `diaphragm_plan_template.dxf`), yet the agent exited after partially editing only 1 of 9 sheets of 1 template.
> 3. **Self-Admitted Deferral on `finish`:** The agent explicitly wrote *"Further iterations will refine the structural analysis and populate the remaining deliverables"* while still having 70 of 80 steps and 21,574 of 21,600 seconds remaining.
>
> Below we prove **Theorems 24–26** establishing the exact leverage of Packaging Gates, Template-Parity Auditing, and Anti-Deferral Stopping Rules, yielding Predictions **P25–P27**.

---

## Theorem 24 (Packaging-Gate Bottleneck & Zero-Reward Collapse)

Consider a physical engineering task whose grader evaluates a declared deliverable archive or entrypoint $Z$ (e.g., `output/submission.zip` or `output/solution.py`) containing $K$ internal artifacts $\{a_1, \dots, a_K\}$ with grading weights $w_1, \dots, w_K \ge 0$ ($\sum_{k=1}^K w_k = 1$) and conditional qualities $q_k \in [0, 1]$. Let $I_Z \in \{0, 1\}$ indicate that $Z$ exists on disk, passes structural validity (e.g., `zipfile.testzip() is None`), and is non-empty. Then the graded reward obeys the multiplicative packaging bottleneck:
$$R_{\text{graded}} = I_Z \cdot \sum_{k=1}^{K} w_k \, \mathbb{I}[a_k \in Z] \, q_k.$$

### Claims
1. **(Zero-Reward Collapse):** Whenever $I_Z = 0$, $R_{\text{graded}} = 0$ identically regardless of the internal quality $\bar{Q} = \sum_{k=1}^K w_k q_k \in [0, 1]$.
2. **(Exact Expected Lift of a Deterministic Packaging Gate):** Let $p_{\text{pkg}} = \Pr[I_Z = 0]$ be the ungated probability that the agent forgets or corrupts $Z$, and let a deterministic Pre-Finish Packaging Gate reduce packaging omission to $(1 - \alpha_{\text{pkg}}) p_{\text{pkg}}$ with zero false positives ($\mathrm{FP} = 0$, because $I_Z = 0 \implies R_{\text{graded}} = 0$ deterministically). Assuming independence between packaging omission and internal quality $\bar{Q}$, the expected reward lift is:
   $$\Delta \mathbb{E}[R_{\text{graded}}] = \alpha_{\text{pkg}} \, p_{\text{pkg}} \, \bar{Q} > 0,$$
   and the relative score multiplier is $\frac{1 - (1 - \alpha_{\text{pkg}}) p_{\text{pkg}}}{1 - p_{\text{pkg}}} > 1$.

### Proof
Without the gate, $\mathbb{E}[R_0] = (1 - p_{\text{pkg}})\bar{Q}$. With the gate, $\mathbb{E}[R_{\text{gate}}] = (1 - (1 - \alpha_{\text{pkg}})p_{\text{pkg}})\bar{Q}$. Taking the difference yields $\Delta \mathbb{E}[R_{\text{graded}}] = \alpha_{\text{pkg}} p_{\text{pkg}} \bar{Q}$, and dividing yields the multiplier. Because checking `exists(Z) and valid_zip(Z)` only rejects states with $I_Z = 0$ (which have deterministic graded reward $0$), no passing submission can ever be rejected ($\mathrm{FP} = 0$). $\square$

---

## Theorem 25 (Template-Parity Completeness & Unachieved-Score Lower Bound)

Let a project workspace contain $M \ge 1$ engineering templates $\mathcal{T}_{\text{tpl}} = \{t_1, \dots, t_M\}$ in `templates/` (each mapping deterministically to a deliverable artifact $a_i$ by stripping `_template`), where workbook template $t_i$ contains $S_i \ge 1$ data sheets and carries grading weight $w_i \ge 0$ ($\sum_{i=1}^M w_i = W_{\text{tpl}} \le 1$). Let $\rho_{\text{sheet}}(a_i) \in [0, 1]$ denote the fraction of sheets of $a_i$ populated with non-header data (taking $\rho_{\text{sheet}}(a_i) = 1$ for non-workbook files that exist and are non-empty).

### Claims
1. **(Unachieved-Score Lower Bound):** If an unpopulated sheet earns $0$ credit on its corresponding check items, the unachieved score gap satisfies:
   $$1 - R \ge \sum_{i=1}^{M} w_i \big(1 - \mathbb{I}[\text{present}(a_i)] \cdot \rho_{\text{sheet}}(a_i)\big).$$
2. **(Monotonic Gap Reduction Under Template-Parity Gating):** Checking template parity before accepting `finish` (reporting missing template counterparts and blank workbook sheets) forces the agent to increase $\sum_{i=1}^M w_i \mathbb{I}[\text{present}(a_i)] \rho_{\text{sheet}}(a_i)$ monotonically from $\rho_0$ to $\rho_1 \ge \rho_0$, shrinking the guaranteed score ceiling deficit by at least $\sum_{i=1}^M w_i (\mathbb{I}_1 \rho_{1,i} - \mathbb{I}_0 \rho_{0,i})$.

### Proof
Each template $t_i$ accounts for weight $w_i$, and the credit attainable from $a_i$ is at most $w_i \mathbb{I}[\text{present}(a_i)] \rho_{\text{sheet}}(a_i)$ since missing files and unpopulated sheets contribute zero credit. Summing over $i = 1, \dots, M$ and noting the remaining non-template weight $1 - W_{\text{tpl}}$ contributes at most $1 - W_{\text{tpl}}$ yields $R \le (1 - W_{\text{tpl}}) + \sum_{i=1}^M w_i \mathbb{I}[\text{present}(a_i)] \rho_{\text{sheet}}(a_i)$, hence $1 - R \ge \sum_{i=1}^M w_i (1 - \mathbb{I}[\text{present}(a_i)] \rho_{\text{sheet}}(a_i))$. $\square$

---

## Theorem 26 (Anti-Deferral Language Gate & Expected Utility Gain)

Let an agent issue `finish(summary)` at step $t$ with remaining step budget $T_{\max} - t \ge \Delta_{\min}$, and let $D(\text{summary}) \in \{0, 1\}$ be a deterministic detector for explicit self-admitted deferral phrases (*"further iterations will"*, *"next steps will"*, *"remaining deliverables"*, *"to be completed"*, *"not yet implemented"*). Let $\delta_{\text{def}} = \Pr[\text{complete} \mid D = 1]$ and $p_{\text{res}} = \Pr[\text{complete} \mid \text{blocked \& resumed}]$.

### Claim
Whenever $p_{\text{res}} > \delta_{\text{def}}$ and $T_{\max} - t \ge \Delta_{\min}$, rejecting `finish` when $D(\text{summary}) = 1$ strictly increases expected episode reward by
$$\Delta \mathbb{E}[R \mid D = 1] = (p_{\text{res}} - \delta_{\text{def}}) \cdot \mathbb{E}[R \mid \text{complete}] > 0,$$
while incurring at most $1$ extra turn on any false positive ($\delta_{\text{def}}$ fraction of cases).

### Proof
Conditioned on $D(\text{summary}) = 1$, accepting `finish` immediately yields expected reward $\delta_{\text{def}} \mathbb{E}[R \mid \text{complete}]$. Blocking `finish` with a factual instruction to execute all remaining work before finishing yields expected reward $p_{\text{res}} \mathbb{E}[R \mid \text{complete}]$ (assuming negligible degradation on already-complete artifacts, which remain on disk). Subtracting yields $(p_{\text{res}} - \delta_{\text{def}})\mathbb{E}[R \mid \text{complete}] > 0$. $\square$

---

## Falsifiable Predictions for Iteration 8 Validation

- **P25 (Theorem 24 — Packaging-Gate Collapse & Lift):** On tasks requiring `output/submission.zip`, our broadened extractor captures `.zip` and `.py` deliverables from real PLE instructions, verifies `zipfile.testzip() is None` inside the task container, and lifts simulated expected score by $\Delta \mathbb{E}[R] = \alpha_{\text{pkg}} p_{\text{pkg}} \bar{Q}$ (matching exact theory within $\pm 0.01$ over 10,000 Monte Carlo trials).
- **P26 (Theorem 25 — Template-Parity & Sheet Audit):** Given a workspace with `templates/` (`lateral_schedule_template.xlsx`, `constraint_register_template.xlsx`, `diaphragm_plan_template.dxf`), the Pre-Finish Gate detects missing template counterparts AND unpopulated workbook sheets, blocking partial completion until all counterparts are packaged into `output/submission.zip`.
- **P27 (Theorem 26 + Real PLE Harbor Validation):** Re-running the real official PLE dev task `wind-diaphragm-shear` in Docker Harbor produces a valid, non-empty `/filesystem/.../output/submission.zip` that is **actually exported** by Harbor (`0` exported files in Iter 6 & 7 $\to \ge 1$ valid `submission.zip` exported in Iter 8!) and achieves a measurable non-trivial verifier evaluation!
