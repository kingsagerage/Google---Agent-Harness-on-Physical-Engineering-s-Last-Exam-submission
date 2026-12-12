# PLE-Coder: Hierarchical Skill Trees, Verification Gates, and What Actually Breaks Physical-Engineering Agents

## Executive Summary

Across **52 live Docker Harbor trials** spanning **15 of 29 (`51.7%`) public PLE dev tasks**—covering all four disciplines (5 Civil, 4 Structural, 3 Mechanical, 3 Electrical), all three grading modes (`checks`, `checks-judge` 3/3, `rubric`), and all four deliverable formats (`.zip`, `solution.py`, `model.ifc`, full-world memos)—one pattern dominates: **physical-engineering agents rarely fail first on textbook equations. They fail silently on deliverable mechanics, citation formatting, MCP tool starvation, downscaled drawing blindness, and cross-channel provenance.**

**PLE-Coder** wraps a frozen LLM in a 30-leaf Wake–Sleep Hierarchical Skill Tree, Turn-0 workspace and MCP namespace bootstrapping, out-of-band Nyquist tiled vision, and a 7-layer container-side pre-finish audit. Even on lightweight models, this architecture earned positive official scores on **five distinct dev tasks across three disciplines** and delivered clean controlled A/B lifts on every failure axis:

| Controlled Evaluation (Live Harbor) | Model | Baseline | Upgraded | Verified Gain |
|---|---|---:|---:|---|
| `footing-settlement-verification` *(Civil `rubric`)* | `3.5-flash-lite` | `0.000` *(≤60 st)* | **`0.661`** *(41/62)* | `14/14` physics & judgment criteria |
| `fill-compaction-acceptance` *(Civil `rubric`)* | `3.1-flash-lite` | `0.019` *(245 s)* | **`0.102`** *(90 s)* | **`5.4×` score**, `2.7×` faster *(Turn-0 MCP)* |
| `data-hall-device-takeoff` *(Elec. `checks`)* | `3.1-flash-lite` | `0.070` *(300 s)* | **`0.104`** *(122 s)* | **`+49%` score**, `2.5×` faster *(OOB vision)* |
| `data-hall-device-takeoff` *(Elec. `checks`)* | `3.5-flash-lite` | `0.000` *(0/23 cited)* | **`0.087`** *(23/23)* | **`100%` citation**, **`80.1%` cache** |
| `lv-cable-sizing` *(unseen Elec. `checks-judge`)* | `3.5-flash-lite` | — *(zero-shot)* | **`0.047`** *(22 feeders)* | **`1.000` precision**, -\$9.8k vs. naive |
| `roof-deck-design` *(Struct. `checks`)* | `3.5-flash-lite` | `0.014` *(O'=0.00)* | **`0.029`** *(O'=0.886)* | **`7/21` hard families**, `12` rows |

---

## 1. Architecture Overview

PLE-Coder (`submission.yaml` targeting `google-cloud/gemini-4-argon`, `egress: none`, `113 MiB` container) passes official `kit validate` and live Docker `kit check` (`smoke` in `2 s`, `mcp` in `3 s`). Its design keeps prompt prefixes compact and cache-stable while enforcing deterministic container-side verification (**Figure 1**). Before Turn 1, a `< 1 s` read-only Turn-0 bootstrap extracts `task.md`, the workspace tree (≤120 files), `.xlsx`/`.csv`/`.json` template schemas with pre-seeded row keys, and a **~200-byte MCP namespace histogram** (`{calendar, mail, sheets, rfi...}`). Up to 150 full MCP schemas stay cached in memory for on-demand `mcp_list_tools(query=...)` lookup and self-healing `mcp_call` recovery, saving 4+ discovery turns without bloating Turn 0. Rather than injecting 30 tool schemas into every turn, the agent navigates a **progressive-disclosure 30-leaf skill tree (`b_max = 5`)** organized under a three-branch trunk (`shared`, `verify`, `domains`; 5 typed Python leaves per branch across shared utilities, verification, Structural, Mechanical, Electrical, and Civil), keeping shared modality parsers at depth 2 to prevent raw binary file dumps.

