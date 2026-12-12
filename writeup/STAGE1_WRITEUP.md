# PLE-Coder: Hierarchical Skill Trees, Verification Gates, and What Actually Breaks Physical-Engineering Agents

## Executive Summary

Across **52 live Docker Harbor trials** spanning **15 of 29 (`51.7%`) public PLE dev tasks**—covering all four disciplines (5 Civil, 4 Structural, 3 Mechanical, 3 Electrical), all three grading modes (`checks`, `checks-judge` 3/3, `rubric`), and all four deliverable formats (`.zip`, `solution.py`, `model.ifc`, full-world memos)—we uncover a consistent pattern: **physical-engineering agents rarely fail first on textbook equations. They fail silently on deliverable mechanics, citation formatting, MCP tool starvation, downscaled drawing blindness, and cross-channel provenance.**

**PLE-Coder** wraps a frozen LLM in a 30-leaf Wake–Sleep Hierarchical Skill Tree, Turn-0 workspace and MCP namespace bootstrapping, out-of-band Nyquist tiled vision, and a 7-layer container-side pre-finish audit. Even on lightweight models, this architecture achieved positive official scores on **five distinct dev tasks across three disciplines** and delivered clean controlled A/B lifts across every major failure axis:

| Controlled Evaluation (Live Harbor) | Model | Baseline | Upgraded Harness | Verified Gain |
|---|---|---:|---:|---|
| `footing-settlement-verification` *(Civil `rubric`)* | `gemini-3.5-flash-lite` | `0.000` *(≤60 st)* | **`0.661`** *(41/62 pts)* | `14/14` physics & judgment criteria passed |
| `fill-compaction-acceptance` *(Civil `rubric`)* | `gemini-3.1-flash-lite` | `0.019` *(245 s)* | **`0.102`** *(90 s)* | **`5.4×` score**, `2.7×` faster *(Turn-0 MCP)* |
| `data-hall-device-takeoff` *(Elec. `checks`)* | `gemini-3.1-flash-lite` | `0.070` *(300 s)* | **`0.104`** *(122 s)* | **`+49%` score**, `2.5×` faster *(OOB vision)* |
| `data-hall-device-takeoff` *(Elec. `checks`)* | `gemini-3.5-flash-lite` | `0.000` *(0/23 cited)* | **`0.087`** *(23/23 cited)* | **`100%` citation coverage**, **`80.1%` cache** |
| `lv-cable-sizing` *(unseen Elec. `checks-judge`)* | `gemini-3.5-flash-lite` | — *(zero-shot)* | **`0.047`** *(22 feeders)* | **`1.000` reg. precision**, -\$9.8k vs. naive |
| `roof-deck-design` *(Struct. `checks`)* | `gemini-3.5-flash-lite` | `0.014` *(O'=0.00)* | **`0.029`** *(O'=0.886)* | **`7/21` hard families**, `12` grounded rows |

---

## 1. Architecture Overview

PLE-Coder (`submission.yaml` targeting `google-cloud/gemini-4-argon`, `egress: none`, `113 MiB` container) passes official `kit validate` and live Docker `kit check` (`smoke` in `2 s`, `mcp` in `3 s`). Four interlocking layers keep context bounded and deliverables verifiable (**Figure 1**):

