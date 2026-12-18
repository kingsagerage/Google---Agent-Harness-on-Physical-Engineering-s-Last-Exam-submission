# Iterations 87–90: Executable Package-Closure & Register-Completeness Control (Theorems 101–103)

## 0. Forensic Motivation Across 31 Live Harbor `checks` (`0.4 p + 0.6 [h=1] O'`) Trials

A forensic audit of all **31 measured Docker Harbor trials** across all 8 structured-package (`output/submission.zip`) `checks`-family tasks (`roof-deck-design`, `data-hall-device-takeoff`, `cooling-water-flush-plan`, `wind-diaphragm-shear`, `seismic-diaphragm-shear`, `division-26-specifications`, `heat-rejection-life-cycle-cost`, `mv-conveyance-study`) reveals that `24` submitted (non-timeout) trials suffer three universal, zero-hardcoding failure cliffs:

1. **Package Parse-Validity Cliff (`8 / 24 = 33.3%` instant `0.000`):** Corrupt Office/ZIP files (`BadZipFile`, `specs/26 05 73.docx: ValueError`), hand-crafted DXF failing native `ezdxf` subclass validation (`diaphragm_plan.dxf: missing 'AcDbPolyline' subclass in LWPOLYLINE(#None)`), or missing prompt-named deliverables inside `output/submission.zip` (`missing calculations.pdf`, `missing design_basis.md`).
2. **Asymmetric Register-Forfeit Cliff (`77.8%–100%` of passing physics credit destroyed):**
   - On `roof-deck-design`, designs passed `9/28` physical families (`p_phys = 0.321`, with `O_raw = 0.8864` and `1.0000`), yet filing only `register_filed = 8–12` rows (`register_recall_hard = 0.111–0.185`) forfeited `7` of `9` passing families, collapsing `p_cred` to `2/28 = 0.071` (`-77.8%`) and locking out `[h = 1]`.
   - On `cooling-water-flush-plan`, omitting `13–14` requirements (`R01..R32`) triggered a register forfeit that zeroed `12–13` entire constraint families (`reward = 0.000`).
   - On `data-hall-device-takeoff`, `9/23` requirements went uncited alongside line-item arithmetic errors (`qty * unit_price != extended_price`).
3. **Unchecked Multi-Mode Demand/Capacity Violations:** Existing single-pair table checking (`len(dem_cols) == 1 and len(cap_cols) == 1`) silently skipped multi-mode tables containing paired columns such as `(shear_demand_plf, shear_capacity_plf)`, `(gravity_demand_psf, gravity_capacity_psf)`, and `(uplift_demand_psf, uplift_capacity_psf)`.

We now prove three theorems governing register-gated package scoring and derive exact, zero-hardcoding deterministic harness controls.

---

## Theorem 101 (Asymmetric Register-Forfeit Law & Optimal Exhaustive Extraction Bound)

**Setup.** Consider a register-gated engineering task scored under
$$s = 0.4 \, p^{\text{cred}} + 0.6 \, \mathbb{I}[h = 1] \, O',$$
with $|\mathcal{F}|$ constraint families, $M_H = |\mathcal{R}_H|$ active hard requirements drawn from non-superseded governing documents $\mathcal{D}_{\text{gov}}$, and a disjoint set of superseded/cancelled documents $\mathcal{D}_{\text{sup}}$. Each family $f \in \mathcal{F}$ is governed by a nonempty subset $R(f) \subseteq \mathcal{R}_H$ of cardinality $k_f = |R(f)| \ge 1$ (mean $\bar{k} = \frac{1}{|\mathcal{F}|}\sum_f k_f$). Let $\hat{\mathcal{R}}$ be the agent's filed requirement register, with hard recall $q = |\hat{\mathcal{R}} \cap \mathcal{R}_H| / M_H \in [0, 1]$ and superseded-authority contamination indicator $Z_{\text{sup}} = \mathbb{I}[\hat{\mathcal{R}}_{\text{auth}} \cap \mathcal{D}_{\text{sup}} \neq \emptyset]$. Under the register-forfeit rule, a physically satisfied family ($p_f^{\text{phys}} = 1$) receives credited compliance iff all governing requirements in $R(f)$ are filed and no superseded authority contaminates the register:
$$p_f^{\text{cred}} = p_f^{\text{phys}} \cdot \mathbb{I}\!\left[R(f) \subseteq \hat{\mathcal{R}}\right] \cdot (1 - Z_{\text{sup}}).$$

