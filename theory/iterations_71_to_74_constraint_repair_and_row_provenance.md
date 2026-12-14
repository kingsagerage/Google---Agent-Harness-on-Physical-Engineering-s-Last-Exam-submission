# Iterations 71–74: Iterative Constraint-Repair Convergence & Row-Aware Cross-Channel Provenance (Theorems 90–91)

## Motivation

Across 76 live official PLE Harbor trials spanning 21 of 29 dev tasks (`72.4%`), two structural bottlenecks remain directly addressable by general, task-agnostic harness mechanisms before Stage-2 deployment on `google-cloud/gemini-4-argon`:

1. **The `[h = 1]` `checks` Closure Wall (Theorem 81):** On `data-hall-device-takeoff` (`O' = 0.956`, `23/23` cited → `0.087`), `roof-deck-design` (`O' = 0.886`, `12/12` rows → `0.029`), and `lv-cable-sizing` (`1.000` precision, -\$9.8k → `0.047`), a single residual hard-check violation forfeits the entire `0.60 × O'` economic bonus (`+0.53`–`0.60`).
2. **Row-Flattened Excel Registers & Search-Only MCP Misses:** Forensic traces revealed that (a) reading `.xlsx` files via `xl/sharedStrings.xml` destroys row-level co-occurrence between entity IDs and adjacent register columns (e.g., `Item 054 ↔ RFI 079 ↔ SF-26-0708`), and (b) selecting only a server-side `search_*` MCP tool without falling back to client-side filtered `list_*` when `search_*` returns zero hits causes silent cross-channel misses.

Theorems 90 and 91 establish formal recovery guarantees for both mechanisms.

---

## Theorem 90 (Doubly-Exponential Iterative Constraint-Repair Convergence Under Multiplicative Feasibility Gating)

**Setup.** Consider a `checks` / `checks-judge` physical-engineering task with $K \ge 1$ hard constraints $\{h_j\}_{j=1}^K$ (Theorem 81 and Corollary 81-C) where an agent's initial draft exhibits per-check failure probability $\varepsilon_0 \in (0, 1)$. Wrap the pre-finish boundary in an **Executable Constraint-Assertion Repair Loop** that deterministically audits deliverables for Excel formula/error strings (`#REF!`, `#DIV/0!`, `#VALUE!`, `#NAME?`, `#N/A`, `NaN`), negative physical dimensions, and demand-versus-capacity self-contradictions (`demand > capacity`, `utilization > 1.0`, `FAIL`/`NON-COMPLIANT` flags), returning exact failing `(sheet, row, column)` diagnostics before permitting `finish`. Suppose each repair round independently detects and resolves any active violation with conditional probability $q \in (0, 1)$ (across $r = 0, 1, \dots, R_{\max}$ rounds).

**Claim.**
1. **Geometric Per-Check Contraction:** After $r$ repair rounds, residual per-check failure probability contracts geometrically:
   $$\varepsilon_r = \varepsilon_0\,(1 - q)^r.$$
2. **Doubly-Exponential Feasibility Recovery (Both Independent and Positively Associated Checks):** Under either independent checks (Theorem 81) or positively associated checks (FKG / Harris inequality, Corollary 81-C), joint hard-constraint closure after $r$ repair rounds satisfies
   $$\mathbb{P}\!\left(\prod_{j=1}^K h_j^{(r)} = 1\right) \;\ge\; \left(1 - \varepsilon_0(1 - q)^r\right)^K \;\ge\; 1 - K\,\varepsilon_0\,(1 - q)^r.$$
   Equivalently, expected score recovery on the `0.60 O'` economic bonus satisfies
   $$\Delta \mathbb{E}[S_{\text{bonus}}(r)] \;\ge\; 0.6\,A\,O'\!\left[\left(1 - \varepsilon_0(1 - q)^r\right)^K - (1 - \varepsilon_0)^K\right].$$
3. **Logarithmic Repair Horizon Bound:** To guarantee joint feasibility $\mathbb{P}(h^{(r)} = 1) \ge 1 - \delta$ for any target tolerance $\delta \in (0, 1)$, it suffices to execute at most
   $$r^*(K, \varepsilon_0, q, \delta) = \left\lceil \frac{\ln(K\,\varepsilon_0 / \delta)}{\ln(1 / (1 - q))} \right\rceil = O\!\left(\frac{\ln(K/\delta)}{q}\right)$$
   repair rounds—growing only *logarithmically* in the number of hard checks $K$.

