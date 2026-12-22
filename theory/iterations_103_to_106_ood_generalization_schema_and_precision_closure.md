# Iterations 103–106: Domain-Agnostic Unit-Dimension Contradiction Graphs, Schema-Induced Deliverable Closure, and Precision–Recall Dual-Floor Register Verification (Theorems 113–115)

## Motivation: Maximizing Generalization to the 56 Unseen Private Test Tasks

Across `105` live Harbor trials on `26/29` dev tasks (`89.7%`), PLE-Coder has established strong causal lifts on every Pareto axis. However, auditing our codebase specifically for **out-of-distribution (OOD) generalization** to the `56` unseen private PLE test tasks exposed three structural assumptions that must be replaced with fully domain-agnostic, schema-induced mechanisms:

1. **Static Parameter Whitelists in Cross-Document Contradiction Detection:**
   Theorem 109's initial contradiction scanner matched `8` fixed parameter names (`elevation_datum`, `liquid_limit`, `plasticity_index`, `plastic_limit`, `design_wet_bulb_f`, `allowable_bearing_ksf`, `cycles_of_concentration`, `settlement_limit_in`). On unseen private domains (substation transformers in `MVA`, pipe design pressure in `psig`/`kPa`, concrete strength in `psi`/`MPa`, feeder ampacity in `A`, acoustic limits in `dBA`, geothermal reservoir temperatures in `°C`/`°F`), static whitelists yield **zero** OOD contradiction recall.
2. **Ad-Hoc vs. Schema-Induced Deliverable Closure:**
   Live trials revealed recurring schema-contract failures across formats: `heat-rejection-life-cycle-cost` advanced past SKU grounding only to fail on a missing/null DXF schedule value (`PLANT GPMTOTAL: None`), while `footing-settlement-verification` dropped points on an omitted template memo `cc:` header, and `.xlsx` workbooks can omit prompt-named sheets (e.g., `` `LifeCycleCost` ``). Rather than hardcoding domain formats, Three-Gate Closure should **induce** required `.xlsx` sheet names, `.docx` template headings/`TO`/`FROM`/`CC` fields, and DXF schedule key/value non-null constraints dynamically from `task.md` and `templates/`.
3. **Register Precision Voiding Cliff & Word-Table Blind Spots:**
   On `wind-diaphragm-shear`, our run achieved `parse_ok=True, valid=1.0` and `7` matched requirements (`recall_hard=0.212`), yet scored `0.000` because `5` ungrounded/filler rows pushed precision to `7/12 = 0.583 < 0.60` (`register voided`). Simultaneously, `.docx` extraction iterated `<w:p>` paragraphs without joining `<w:tr>` table cells, splitting document identifiers from their *"Reference only / Not adopted"* status column inside Word criteria tables, and input-coverage checks inspected only `root/project/` instead of generalizing to arbitrary workspace directory layouts.

---

## Theorem 113 — Domain-Agnostic Unit-Dimension Cross-Document Contradiction Law

Let an unseen test distribution span $K_{\text{dom}} \gg 1$ distinct physical-engineering parameter concepts across arbitrary disciplines, of which a static whitelist covers only $k_{\text{white}} < K_{\text{dom}}$ concepts. Consider an **Open-Vocabulary Unit-Dimension Assertion Engine**:
- **Canonical Dimensional Map $\phi: \text{unit} \to (\text{dim}, \alpha, \beta)$:** Maps SI and Imperial physical units into canonical dimensions (`length_m`, `pressure_pa`, `force_n`, `temp_c`, `power_w`, `flow_gpm`, `voltage_v`, `current_a`, `sound_dba`, `speed_mps`, `mass_kg`, `pct_ratio`), converting every extracted numerical interval $[v_1, v_2]$ via $x' = \alpha x + \beta$.
- **Open-Vocabulary Extraction:** Extracts `(concept_key, dim, [lo', hi'], src_file)` from BOTH generic prose (`<Concept Phrase> (?:is|=|:|of|<=|>=) <Num[-Num]> <Unit>`) AND arbitrary numeric columns of `.xlsx`/`.csv` tables keyed by normalized column headers.
- **Disjoint-Interval Conflict Test:** Emits a `CONTRADICTS` edge whenever two distinct files assert strictly disjoint canonical intervals for the same `(concept_key, dim)` with relative separation $> \tau_{\text{rel}}$ and unit-consistent scale ratio $\max/\min \le 2.5$.

Then:
1. **Strict OOD Recall Dominance:** Letting $p_{\text{unit}} \in (0, 1]$ denote the fraction of quantitative engineering specs carrying explicit units or tabular column headers and $\varepsilon_{\text{parse}}$ the extraction error rate:
   $$R_{\text{white}}^{\text{OOD}} \le \frac{k_{\text{white}}}{K_{\text{dom}}}(1 - \varepsilon_{\text{parse}}), \qquad R_{\text{open}}^{\text{OOD}} = (1 - \varepsilon_{\text{parse}})\,p_{\text{unit}}, \qquad \frac{R_{\text{open}}^{\text{OOD}}}{R_{\text{white}}^{\text{OOD}}} \ge \frac{K_{\text{dom}}}{k_{\text{white}}}\,p_{\text{unit}}.$$
   For $K_{\text{dom}} = 60$, $k_{\text{white}} = 8$, and $p_{\text{unit}} = 0.85$, open-vocabulary dimensional extraction achieves a **$6.38\times$ OOD contradiction recall lift** across unseen disciplines!