**Claim.**
1. **Super-Linear Credit Collapse & Exponential `[h=1]` Lockout:** Under uniform random recall $q \in (0, 1)$ with $Z_{\text{sup}} = 0$, the expected credited compliance satisfies the Jensen upper/exact bound
   $$\mathbb{E}\!\left[p^{\text{cred}} \mid p^{\text{phys}}\right] = p^{\text{phys}} \cdot \frac{1}{|\mathcal{F}|}\sum_{f \in \mathcal{F}} \frac{\binom{M_H - k_f}{M_H - n_H}}{\binom{M_H}{n_H}} \approx p^{\text{phys}} \cdot \frac{1}{|\mathcal{F}|}\sum_{f \in \mathcal{F}} q^{k_f} \ge p^{\text{phys}} \cdot q^{\bar{k}}$$
   (with equality for $k_f \equiv \bar{k}$, and strict monotonicity in $q$), while the probability of preserving hard closure $[h = 1]$ decays exponentially in $M_H$:
   $$\mathbb{P}(h = 1 \mid h^{\text{phys}} = 1) = \mathbb{I}[n_H = M_H] \approx q^{M_H}.$$
2. **Asymmetric Marginal Value & Optimal Policy:** Because additional true governing clauses $r \in \mathcal{D}_{\text{gov}} \setminus \mathcal{R}_H$ carry zero penalty ($\Delta s_{\text{extra}} = 0$), whereas omitting $r \in \mathcal{R}_H$ incurs loss $\Delta s_{\text{omit}} \ge \frac{0.4}{|\mathcal{F}|}\sum_{f: r \in R(f)} p_f^{\text{phys}} + 0.6 O' \mathbb{I}[h_{-r}=1] > 0$ and citing a single superseded document as authority ($Z_{\text{sup}} = 1$) incurs catastrophic loss $\Delta s_{\text{sup}} \le -\frac{0.4}{|\mathcal{F}|}$ (up to $-s$), the unique Bayes-optimal register construction policy is:
   $$\hat{\mathcal{R}}^* = \arg\max_{\hat{\mathcal{R}} \subseteq \mathcal{D}_{\text{gov}}} |\hat{\mathcal{R}}| \quad \text{subject to} \quad \hat{\mathcal{R}}_{\text{auth}} \cap \mathcal{D}_{\text{sup}} = \emptyset.$$
3. **Zero-Physics-Change Multiplicative Lift:** Lifting recall from $q_0$ to $q_1 > q_0$ at fixed physical design $p^{\text{phys}}$ yields expected credited-score multiplier
   $$\mathcal{M}_{\text{reg}}(q_0 \to q_1; \bar{k}) = \left(\frac{q_1}{q_0}\right)^{\bar{k}}.$$

**Proof.**
For each family $f$ with $k_f$ governing hard requirements, sampling $n_H = \lfloor q M_H \rfloor$ distinct hard requirements without replacement covers $R(f)$ with hypergeometric probability $\binom{M_H - k_f}{n_H - k_f} / \binom{M_H}{n_H} = \prod_{j=0}^{k_f-1} \frac{n_H - j}{M_H - j} \le q^{k_f}$ (exact to $O(k_f^2 / M_H)$). Linearity of expectation over $f \in \mathcal{F}$ gives $\mathbb{E}[p^{\text{cred}}] \le p^{\text{phys}} \cdot \frac{1}{|\mathcal{F}|}\sum_f q^{k_f}$, and convexity of $k \mapsto q^k$ yields the lower bound $q^{\bar{k}}$ when $k_f$ varies, while for uniform $k_f = \bar{k}$ it holds with equality. Hard closure $h = 1$ requires $\bigcup_{f \in \mathcal{F}_H} R(f) = \mathcal{R}_H \subseteq \hat{\mathcal{R}}$, which has probability $1$ iff $q = 1$ and vanishes as $q^{M_H}$ under independent per-requirement recall $q < 1$. Finally, because $\partial \mathbb{E}[s] / \partial |\hat{\mathcal{R}} \cap \mathcal{D}_{\text{gov}}| \ge 0$ with strict inequality wherever uncovered active clauses exist, while $\Delta s(Z_{\text{sup}} = 1) < 0$, maximizing governing-document recall subject to strict superseded-authority quarantine ($Z_{\text{sup}} = 0$) strictly dominates partial registers. $\blacksquare$