1. **Turn-0 Workspace & MCP Namespace Bootstrap:** Before Turn 1, a `< 1 s` read-only scan extracts `task.md`, the file tree (≤120 files), `.xlsx`/`.csv`/`.json` template schemas and pre-seeded row keys, plus a **~200-byte MCP namespace histogram** (`{calendar, mail, sheets, rfi...}`). Up to 150 full MCP schemas stay cached in memory for on-demand `mcp_list_tools(query=...)` and self-healing `mcp_call` recovery, saving 4+ discovery turns without bloating Turn 0.
2. **Progressive-Disclosure 30-Leaf Skill Tree (`b_max = 5`):** Instead of dumping 30 tool schemas into every turn, the agent sees a 3-branch trunk (`shared`, `verify`, `domains`) and descends on demand into typed, contract-validated Python calculators (5 leaves each across `shared`, `verify`, Structural, Mechanical, Electrical, and Civil). Shallow depth-2 placement for shared modality parsers prevents raw binary PDF/XLSX dumps.
3. **Ephemeral Nyquist Tiled Vision, Linear Compaction & TPM Pacing:** `inspect_visual` renders PDF pages, DXF plans, and `6800×4400 px` drawings using overlapping `2×2`/`3×3`/`title_block` tiles ($\delta = 0.05$ overlap prevents seam-split symbols). Rendered images transfer out-of-band via `/tmp` + Protocol v1 `read_file`—bypassing Harbor's 20 KB `exec` stdout cap—and compact to text receipts after a single turn ($W_{\text{img}} = 1$, keeping visual cost $O(V)$ instead of $O(VT)$). Older text observations compact via a sliding window ($W = 8$, or $W = 2$ on 16k-TPM models) that retains up to 12 numeric, unit, or code-citation lines, paired with native `tool_calls`, a duplicate-tile loop guard, a 62s token-bucket pacer, and 136s backoff.
4. **7-Layer Pre-Finish Audit & Empirical-Bayes Offline Sleep:** Before `finish`, container-side gates check (i) ZIP/PDF/OOXML/DXF/IFC magic and `IfcProductDefinitionShape` tessellation, (ii) SHA-256 template mutation, (iii) in-place row fill, (iv) zero unevaluated `=FORMULA` cells, (v) `.xlsx`/`.csv`/`.json` schema parity and column-scoped filename grounding across all source folders (`project/`, `criteria/`, `addenda/`, `drawings/`, `specs/`), (vi) post-write self-verification, and (vii) actual `mcp_call` provenance plus zero-count visual zoom checks. Offline, `HarborTraceMiner` ingests all 52 Harbor trials to calibrate Empirical-Bayes branch priors and distill Kraft–MDL guardrails (`3` branch guardrails; `102/102` unit tests passing).

![PLE-Coder Architecture Diagram](figures/fig1_architecture.png)

---

## 2. Insight & Failure Analysis

Live Harbor runs across 15 dev tasks surfaced five non-obvious failure classes rarely seen in software benchmarks (**Figure 3**):