During the Wake execution loop, drawings and long tool traces run through bounded-memory primitives. `inspect_visual` renders PDF pages, DXF plans, and `6800×4400 px` floor plans into overlapping `2×2`/`3×3`/`title_block` tiles ($\delta = 0.05$ overlap prevents seam-split symbols), transfers raw PNG bytes out-of-band via `/tmp` and Protocol v1 `read_file`—bypassing Harbor's 20 KB `exec` stdout cap—and compacts each image to a text receipt after one turn ($W_{\text{img}} = 1$, bounding multimodal cost to $O(V)$ rather than $O(VT)$). Older text outputs compact via a numeric-preserving sliding window ($W = 8$, or $W = 2$ on 16k-TPM models) that retains up to 12 numeric, unit, or code-citation lines, paired with native `tool_calls`, a duplicate-tile loop guard, a 62s token-bucket pacer, and 136s backoff.

Before `finish`, a **7-layer container-side audit** blocks premature submission with repair diagnostics. It verifies ZIP/PDF/OOXML/DXF/IFC magic bytes and `IfcProductDefinitionShape` tessellation, SHA-256 template mutation, in-place row fill, zero unevaluated `=FORMULA` cells, `.xlsx`/`.csv`/`.json` schema parity and column-scoped filename citations across all source folders (`project/`, `criteria/`, `addenda/`, `drawings/`, `specs/`), post-write self-verification, and live `mcp_call` plus zero-count zoom checks. Offline, `HarborTraceMiner` runs **Empirical-Bayes Sleep** over all 52 trials to update branch priors and distill Kraft–MDL guardrails with frozen weights (`3` guardrails; `102/102` unit tests; 80 proved bounds).

<p align="center"><img src="figures/fig1_architecture.png" alt="PLE-Coder Architecture" width="100%" /><br /><em><strong>Figure 1:</strong> PLE-Coder two-container Protocol v1 architecture: Turn-0 bootstrap, 30-leaf skill tree, OOB Nyquist vision, 7-layer audit, and Offline Sleep.</em></p>

---

## 2. Insight & Failure Analysis

Live Harbor runs across 15 dev tasks exposed five non-obvious failure modes rarely seen in software benchmarks (**Figure 2**). First, silent deliverable corruption broke naive agents: raw `read_file` calls on binary PDFs/XLSXs flooded context, early models wrote 11-byte `"placeholder"` text files named `.xlsx`, and Excel graders using `openpyxl(..., data_only=True)` read freshly written `=SUM(...)` cells without cached values as `None`. Container-side binary extraction, structural parse gates, and paired `data_only=False` vs. `data_only=True` checks eliminated all three.