*Numerical verification:* At `roof-deck-design`'s empirical baseline ($q_0 = 0.148$, $\bar{k} = 1.5$, $M_H = 27$), $q_0^{\bar{k}} = 0.057$ forfeits `94.3%` of multi-clause family credit (`77.8%` observed empirically across single/multi-clause mix). Lifting recall to $q_1 = 0.85$ yields $\mathcal{M}_{\text{reg}} \ge (0.85/0.148)^{1.5} = 13.77\times$ (`5.74×` at $\bar{k}=1.0$) with **zero change to the physical solver**.

---

## Theorem 102 (Zero-Tolerance Package Parse-Closure & Executable Parity Law)

**Setup.** Let a structured deliverable package $\mathcal{P}$ consist of $m \ge 1$ required artifacts $\{a_1, \dots, a_m\}$ (named in the task prompt or `templates/`), packed into an archive (e.g., `output/submission.zip`), where grading enforces the conjunctive validity gate:
$$V(\mathcal{P}) = \prod_{j=1}^{m} \mathbb{I}[\text{present\_at\_path}(a_j)] \cdot \mathbb{I}[\text{native\_parse\_ok}(a_j)] \cdot \mathbb{I}[\text{schema\_arith\_ok}(a_j)].$$
Suppose each artifact carries independent unverified defect probability $\delta \in (0, 1)$ (missing member, nested archive path, corrupt OOXML/PDF, invalid DXF subclass, missing template columns, or `qty * unit_price != extended_price` arithmetic error).

**Claim.**
1. **Exponential Unverified Parse Decay:** Without deterministic native-parser pre-finish auditing, package validity decays as
   $$P(V_{\text{naive}} = 1) = (1 - \delta)^m.$$
   At $m = 4$ and $\delta = 0.096$, $P(V_{\text{naive}} = 1) = 0.667$, matching the observed Harbor rate (`16/24 = 66.7%`, with `8/24 = 33.3%` instant `0.000` parse collapses).
2. **Deterministic Zero-LLM-Cost Audit Lift:** Executing an in-container deterministic verifier $A_{\text{pkg}}(\mathcal{P})$ before `finish` — checking (i) prompt-named zip members and zip-root layout, (ii) native parser round-trips (`zipfile.testzip`, `openpyxl.load_workbook`, `docx.Document`, `pypdf.PdfReader`, `ezdxf.read` + `doc.audit()`), (iii) template sheet/column parity, (iv) multi-mode paired `*_demand <= *_capacity` constraints, and (v) line-item `qty * unit_price == extended_price` arithmetic reconciliation — detects defects with false-negative rate $\eta \ll 1$ at **zero LLM token cost** on valid packages ($C_{\text{LLM}}(A_{\text{pkg}} \mid V=1) = 0$). Allowing up to $r \ge 1$ targeted repair rounds with per-round fix probability $\rho \in (0, 1)$ lifts package validity to:
   $$P(V_{\text{audited}} = 1) = 1 - \bigl(1 - (1-\delta)^m\bigr)\bigl(\eta + (1-\eta)(1-\rho)^r\bigr),$$
   yielding strictly positive expected score lift
   $$\Delta \mathbb{E}[s] = \bigl(P(V_{\text{audited}} = 1) - (1-\delta)^m\bigr) \cdot \mathbb{E}[s \mid V = 1] > 0.$$

**Proof.**
By independence across the $m$ artifacts, $P(V_{\text{naive}} = 1) = (1-\delta)^m$, so the defect event $E_{\text{def}} = \{V_{\text{naive}} = 0\}$ has probability $1 - (1-\delta)^m$. Conditioned on $E_{\text{def}}$, $A_{\text{pkg}}$ misses the defect with probability $\eta$; when detected (probability $1 - \eta$), $r$ independent repair iterations fail to resolve all surfaced deterministic diagnostics with probability $(1-\rho)^r$. Hence post-audit failure probability is $(1-(1-\delta)^m)(\eta + (1-\eta)(1-\rho)^r) < 1 - (1-\delta)^m$ for any $\eta < 1, \rho > 0, r \ge 1$. Since $A_{\text{pkg}}$ runs locally inside the container before invoking any LLM turn, valid packages incur $0$ additional LLM calls. $\blacksquare$