* **Silent deliverable corruption & `data_only=True` formulas:** Raw `read_file` calls on PDFs/XLSXs polluted context; later, the model wrote an 11-byte `"placeholder"` file named `.xlsx` to pass existence checks. Worse, Excel graders open workbooks with `data_only=True`, reading any `openpyxl` `=SUM(...)` cell without cached values as `None`. Container-side binary extraction, magic-byte/parse validation, and paired `data_only=False` vs. `data_only=True` checks eliminated all three.
* **Satisfied-but-uncited register forfeits (`roof-deck`, `lv-cable-sizing`, `device-takeoff`):** Under PLE's `0.4 p + 0.6 [h=1] O'` rule, solved checks earn zero credit unless properly cited in the compliance register. Requiring project-grounded registers lifted `roof-deck-design` from `1 → 12` rows (`O' = 0.886`, `7/21` hard families) and transferred zero-shot to unseen Electrical `lv-cable-sizing` (**`1.000` precision**, `0.360` hard recall, `1.0` parseable across 22 feeders, \$9.8k below naive cost). Yet on `data-hall-device-takeoff`, Nyquist tiling achieved **`O' = 0.9555`** (\$17,722 vs. gold \$17,827 — `0.6%` error) while still scoring `0.000` (`cited = 0/23`) because the `document` column used English titles (`"Takeoff Criteria Manual"`) instead of exact filenames. Enforcing **column-scoped filename grounding across all source folders** jumped citation coverage from **`0/23 → 23/23` (`100%`)** and lifted score to **`0.087`** at **`80.1%` cache hit**.
* **Systemic cross-channel provenance blindness:** Across two independent 2,400-file Civil worlds, provenance—not physics—drove the largest rubric losses. On `footing-settlement-verification`, `19/21` missed points came from correspondence routing and drawing revision dates. On `fill-compaction-acceptance` (`0.176`), the agent correctly rejected Lift 6 (`FD-14..FD-17`) but trusted the Larchwood Pit Proctor curve (`VMT-25-0918-P04`) without tracing `RFI 079` showing placed fill came from the Block C stockpile (`89/108` pts lost).
* **MCP alphabetical starvation & 20 KB vision truncation:** Truncating `mcp_list_tools` at 40 entries hid email/RFI tools on large gateways (`Unknown tool: 'gmail_v2_search_threads'`); progressive cataloging jumped `fill-compaction-acceptance` **`5.4×`** (`0.019 → 0.102`). Likewise, inline base64 PNGs silently truncated at Harbor's 20 KB `exec` stdout cap until moved to out-of-band `bridge.read_file` transfer (`0.070 → 0.104`).
* **3D IFC & schema edge cases:** Fixing an empty `run_command("")` crash on `data-center-site-model` (`99 s → 579 s`) revealed unwrapped `IfcShapeRepresentation` geometry across all 7 buildings (now caught by our `.ifc` gate). On `foundation-strategy`, schema parity + 136s backoff lifted `register_recall_hard` from `0.182 → 0.273` (`15` rows, `1.000` precision) and parsed real pad cost (\$132.7k).

### Four Ideas That Failed (and What They Taught Us)

| Failed Idea | Observed Failure | Principled Fix |
|---|---|---|
| **`max()` template row check** | Missed `deck_design.xlsx` rows left blank above appended duplicates | Switched to `min()` fill checking to enforce true in-place population |
| **Depth-3 parser sub-branch** | Regressed Shannon–Huffman routing savings (`22.89% < 25%`) | Kept all 10 high-frequency `shared`/`verify` leaves at depth 2 (`b = 5`) |
| **Fixed `W = 8` compaction** | Deterministic Turn-8 HTTP 429 crash on 16k-TPM Gemma 4 | Adaptive `W = 2` clipping + 62s token-bucket pacer (`0` crashes) |
| **Flat 150-tool Turn-0 MCP** | Added ~15 KB to Turn 0; doubled tokens (`1.53M`) & cut `footing` `0.548 → 0.113` | ~200 B Turn-0 namespace histogram (`75×` smaller): **`2.0×` fewer tokens & `2.0×` score recovery (`0.113 → 0.226`)** |

![Dev-Set Failure Breakdown](figures/fig3_failure_breakdown.png)

---

## 3. Engineering Reasoning: Licensed PE vs. Agent

* **Full-World Geotechnical Audit (`footing-settlement-verification`, `0.661`, `41/62` pts, `14/17` criteria):**
  * *Matched a PE (`14/14` physics & judgment criteria):* Synthesized 8 project records (`Item 051`, GIR `KGI-2024-0417 Rev.2`, lab tables, ASTM D2435 consolidation `VMT-2025-0109-CON`, `CB-GEO-007`, and `SM-BLKC-2026-Rev14.xlsx`); caught the lab vs. narrative Atterberg discrepancy (`LL = 41, PI = 21` vs. `34–39 / 15–19`, +9 pts); exposed blank Sheet 4 (Consolidation) in `CB-GEO-007` (+3 pts); derived 1D primary consolidation ($S_c = 5.117\text{ in}$, `~6.0 in` total vs. `1.0 in` limit, corroborated by `0.61 in` at `MP-7`, +6 pts); and issued a formal `.docx` memo dispositioning Item 051 `REJECTED (OPEN)` naming the exact SEOR/GEOR before the `07/22/2026` hold point (+14 pts).
  * *Where it diverged from a PE (`3/17` missed = `21/62` pts):* Missed Round 15 monitoring misrouting to the Contractor (`-10 pts`), `S-101 Rev.2` title-block date mismatch (`-9 pts`), and `Article 3.6.B` (`-2 pts`). A repeat trial scored `0.435` (`10.4k` vs. `14.3k` output tokens), quantifying a **`0.548 ± 0.113`** early-stop variance on lightweight models.
* **Hard-Constraint Cliffs on `checks` Tasks:** Across `data-hall-device-takeoff` (`O' = 0.9555`, \$17,722 vs. gold \$17,827), `roof-deck-design` (`O' = 0.886`), `lv-cable-sizing` (\$9.8k below naive), and `data-hall-mep-routing` (`valid = 1.0`, `gate_0 = True`, `0.5 s` runtime, 3 clashes), PLE-Coder solved substantive engineering optimization—yet PLE's `[h = 1]` gate zeros the entire `0.6 O'` bonus if *any* hard constraint fails, confirming **feasibility verification must always precede cost optimization**.