2. **Cross-Unit Invariance:** Because $\phi$ transforms equivalent SI and Imperial values into a common canonical frame (`76.5 °F` $\mapsto 24.72^\circ\text{C}$, `5000 psi` $\mapsto 34.47\text{ MPa}$), equivalent specs stated in different unit systems produce zero false-positive contradictions while genuine cross-unit discrepancies (`5000 psi` vs. `28 MPa`) are caught deterministically.
3. **Bounded Anti-Dilution (Theorem 82):** Ranking conflicts by cross-file relative divergence and emitting at most `<= 3` conflicts in the Turn-0 digest preserves the $\le 285$-token ceiling.

*Proof.* Under uniform OOD concept arrival over $K_{\text{dom}}$ concepts, a fixed $k_{\text{white}}$-concept whitelist hits with probability $k_{\text{white}}/K_{\text{dom}}$. Open-vocabulary extraction is concept-invariant whenever a unit or table header is present ($p_{\text{unit}}$). Linear affine normalization $\phi(x) = \alpha x + \beta$ is strictly monotone for $\alpha > 0$, preserving interval disjointness across unit systems. $\blacksquare$

---

## Theorem 114 — Specification- & Template-Induced Universal Deliverable Schema Closure Law

Let an unseen task specify $S = s_{\text{sheet}} + s_{\text{sec}} + s_{\text{dxf}} \ge 1$ structural schema obligations induced directly from `task.md` and `templates/`:
- $s_{\text{sheet}}$ explicitly named `.xlsx` sheets (e.g., ``on the `LifeCycleCost` sheet``),
- $s_{\text{sec}}$ required `.docx` template headings and memo header fields (`TO`, `FROM`, `CC` when the prompt names recipients), and
- $s_{\text{dxf}}$ DXF schedule key/value assertions (requiring zero `None`/`TBD`/`N/A`/`NaN`/blank schedule values).

Suppose each obligation is independently omitted or left placeholder-filled with rate $\delta_{\text{sch}} \in (0, 1)$ under budget pressure. Then:
1. **Unchecked OOD Schema Collapse:** $\mathbb{P}(\text{schema valid} \mid \text{unchecked}) = (1 - \delta_{\text{sch}})^S$. For $S = 6$ and $\delta_{\text{sch}} = 0.25$, first-pass structural compliance is only $0.75^6 = 0.178$.
2. **Schema-Induced Closure Recovery:** Inducing the exact obligation set dynamically at runtime (zero task hardcoding) and blocking `finish` until all $S$ obligations pass raises compliance over $R$ repair rounds (per-round repair probability $p_{\text{fix}}$) to:
   $$\mathbb{P}(\text{schema valid} \mid \text{induced gate}, R) = p_0 + (1 - p_0)\big(1 - (1 - p_{\text{fix}})^R\big), \qquad p_0 = (1 - \delta_{\text{sch}})^S.$$
   At $S=6, \delta_{\text{sch}}=0.25, p_{\text{fix}}=0.85, R=2$, OOD schema compliance rises from `17.8%` to **`98.2%`** (`5.51×` lift).

*Proof.* Exact deterministic verification of induced sheet names, template headings, and non-null DXF schedule values has detection probability $1.0$; survival after $R$ independent repair rounds follows identically to Theorem 108/110. $\blacksquare$

---

## Theorem 115 — Precision–Recall Dual-Floor Register Verification & Table-Aware DOCX Governance Law

Suppose an agent files a requirements/constraint register containing $n_g \ge 1$ validly grounded rows and $n_u \ge 0$ ungrounded filler rows (rows citing `task.md`, `templates/`, non-existent filenames, quarantined documents, or placeholder clauses such as `N/A`/`TBD`/`General`), evaluated under a precision voiding threshold $\tau_p \in (0, 1)$ (e.g., $\tau_p = 0.60$) where $p_{\text{reg}} = \frac{n_g}{n_g + n_u} < \tau_p$ voids the entire register (`0` credited families).

1. **Precision Voiding Threshold:** Register precision passes if and only if
   $$n_u \le \left\lfloor \frac{1 - \tau_p}{\tau_p}\, n_g \right\rfloor.$$
   For $n_g = 7$ and $\tau_p = 0.60$, tolerating $n_u = 5$ ungrounded rows yields $7/12 = 0.583 < 0.60$ (**total voiding**, observed live on `wind-diaphragm-shear`), whereas rejecting a fraction $\eta \in (0, 1]$ of ungrounded rows before `finish` lifts precision to
   $$p_{\text{reg}}^{\text{gated}} = \frac{n_g}{n_g + (1 - \eta)\,n_u}.$$
   Even $\eta = 0.60$ eliminates `3` of `5` ungrounded rows, lifting precision from `0.583` (voided, `0.000` credit) to **`0.778`** (active, full family credit!).
2. **Table-Aware DOCX Row Preservation:** Representing every Word `<w:tbl>` row `<w:tr>` as a single `" | "`-delimited record reduces intra-row token distance between a document code in column $1$ and a status label (*"Reference only"*, *"Not adopted"*, *"Cancelled"*) in column $k$ from arbitrary multi-paragraph scatter to a bounded single-line window, closing the table-format blind spot of Theorem 111's prose quarantine across arbitrary unseen `.docx` criteria documents.

*Proof.* Algebraically, $\frac{n_g}{n_g + n_u} \ge \tau_p \iff n_g(1 - \tau_p) \ge \tau_p n_u \iff n_u \le \frac{1-\tau_p}{\tau_p} n_g$. Reducing $n_u \mapsto (1-\eta)n_u$ strictly increases precision monotonically in $\eta$ for all $n_g, n_u > 0$. Row-level `<w:tr>` joining preserves exact tabular adjacency invariant to paragraph wrapping. $\blacksquare$