**Proof.** Part 1 follows from the survival probability of a violation across $r$ rounds with per-round resolution probability $q$: $\mathbb{P}(h_j^{(r)} = 0) = \varepsilon_0 (1-q)^r$. Part 2 applies the FKG lower bound $\mathbb{P}(\prod_j h_j^{(r)} = 1) \ge \prod_j \mathbb{P}(h_j^{(r)} = 1) = (1-\varepsilon_r)^K$ (exact under independence) followed by Bernoulli's inequality $(1 - x)^K \ge 1 - Kx$ for $x = \varepsilon_r \in [0, 1]$. Part 3 sets $K \varepsilon_0 (1 - q)^r \le \delta$ and solves for $r$ directly, using $-\ln(1-q) \ge q$. $\blacksquare$

*Quantitative prediction:* On `data-hall-device-takeoff` ($K = 23, \varepsilon_0 = 0.15, O' = 0.956$), baseline closure is $0.85^{23} = \mathbf{2.4\%}$ (`0.014` expected bonus). Even with a modest per-round diagnostic repair rate $q = 0.65$, just $r = 3$ bounded pre-finish audit rounds reduce $\varepsilon_3 = 0.15 \times 0.35^3 = 0.00643$, lifting joint closure from **`2.4%` → `86.2%` (`36×` higher)** and recovering **`+0.481`** in expected score!

---

## Theorem 91 (Row-Aware Workbook Provenance & Search-to-List MCP Fallback Recall Bound)

**Setup.** Consider two cross-channel provenance retrieval failure modes observed in real 2,400-file physical-engineering worlds:
1. **Register Workbooks:** An engineering register `.xlsx` contains $R_{\text{rows}} \ge 2$ rows (e.g., 126 RFI rows or 60 Verification Register rows) where target entity $e_0$ shares a single row with its governing 1-hop neighbor $e_1$. In `xl/sharedStrings.xml`, unique cell strings are stored in arbitrary insertion order across $U \ge R_{\text{rows}}$ strings rather than grouped by row.
2. **Dual-Tool MCP Channels:** A live MCP channel $\mathcal{M}$ exposes both a server-side search tool $t_{\text{search}}$ (with exact/stemmer match probability $p_{\text{tok}} \in [0, 1]$, which can be $0$ under hyphenation/format mismatches) and a read-only listing tool $t_{\text{list}}$ returning up to $K_{\text{list}}$ items out of $n_{\mathcal{M}}$ records for harness-side normalized substring filtering (recall $\rho_{\text{list}} = \min(1, K_{\text{list}}/n_{\mathcal{M}}) \rho_{\text{match}}$ per Theorem 86).

**Claim.**
1. **SharedStrings Row-Adjacency Loss vs. Row-Aware Preservation:** Under uniform random string table placement in `sharedStrings.xml` with local co-occurrence window covering $w \ll U$ strings, the probability that row-mate $e_1$ falls inside $e_0$'s local window is at most $\min(1, 2w / U)$, causing intra-row link miss probability $\ge 1 - 2w/U$. By contrast, **row-aware `.xlsx` extraction** (joining all non-empty cells of each row with `" | "`) guarantees intra-row adjacency distance $\le L_{\text{row}} \le W_{\text{loc}}$, achieving **$\rho_{\text{row}} = 1.0$** intra-row link recall while keeping Corollary 88-B's cross-row drift zero.
2. **Search-to-List Fallback Dominance:** A two-stage MCP prober that invokes $t_{\text{search}}$ first and automatically falls back to client-side filtered $t_{\text{list}}$ whenever $t_{\text{search}}$ returns zero non-noise hits achieves channel recall
   $$\rho_{\mathcal{M}}^{\text{fallback}} = p_{\text{tok}} + (1 - p_{\text{tok}})\,\rho_{\text{list}} \;\ge\; \max(p_{\text{tok}},\; \rho_{\text{list}}),$$
   strictly dominating search-only selection whenever $p_{\text{tok}} < 1$ and $\rho_{\text{list}} > 0$, while adding **zero** extra prompt tokens on non-matching records (preserving Theorem 82's anti-dilution bound) and **zero** extra HTTP calls whenever $t_{\text{search}}$ already succeeds.

**Proof.** Part 1 counts the fraction of $U$ table positions lying within $\pm w$ of $e_0$ under uniform permutation ($\le 2w/U$), whereas explicit row serialization places every cell of row $i$ contiguously on line $i$ within distance $L_{\text{row}}$. Part 2 applies the law of total probability over the disjoint events $\{\text{search succeeds}\}$ (probability $p_{\text{tok}}$) and $\{\text{search returns empty AND list fallback hits}\}$ (probability $(1 - p_{\text{tok}})\rho_{\text{list}}$); since $p_{\text{tok}}, \rho_{\text{list}} \in [0, 1]$, $p_{\text{tok}} + (1 - p_{\text{tok}})\rho_{\text{list}} = \rho_{\text{list}} + p_{\text{tok}}(1 - \rho_{\text{list}}) \ge \max(p_{\text{tok}}, \rho_{\text{list}})$. $\blacksquare$
