# Iterations 99–102: Catalogue/SKU Grounding Closure, Version-Lattice & Prose-Declared Non-Adoption Quarantine, and Deep-PDF/OCR Title-Block Provenance (Theorems 110–112)

## Motivation from 103 Live Harbor Trials

Controlled live Docker Harbor validation of Theorems 107–109 (`103` measured trials across `26/29` dev tasks) eliminated the missing parametric-deliverable cliff (`0/4 → 4/4` parsed DXF/XLSX on `heat-rejection-life-cycle-cost`) and lifted hard-register recall `2.25×` (`0.190 → 0.429`) and `+50%` (`0.074 → 0.111` on `roof-deck-design`), immediately exposing the next three universal physical-engineering failure layers:

1. **Hallucinated Vendor Catalogue / SKU Cliff (`heat-rejection-life-cycle-cost`, `wind-diaphragm-shear`, `roof-deck-design`):**
   Even after all 6 deliverables parsed cleanly under `ezdxf` and `openpyxl`, `heat-rejection-life-cycle-cost` scored `0.000` (`valid=0.0`) solely because `gemini-3.1-flash-lite` fabricated a plausible-sounding cooling-tower SKU (`'CTX-1350'`) absent from `vendor_data/`, while `wind-diaphragm-shear` and `roof-deck-design` incurred `cost = Infinity` when deck/fastener designations failed to ground to catalogue pricing keys.
2. **Implicit Version-Lattice & Prose-Declared Non-Adoption Traps (`heat-rejection-life-cycle-cost`: `wrong_rows = 2`):**
   Two non-governing documents bypassed filename/header `SUPERSEDED` screening: an older edition (`UFC_3-230-13_Industrial_Water_Treatment_2023.pdf`) superseded by a newer edition sharing the identical standard number and topic (`UFM_3-230-13_Industrial_Water_Treatment_2026.pdf`), and an excerpt (`23_25_00_HVAC_Water_Treatment_excerpt.docx`) declared *"retained for reference only / do not cite as authority"* inside the governing Design Criteria Memorandum (`DC-02`). Worse, unquarantined reference-only files were inadvertently surfaced in audit filename hints.
3. **Deep-Report Page Truncation, Rasterized Title-Block Blind Spots, and Sparse Workbook Row Floors (`footing-settlement-verification`, `heat-rejection-life-cycle-cost`):**
   Capping `provenance_graph.py` at `10` pages / `4.5 MB` and skipping OCR on vector/scanned drawing PDFs (`< 80` text chars) misses Atterberg/material prose in long geotechnical reports and revision dates inside rasterized title blocks, while unverified workbook row counts allow under-populated off-design scenario tables (`< 40` rows) to pass pre-finish checks.

---

## Theorem 110 — Catalogue / SKU Grounding Closure Law

Let an engineering deliverable require $n_{\text{sku}} \ge 1$ equipment, component, or material SKU selections drawn from a project's vendor submittals / pricing catalogues $\mathcal{C}_{\text{cat}}$, and let $\delta_{\text{sku}} \in (0, 1)$ denote the per-item probability that an LLM fabricates or transposes a model code (e.g., `'CTX-1350'`). Under deterministic verifier pricing/catalogue lookup, a single ungrounded SKU yields either `valid = 0` or `cost = Infinity` ($O' = 0$):

1. **Multiplicative Ungrounded-SKU Cliff:** Without container-side SKU grounding, deliverable grounding probability decays exponentially in $n_{\text{sku}}$:
   $$\mathbb{P}(\text{all SKUs grounded} \mid \text{no SKU gate}) = (1 - \delta_{\text{sku}})^{n_{\text{sku}}}.$$
   At $\delta_{\text{sku}} = 0.35$ and $n_{\text{sku}} = 3$ plants/zones, $\mathbb{P}(\text{grounded}) = 0.65^3 = 0.2746$ (`72.5%` ungrounded failure rate).
2. **Deterministic Universe-Membership & Fuzzy-Suggestion Repair Bound:** Build $\mathcal{C}_{\text{cat}}$ deterministically in $O(M)$ time by harvesting all verbatim alphanumeric model/SKU identifiers from `vendor_data/`, `catalog/`, `catalogue/`, `submittals/`, `pricing/`, `schedules/`, and `library/` documents. Before `finish`, extract every code-like model/SKU written into deliverable `.dxf` (`TEXT`/`MTEXT`/`ATTRIB` schedule values adjacent to `MODEL`/`SKU`/`CELL`/`TYPE`/`UNIT`/`DECK`) and `.xlsx`/`.csv` (`model`/`sku`/`part`/`catalog`/`deck_type`/`profile`/`equipment_model` columns). Rejecting any $s \notin \mathcal{C}_{\text{cat}}$ and returning the top-$k$ edit-distance-nearest valid tokens from $\mathcal{C}_{\text{cat}}$ raises grounding survival over $R$ repair cycles (per-cycle grounded replacement probability $p_{\text{fix}}$) to:
   $$\mathbb{P}(\text{all SKUs grounded} \mid \text{SKU gate}, R) = p_0 + (1 - p_0)\big(1 - (1 - p_{\text{fix}})^R\big), \quad p_0 = (1 - \delta_{\text{sku}})^{n_{\text{sku}}}.$$
   At $\delta_{\text{sku}} = 0.35, n_{\text{sku}} = 3, p_{\text{fix}} = 0.85, R = 2$, grounding survival jumps from `27.5%` to **`98.4%`** (`3.58×` lift!).