Second, PLE's `0.4 p + 0.6 [h=1] O'` rule forfeits credit whenever satisfied engineering checks lack properly formatted compliance-register citations. Enforcing project-grounded registers lifted `roof-deck-design` from `1 → 12` rows (`O' = 0.886`, `7/21` hard families) and transferred zero-shot to unseen Electrical `lv-cable-sizing` (**`1.000` precision**, `0.360` hard recall, `1.0` parseable across 22 feeders, \$9.8k below naive cost). On `data-hall-device-takeoff`, Nyquist tiling achieved **`O' = 0.9555`** (\$17,722 vs. gold \$17,827 — `0.6%` error) yet scored `0.000` (`0/23` cited) because the `document` column used English titles (`"Takeoff Criteria Manual"`) instead of exact filenames. Enforcing **column-scoped filename grounding across all source folders** raised citation coverage to **`23/23` (`100%`)** and lifted score to **`0.087`** at **`80.1%` cache hit**.

Third, across two 2,400-file Civil worlds, **cross-channel provenance blindness**—not physics—drove the largest rubric losses. On `footing-settlement-verification`, `19/21` missed points came from correspondence routing and drawing revision dates; on `fill-compaction-acceptance` (`0.176`), the agent correctly rejected Lift 6 (`FD-14..FD-17`) but trusted the Larchwood Pit Proctor curve (`VMT-25-0918-P04`) without tracing `RFI 079` linking placed fill to the Block C stockpile (`89/108` pts lost). Fourth, two infrastructure bugs silently crippled multi-tool worlds until isolated in controlled ablations: truncating `mcp_list_tools` at 40 entries hid email/RFI tools (`Unknown tool: 'gmail_v2_search_threads'`), fixed via progressive cataloging for a **`5.4×` lift** (`0.019 → 0.102`) on `fill-compaction`, while inline base64 PNGs silently truncated at Harbor's 20 KB `exec` cap until moved to out-of-band `bridge.read_file` transfer (`0.070 → 0.104` on `device-takeoff`). Finally, edge-case hardening fixed an empty `run_command("")` crash on `data-center-site-model` (`99 s → 579 s`), caught unwrapped `IfcShapeRepresentation` geometry across all 7 buildings, and lifted `foundation-strategy` `register_recall_hard` from `0.182 → 0.273` (`15` rows, `1.000` precision, parsed pad cost \$132.7k).

Equally instructive were four intuitively appealing ideas that **degraded** controlled Harbor performance and forced principled redesigns:

| Failed Idea | Observed Failure | Principled Fix |
|---|---|---|
| **`max()` row fill check** | Missed blank `deck_design.xlsx` rows above appended duplicates | `min()` fill check enforces true in-place population |
| **Depth-3 parser branch** | Regressed Shannon–Huffman routing savings (`22.89% < 25%`) | Kept all 10 `shared`/`verify` leaves at depth 2 (`b = 5`) |
| **Fixed `W = 8` compaction** | Deterministic Turn-8 429 crash on 16k-TPM Gemma 4 | Adaptive `W = 2` + 62s token-bucket pacer (`0` crashes) |
| **Flat 150-tool Turn-0 MCP** | +15 KB prompt bloat doubled tokens (`1.53M`), cut `footing` `0.548 → 0.113` | ~200 B namespace histogram (`75×` smaller): **`2.0×` fewer tokens & `2.0×` score recovery (`0.113 → 0.226`)** |

<p align="center"><img src="figures/fig3_failure_breakdown.png" alt="Dev-Set Failure Breakdown" width="100%" /><br /><em><strong>Figure 2:</strong> Resolution status and failure taxonomy across all 52 live official PLE Harbor trials (15 dev tasks, 4 disciplines).</em></p>

---

## 3. Engineering Reasoning: Licensed PE vs. Agent

Inspecting the graded trace of our `0.661` (`41/62` pts, `14/17` criteria) geotechnical audit on `footing-settlement-verification` shows where a harnessed agent already matches a licensed Professional Engineer and where it still diverges. On every physics and judgment criterion (`14/14` passed), PLE-Coder reasoned like a thorough geotechnical reviewer: synthesizing eight project records (`Item 051`, GIR `KGI-2024-0417 Rev.2`, lab tables, ASTM D2435 consolidation `VMT-2025-0109-CON`, `CB-GEO-007`, and `SM-BLKC-2026-Rev14.xlsx`), catching the lab vs. narrative Atterberg contradiction (`LL = 41, PI = 21` vs. `34–39 / 15–19`, +9 pts), flagging blank Sheet 4 in `CB-GEO-007` (+3 pts), deriving 1D primary consolidation ($S_c = 5.117\text{ in}$, `~6.0 in` total vs. `1.0 in` limit, corroborated by `0.61 in` at `MP-7`, +6 pts), and issuing a formal `.docx` memo dispositioning Item 051 `REJECTED (OPEN)` naming the exact SEOR/GEOR before the `07/22/2026` hold point (+14 pts).

Where PLE-Coder diverged from a PE was strictly in cross-channel document forensics—missing `3/17` criteria worth all `21` lost points: Round 15 monitoring misrouting to the Contractor (`-10 pts`), the `S-101 Rev.2` title-block date mismatch (`-9 pts`), and `Article 3.6.B` (`-2 pts`). A repeat trial scored `0.435` (`10.4k` vs. `14.3k` output tokens), quantifying a **`0.548 ± 0.113`** early-stop variance on lightweight flash models even when the physics is solved.

A parallel gap appeared across deterministic `checks` benchmarks: on `data-hall-device-takeoff` (`O' = 0.9555`, \$17,722 vs. gold \$17,827), `roof-deck-design` (`O' = 0.886`), `lv-cable-sizing` (\$9.8k below naive), and `data-hall-mep-routing` (`valid = 1.0`, `gate_0 = True`, `0.5 s` runtime, 3 clashes), PLE-Coder found near-optimal designs—yet PLE's `[h = 1]` gate zeroes the entire `0.6 O'` bonus if *any* hard constraint fails, confirming that exhaustive code-feasibility verification must always precede cost optimization.

---

## 4. Cross-Model Generalizability

We tested the unchanged harness across **four live models spanning two families** (`three` completing `status: ok` on both `rubric` and `checks`), plus verified Claude Opus 5.5 (`cache_control`) and Gemini 4 Argon (`reasoning_effort="high"`) adapters in `102/102` unit tests:

| Model (Family) | `footing-settlement` (`rubric`) | `device-takeoff` / `roof-deck` (`checks`) | Other Live `ok` Tasks | Avg Cache | Key Finding |
|---|---|---|---|---:|---|
| **`gemini-3.5-flash-lite`** *(3.5)* | **`0.661`** / `0.435` *(221–343 s)* | **`0.087`** *(23/23)* / **`0.029`** *(O'=.89)* | `fill` **`0.176`**, `lv-cable` **`0.047`**, `mep`, `site`, `foundation` | **`64.2%`** | Deepest synthesis; `80.1%` peak cache |
| **`gemini-3.1-flash-lite`** *(3.1)* | **`0.210`** *(315 s, 322k in)* | **`0.104`** *(122 s)* / **`0.029`** *(1.22M in)* | `fill` **`0.102`**, `wind`, `seismic`, `cooling`, `heat`, `frame`, `eor` | `54.8%` | `2.1×–6.3×` fewer tokens on `.zip` |
| **`gemma-4-26b-a4b-it`** *(MoE)* | **`0.000`** *(`ok`, 595 s, 103k in)* | **`0.000`** *(`ok`, 1,055 s, 133k in)* | `kit check` native tools | `42.0%` | `<thought>` strip, `W=2`, 62s pacer (`0` crashes) |
| **`gemini-3.5-flash`** *(3.5 Full)* | `495 s` *(545k in, 20 RPD)* | `5 s` *(RPD cap)* | — | `46.5%` | Runs cleanly; local 20-RPD cap |

Cross-family runs cleanly separated universal gains from model-specific adapters. Turn-0 bootstrapping, binary extraction, native `tool_calls`, OOB Nyquist vision, and the 7-layer pre-finish gate helped **every** backend, whereas compact adapters—`cache_control` for Claude Opus 5.5, `reasoning_effort="high"` for Gemini 4 Argon, and `<thought>` stripping plus `W = 2` clipping and 62s TPM pacing for Gemma 4—were essential to prevent deterministic 400/429 failures.

---

## 5. Efficiency, Scaling & Performance Headroom

Controlled turn-budget sweeps across both 2,400-file Civil worlds revealed a sharp **multi-task compute-budget phase transition** (**Figure 3A**). On `footing-settlement-verification`, budgets of `10`, `30`, and `60` steps (`56k`–`1.19M` in; `0.5k`–`5.4k` out) all scored **`0.000`** by exhausting their horizon before writing the `.docx` memo; crossing the synthesis cliff at `160` steps (`812k` in, `14.3k` out, `343 s`—`1.6%` of PLE's 6-hour cap) jumped discontinuously to **`0.661`**. On `fill-compaction-acceptance`, budgets scaled **`0.000` (10 st) → `0.019` (30 st) → `0.176` (160 st, `9.3×` lift)**, yielding a 2-task mean curve of **`0.000 → 0.010 → 0.419`**.

Sustaining long horizons economically depends on prefix stability and linear compaction. Because our Turn-0 dossier and progressive skill index remain invariant while older observations compress via numeric-preserving $O(W)$ sliding windows, PLE-Coder achieved **`45%–80.1%` prompt-cache hit rates** across all 52 trials (peaking at **`80.1%`** on `device-takeoff` and **`75.2%`** across `4.53M` tokens on `foundation-strategy`), reducing effective input cost by `~55%–68%`.

Finally, our trials quantify the exact remaining headroom (**Figure 3B**). Beyond ~100 steps on small models, accuracy saturates from **cross-channel provenance depth and hard-constraint closure, not turn starvation**: `+0.339` on `footing-settlement` and `+0.824` on `fill-compaction` sit inside cross-document forensics, while `+0.532` (`0.6 × 0.886`) on `roof-deck-design` sits behind `[h = 1]`. Running this empirically verified, cache-efficient harness on our configured competition backend—**`google-cloud/gemini-4-argon`** (`high` reasoning, 1M context, 65k output)—directly targets both ceilings.

<p align="center"><img src="figures/fig2_score_vs_cost.png" alt="Empirical Scaling and A/B Gains" width="100%" /><br /><em><strong>Figure 3:</strong> Left (A): Multi-task budget phase transition and cross-model overlay. Right (B): Controlled live Harbor A/B lifts across 6 mechanisms + zero-shot <code>lv-cable-sizing</code>.</em></p>