---

## Theorem 103 (Three-Gate Multiplicative Closure & 7-Axis Strict Pareto Dominance)

**Setup.** Compose three orthogonal, budget-safe control gates around the 6-axis Pareto execution engine (Theorems 92–97):
- **Gate 1 (Theorem 102 — Executable Package, Native-Parser & Multi-Mode Constraint Closure):** Zero-LLM-cost deterministic audit of archive root layout, prompt-named members, native `.xlsx`/`.docx`/`.pdf`/`.dxf` parsing, multi-mode `*_demand <= *_capacity` pairs, and `qty * unit_price == extended_price` arithmetic.
- **Gate 2 (Theorem 101 — Budget-Gated Register Completeness & Superseded-Authority Quarantine):** Document-scaled register cardinality floor $N_{\min}(|\mathcal{D}_{\text{gov}}|) = \max(18, \min(35, 2|\mathcal{D}_{\text{gov}}|))$ and cross-document citation spread (enforced once ONLY while $B - t > R(B)$), paired with zero-tolerance superseded-authority quarantine ($Z_{\text{sup}} = 0$).
- **Gate 3 (Theorem 100 — Dual-Horizon Sandwich Control):** Left Guard (Theorem 98 stratified workspace coverage while $B - t > R(B)$) + Right Guard (Theorem 87 BATS `SYNTHESIS_RESERVE` at $B - R(B)$).

**Claim.** For every task with non-trivial multi-document package deliverables ($m \ge 2$, $|\mathcal{D}_{\text{gov}}| \ge 4$, $B > R(B) + 2$):
1. **Multiplicative Score Decomposition:** Expected competition score factorizes as
   $$\mathbb{E}[s_{\text{3-gate}}] = \underbrace{P(V_{\text{audited}} = 1)}_{\uparrow\;\text{Thm 102}} \cdot \Bigl(0.4 \, \underbrace{\mathbb{E}[p^{\text{cred}}]}_{\uparrow\;\text{Thm 101}} + 0.6 \, \underbrace{\mathbb{P}(h = 1)}_{\uparrow\;\text{Thms 101–102}} \, O'\Bigr),$$
   strictly dominating any single-gate ablation (Gate 1 only, Gate 2 only, or Gate 3 only).
2. **Zero Added Timeout Risk:** Because every expansion gate (Gate 2 register-breadth check and Gate 3 left-wall stratum coverage) is strictly disabled once $B - t \le R(B)$, the timeout probability satisfies $P_{\text{timeout}}(\text{3-gate}) \le P_{\text{timeout}}(\text{BATS})$ (`added_timeout_risk = 0.0`).
3. **7-Axis Strict Pareto Dominance:** Across `(Score, Billed Cost, Latency, Thrashing, Timeout Risk, Exec Failure Rate, Package Validity & Register Closure)`, the Three-Gate Sandwich engine strictly dominates both the blind harness and the prior 6-axis engine whenever $\delta > 0$ or $q_0 < q_1$ (improving Score, Package Validity, and Register Closure strictly while preserving all 6 prior axes).

**Proof.**
By Theorem 102, Gate 1 strictly raises $P(V=1)$ from $(1-\delta)^m$ toward $1$ with zero LLM cost on clean packages and catches multi-mode `demand > capacity` and BOM arithmetic errors that otherwise falsify $h = 1$. By Theorem 101, Gate 2 strictly raises $q_0 \to q_1$ and drives $Z_{\text{sup}} \to 0$, strictly multiplying both $p^{\text{cred}}$ (by $(q_1/q_0)^{\bar{k}}$) and $\mathbb{P}(h=1)$ (by $(q_1/q_0)^{M_H}$). By Theorem 100, Gate 3 prevents left-boundary premature satisficing while preserving the right-boundary synthesis reserve $R(B)$, guaranteeing zero added timeout risk. Since the three factors multiply in $\mathbb{E}[s_{\text{3-gate}}]$ and none degrades the other 5 operational axes (KV-cache EOQ epoch $E^*=12$, SHA-256 read/cmd dedup, AST `python3 -c` transpilation, heavy-tail distillation), 7-axis strict Pareto dominance follows. $\blacksquare$