*Proof.* Every deliverable SKU token is checked for exact case-insensitive membership in $\mathcal{C}_{\text{cat}}$ (with punctuation-normalized fallback), yielding zero false negatives on fabricated tokens absent from the workspace. Providing nearest valid tokens from $\mathcal{C}_{\text{cat}}$ reduces repair from open-ended recall to constrained selection with success probability $p_{\text{fix}}$ per round; failure after $R$ independent rounds occurs with probability $(1-p_0)(1-p_{\text{fix}})^R$. $\blacksquare$

---

## Theorem 111 — Version-Lattice & Prose-Declared Non-Adoption Quarantine Law

Let a project library contain $k_{\text{ver}} \ge 0$ **version-dominated older editions** (files sharing a canonical document number or topic stem with a strictly newer year/revision, e.g., `2023 < 2026` or `RevB < RevC`) and $k_{\text{prose}} \ge 0$ **prose-declared non-adopted / reference-only documents** (files named alongside *"retained for reference only"*, *"do not cite as authority"*, *"not adopted"*, *"cancelled"*, or *"superseded by"* inside governing criteria memoranda). Suppose an agent without unified quarantine cites each stealth trap as register authority with probability $\varepsilon_{\text{trap}} \in (0, 1)$.

1. **Zero-Tolerance Register Collapse Under Stealth Traps:** Under PLE's zero-tolerance register rule (a single wrong authority row forfeits the register family), register survival degrades as
   $$\mathbb{P}(\text{wrong\_rows} = 0 \mid \text{name/header quarantine only}) = (1 - \varepsilon_{\text{trap}})^{k_{\text{ver}} + k_{\text{prose}}}.$$
   For $k_{\text{ver}} + k_{\text{prose}} = 3$ and $\varepsilon_{\text{trap}} = 0.40$, survival is only $0.60^3 = 0.216$ (`78.4%` forfeit rate, observed directly via `wrong_rows = 2` on `heat-rejection-life-cycle-cost`).
2. **Unified Quarantine Closure ($\mathcal{Q} = \mathcal{Q}_{\text{name/head}} \cup \mathcal{Q}_{\text{ver}} \cup \mathcal{Q}_{\text{prose}}$):** Computing $\mathcal{Q}_{\text{ver}}$ via canonical `(doc_number / normalized_topic_stem, edition_tuple)` partial-order dominance AND $\mathcal{Q}_{\text{prose}}$ via sentence/paragraph negative-authority extraction across governing criteria/memoranda, and enforcing $\mathcal{Q}$ identically in (i) `shared.project_requirements_miner`, (ii) audit example-filename hints, and (iii) pre-finish register authority verification reduces stealth-trap citation probability from $\varepsilon_{\text{trap}}$ to $\varepsilon_{\text{res}} \ll \varepsilon_{\text{trap}}$ (and $0$ when caught at pre-finish), lifting zero-wrong-row survival by a factor of at least
   $$\frac{(1 - \varepsilon_{\text{res}})^{k_{\text{ver}} + k_{\text{prose}}}}{(1 - \varepsilon_{\text{trap}})^{k_{\text{ver}} + k_{\text{prose}}}}.$$

*Proof.* Immediate from the strict partial order on `(year, rev_major, rev_minor)` within each canonical document group and deterministic cross-document quarantine lookup at both mining and pre-finish audit stages. $\blacksquare$

---

## Theorem 112 — Deep-PDF / OCR Title-Block Provenance & Workbook Row-Floor Closure

Let an engineering archive contain $M_{\text{deep}}$ multi-page reports (relevant assertions on pages $11\text{–}40$ or files of $4.5\text{–}25\text{ MB}$) and $M_{\text{scan}}$ rasterized/vector drawing PDFs whose embedded text layer has $< 80$ characters, with total latent numerical/revision assertions $A = A_{\text{shallow}} + A_{\text{deep}} + A_{\text{scan}}$.

1. **Monotone Extraction-Error Reduction:** Under shallow `10`-page / `4.5 MB` text-only scanning, extraction miss rate is lower-bounded by $\varepsilon_{\text{shallow}} \ge (A_{\text{deep}} + A_{\text{scan}}) / A$. Expanding `pdftotext` to `40` pages (`<= 25 MB`) and running targeted bottom-right title-block OCR (`pdftoppm -r 150 -f 1 -l 1` + `tesseract`, capped at 4 low-text drawing PDFs for bounded $< 2.5\text{ s}$ latency) strictly reduces extraction miss rate to $\varepsilon_{\text{deep+ocr}} \le \varepsilon_{\text{ocr}} (A_{\text{scan}} / A) \ll \varepsilon_{\text{shallow}}$, monotonically lifting Theorem 109's contradiction recall $1 - \varepsilon_{\text{parse}}$.
2. **Prompt Workbook Row-Floor Closure:** Extracting explicit minimum row-count specifications (`at least N rows`, `>= N rows`, `minimum N rows`) from the Deliverable section for `.xlsx` workbooks and auditing `max_populated_data_rows >= N` before `finish` eliminates sparse-table submission zeros with zero false positives on tasks without numeric row floors.

*Proof.* Direct from set containment of extracted page/OCR domains ($A_{\text{shallow}} \subseteq A_{\text{shallow}} \cup A_{\text{deep}} \cup (1-\varepsilon_{\text{ocr}})A_{\text{scan}}$) and exact row-count verification over parsed `openpyxl` worksheets. $\blacksquare$