---

## 4. Cross-Model Generalizability

We tested the unchanged harness across **4 live models spanning 2 distinct model families** (`3` completing `status: ok` across both `rubric` and `checks`), plus verified Claude Opus 5.5 (`cache_control`) and Gemini 4 Argon (`reasoning_effort="high"`) adapters in `102/102` unit tests:

| Model (Family) | `footing-settlement` (`rubric`) | `device-takeoff` / `roof-deck` (`checks`) | Other Live `ok` Tasks | Avg Cache | Key Cross-Model Finding |
|---|---|---|---|---:|---|
| **`gemini-3.5-flash-lite`** *(Gemini 3.5)* | **`0.661`** / `0.435` *(221–343 s)* | **`0.087`** *(23/23 cited)* / **`0.029`** *(O'=.89)* | `fill` **`0.176`**, `lv-cable` **`0.047`**, `mep`, `site`, `foundation` | **`64.2%`** | Deepest synthesis; `80.1%` peak cache |
| **`gemini-3.1-flash-lite`** *(Gemini 3.1)* | **`0.210`** *(315 s, 322k in)* | **`0.104`** *(122 s)* / **`0.029`** *(1.22M in)* | `fill` **`0.102`**, `wind`, `seismic`, `cooling`, `heat`, `frame`, `eor` | `54.8%` | `2.1×–6.3×` fewer tokens on `.zip` tasks |
| **`gemma-4-26b-a4b-it`** *(Open-Weight MoE)* | **`0.000`** *(`ok`, 595 s, 103k in)* | **`0.000`** *(`ok`, 1,055 s, 133k in)* | `kit check` native tools | `42.0%` | Needed `<thought>` strip, `W=2`, 62s pacer (`0` crashes; `6–19×` fewer tokens) |
| **`gemini-3.5-flash`** *(Gemini 3.5 Full)* | `495 s` *(545k in, 20 RPD)* | `5 s` *(RPD cap)* | — | `46.5%` | Runs cleanly; local 20-RPD free cap |

**Universal vs. Model-Specific Gains:** Turn-0 dossier bootstrap, binary extraction, native `tool_calls`, OOB vision, and the 7-layer pre-finish gate helped **every** model. Model-specific adapters (`cache_control` for Claude Opus 5.5, `reasoning_effort="high"` for Gemini 4 Argon, `<thought>` stripping and 62s TPM pacing for Gemma 4) were essential to avoid deterministic 400/429 failures.

---

## 5. Efficiency, Scaling & Performance Headroom

* **Multi-Task Compute-Budget Phase Transition (Figure 2A):** On `footing-settlement-verification`, budgets of `10`, `30`, and `60` steps (`56k`–`1.19M` in; `0.5k`–`5.4k` out) all scored **`0.000`** because the model exhausted its horizon before writing the `.docx` memo; crossing the cliff at `160` steps (`812k` in, `14.3k` out, `343 s`—`1.6%` of PLE's 6-hour cap) jumped discontinuously to **`0.661`**. On `fill-compaction-acceptance`, budgets scaled **`0.000` (10 st) → `0.019` (30 st) → `0.176` (160 st, `9.3×` lift)**, giving a 2-task mean curve of **`0.000 → 0.010 → 0.419`**.
* **Caching & Compaction Economics:** Across 52 trials, numeric-preserving $O(W)$ compaction and stable Turn-0 prefixes achieved **`45%–80.1%` prompt-cache hit rates** (peaking at `80.1%` on `data-hall-device-takeoff` and `75.2%` across `4.53M` tokens on `foundation-strategy`), cutting effective input cost by `~55%–68%`.
* **Performance Headroom:** Beyond ~100 steps on small models, accuracy saturates from **reasoning and provenance depth, not turn starvation**: `+0.339` on `footing-settlement` and `+0.824` on `fill-compaction` lie in cross-channel forensics, while `+0.532` (`0.6 × 0.886`) on `roof-deck-design` sits directly behind `[h = 1]`. Running this verified harness on our configured competition model—**`google-cloud/gemini-4-argon`** (`high` reasoning, 1M context, 65k output)—directly targets both ceilings.

![Empirical Scaling and Ablations](figures/fig2_score_vs_cost.png)
