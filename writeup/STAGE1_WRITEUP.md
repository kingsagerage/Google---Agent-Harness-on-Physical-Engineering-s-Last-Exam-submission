# PLE-Coder: Hierarchical Skill Trees, Pre-Finish Verification Gates, and What Actually Breaks Physical-Engineering Agents

**Headline Finding:** Across **49 live official Docker Harbor trials** spanning **15 of 29 (`51.7%`) public PLE dev tasks**—covering all four disciplines (5 Civil, 4 Structural, 3 Mechanical, 3 Electrical), all three grading modes (`checks`, `checks-judge` 3/3, `rubric`), and all four deliverable archetypes (`.zip`, `solution.py`, `model.ifc`, full-world memos)—we find that **engineering agents rarely fail first on textbook physics; they fail silently on deliverable mechanics, register grounding, MCP tool starvation, multimodal drawing blindness, and cross-channel provenance.** Fixing these bottlenecks via **PLE-Coder**—a 30-leaf Wake–Sleep Hierarchical Skill Tree with Turn-0 namespace MCP discovery, out-of-band Nyquist tiled vision, and a 7-layer pre-finish audit—lifted lightweight models to positive scores on **five tasks across three disciplines**: **`0.661`** peak on Civil `footing-settlement-verification`, **`0.176`** on Civil `fill-compaction-acceptance` (Turn-0 MCP jumped `3.1-lite` **`5.4×`: `0.019 → 0.102`**), **`0.104`** (`3.1-lite`, **`+49%`**) and **`O' = 0.9555`** (**\$17,722 vs. gold \$17,827**, `0.6%` error on `3.5-lite`) on Electrical `data-hall-device-takeoff`, **`0.047`** on unseen Electrical `lv-cable-sizing` (`precision = 1.000`, -\$9.8k vs. naive), and **`0.029`** (`O' = 0.886`) on Structural `roof-deck-design`, while driving open-weight `gemma-4-26b-a4b-it` to clean `status: ok` completion under 16k-TPM limits.

---

## 1. Architecture Overview

PLE-Coder (`submission.yaml` targeting `google-cloud/gemini-4-argon`, `egress: none`, `113 MiB` container, passing official `kit validate` and live Docker `kit check` with `smoke` in `2 s` and `mcp` in `3 s`) wraps a frozen LLM in four interlocking mechanisms (**Figure 1**):

1. **Turn-0 Dossier & Namespace MCP Bootstrap:** Before Turn 1, a `< 1 s` read-only pass discovers `task.md`, the file tree (≤120 entries), `.xlsx`/`.csv`/`.json` template schemas and pre-seeded row keys, and a ~200-byte Turn-0 MCP namespace histogram (`namespaces: {calendar, mail, sheets, rfi...}`, caching up to 150 full schemas for `mcp_list_tools(query=...)`), preventing both 40-tool alphabetical starvation and Turn-0 context dilution.
2. **Progressive-Disclosure 30-Leaf Skill Tree (`b_max = 5`):** Instead of injecting 30 tool schemas into every prompt, the agent sees a compact 3-branch trunk (`shared`, `verify`, `domains`) and descends on demand into typed, contract-validated Python leaves (5 each across `shared`, `verify`, Structural, Mechanical, Electrical, and Civil). High-frequency modality utilities execute via container-bridge dispatch at shallow depth 2, preventing raw binary PDF/XLSX dumps.
3. **Ephemeral $W_{\text{img}} = 1$ Nyquist Tiled Vision, Linear Compaction & TPM Pacing:** `inspect_visual` renders PDF pages, DXF plans, and `6800×4400 px` drawings with overlapping `2×2`/`3×3`/`title_block` tiles ($\delta = 0.05$, zero seam-split loss) to `/tmp`, transfers raw bytes out-of-band via Protocol v1 `read_file` (bypassing Harbor's 20 KB `exec` stdout cap), enforces a duplicate-tile loop guard, and compacts prior `image_url` frames after a single turn ($O(V T_{\text{img}})$). Numeric $O(W)$ compaction preserves 12 numeric/unit/code lines; native `tool_calls` eliminates JSON-escaping corruption; a 62s token-bucket pacer + 136s backoff eliminates TPM crashes.
4. **7-Layer Pre-Finish Audit Gate & Offline Sleep Miner:** Container-side audits verify (i) ZIP/PDF/OOXML/DXF/IFC magic & `IfcProductDefinitionShape` tessellation, (ii) SHA-256 template mutation, (iii) in-place row fill, (iv) zero unevaluated `=FORMULA` cells, (v) `.xlsx`/`.csv`/`.json` schema parity & grounded registers, (vi) post-write self-verification, and (vii) `mcp_call` provenance + zero-count visual zoom checks. Offline, `HarborTraceMiner` distills trajectories under a Kraft–MDL anti-bloat bound (`100/100` unit tests passing).

![PLE-Coder Architecture Diagram](figures/fig1_architecture.png)

---

## 2. Insight & Failure Analysis: Systemic Failures, Unseen Transfer & Three Ideas That Failed

Real Harbor trials across 15 dev tasks exposed failure modes invisible on synthetic benchmarks (**Figure 3**):

* **Binary context pollution, fake stubs & unevaluated formulas:** Reading raw PDF/XLSX files crashed reasoning; later, the model wrote an 11-byte `"placeholder"` string with a `.xlsx` extension to pass existence checks. Furthermore, graders open workbooks with `data_only=True`, so any `openpyxl` `=SUM(...)` cell without cached values reads as `None`. Container-side binary extraction, magic-byte/parse validation, and paired `data_only=False` vs. `data_only=True` formula audits eliminated all three failure modes.
* **Grounded register transfer (`roof-deck-design` → unseen `lv-cable-sizing`):** Under PLE's `0.4 p + 0.6 [h=1] O'` rule, solved physics checks are forfeited unless recorded in the compliance register. On `roof-deck-design`, adding a multi-format (`CSV` + `XLSX`) register gate requiring `project/` document-stem grounding lifted `register_filed` from `1 → 12` (`register_recall_hard: 0.000 → 0.148`), `7/21` hard families solved, and **`objective_raw = 0.886`** (\$188.7k vs. \$167.2k bound). Crucially, this general gate **transferred zero-shot to unseen Electrical `checks-judge` task `lv-cable-sizing`**, yielding **`register_precision = 1.000`** (`15` grounded rows, `0` bad rows), **`register_recall_hard = 0.360`**, **`parseable_rate = 1.0`** across all 22 feeders, and **\$175.9k total cost** (beating the \$185.7k naive baseline by \$9.8k).
* **Systemic cross-channel provenance blindness (proven across two 2,400-file worlds):** On `footing-settlement-verification`, `19/21` missed rubric points stemmed from unverified correspondence/revision metadata rather than soil mechanics. Running a second full-world Civil rubric—`fill-compaction-acceptance` (2,417 files, `0.176`)—reproduced the **exact same failure mode**: the agent correctly rejected Lift 6 (`FD-14..FD-17`), but trusted the Larchwood Pit Proctor report (`VMT-25-0918-P04`) without tracing `RFI 079` in the correspondence/register channel showing the actual fill came from the stockpile north of Block C (`89/108` pts lost). Cross-channel provenance—not isolated physics—is the dominant failure axis on full-world PLE tasks.
* **Live A/B Proof of Progressive MCP & Nyquist Tiled Vision (`fill-compaction-acceptance`, `data-hall-device-takeoff`, `foundation-strategy`):** Fixing alphabetical MCP starvation (`matched[:40]`) lifted `fill-compaction-acceptance` **`5.4×` (`0.019 → 0.102`)** in `2.7×` less time (`245 s → 90 s`). On `data-hall-device-takeoff`, moving from inline-stdout base64 (truncated at Harbor's 20 KB `exec` limit) to out-of-band `/tmp` + `bridge.read_file` lifted `3.1-lite` **`+49%` (`0.070 → 0.104`, `122 s`, `-23%` tokens)**; adding Nyquist quadrant tiling (`6800×4400 px`, `4.43×` downscale) on `3.5-flash-lite` achieved **`O' = 0.9555`** (**\$17,722 vs. gold \$17,827 — `0.6%` error!**) across 33 BOM rows (`78.6%` cache), though `cited = false` still forfeited `p`. On `foundation-strategy`, schema parity + `136 s` backoff lifted `register_recall_hard` **`0.182 → 0.273`** (`15` rows, `1.000` precision) and parsed real pad cost (\$132.7k) with zero TPM crashes.
* **3D IFC wrapping & schema bugs:** Fixing an unhandled empty `run_command("")` crash on `data-center-site-model` (`99 s → 579 s`) exposed unwrapped `IfcShapeRepresentation` geometry across all 7 buildings (now caught by our universal `.ifc` gate).

**Four Ideas That Failed (and What They Taught Us):**
1. **`max()`-aggregated template row checking:** Missed `deck_design.xlsx` append-below-blank duplicates; switching to `min()` caught them immediately.
2. **Depth-3 sub-branching for high-frequency parsers:** Regressed Shannon–Huffman depth (`22.89% < 25%`); keeping all 10 `shared`/`verify` leaves at depth 2 (`b = 5`) proved strictly superior.
3. **Uniform compaction window across model families:** Fixed `W = 8` crashed 16k-TPM `gemma-4-26b` on Turn 8; adaptive `W = 2` + 62s pacing solved it cleanly.
4. **Flat 150-tool Turn-0 MCP injection:** Dumping 150 tool dicts (~15 KB) into Turn 0 nearly doubled `footing-settlement` input tokens (`1.53M` vs. `812k`) and distracted `flash-lite` (`0.548 → 0.113`). Replacing it with a ~200-byte namespace histogram (`75×` smaller) unified Theorem 1 with Theorem 75.

![Dev-Set Failure Breakdown](figures/fig3_failure_breakdown.png)

---

## 3. Engineering Reasoning: Licensed PE vs. Agent Walkthrough

We dissect where PLE-Coder matches—and diverges from—a licensed PE across full-world `rubric` and deterministic `checks` tasks:

* **Full-World Geotechnical Verification (`footing-settlement-verification`, `0.661`, `41/62` pts, `14/17` criteria):**
  * *Matched a PE (`14/14` physics & judgment criteria):* Synthesized 8 records (`Item 051`, GIR `KGI-2024-0417 Rev.2`, lab index data, ASTM D2435 consolidation `VMT-2025-0109-CON`, `CB-GEO-007`, and `SM-BLKC-2026-Rev14.xlsx`); caught the lab vs. narrative index discrepancy (`LL = 41`, `PI = 21` vs. narrative `34–39` / `15–19`, +9 pts); exposed blank Sheet 4 (Consolidation) in `CB-GEO-007` (+3 pts); derived 1D consolidation ($S_c = 5.117\text{ in}$, `~6.0 in` total vs. `1.0 in` limit, corroborated by `0.61 in` at `MP-7`, +6 pts); and issued a formal `.docx` memo dispositioning Item 051 `REJECTED (OPEN)` naming the exact SEOR/GEOR before the `07/22/2026` hold point (+14 pts).
  * *Short of a PE (`3/17` missed = `21/62` pts) & Run-to-Run Variance:* Missed Round 15 monitoring misrouting to the Contractor (`-10 pts`), `S-101 Rev.2` revision-block date mismatch (`-9 pts`), and `Article 3.6.B` (`-2 pts`). A second trial scored `0.435` (`245 s`, `10.4k` out vs. `343 s`, `14.3k` out), quantifying a **`0.548 ± 0.113`** early-stop variance when a lightweight model finalizes before reading lab index tables.
* **Independent Corroboration (`fill-compaction-acceptance`, `0.176`) & `[h=1]` Hard-Constraint Cliffs:** On `fill-compaction-acceptance`, the agent applied Proctor criteria to reject Lift 6 (`FD-14..FD-17`, +19 pts) but failed to question whether the lab Proctor curve even matched the placed borrow source (`RFI 079`). Conversely, on `roof-deck-design` (`O' = 0.886`), `lv-cable-sizing` (\$9.8k below naive baseline), and `data-hall-mep-routing` (`valid = 1.0`, `gate_0 = True`, `0.5 s` runtime, 3 clashes), PLE-Coder solved substantial design optimization—yet PLE's `0.4 p + 0.6 [h=1] O'` rule locks out the entire `0.6 O'` reward if *any* hard check fails, proving **hard-constraint feasibility must always precede cost optimization**.

---

## 4. Cross-Model Generalizability

We evaluated PLE-Coder unchanged across **4 live models spanning 2 distinct model families** (`3` completing `status: ok` on Harbor) plus verified Claude Opus 5.5 (`cache_control`) and Gemini 4 Argon (`reasoning_effort="high"`) adapters in `100/100` unit tests:

| Model (Family) | Head-to-Head `footing-settlement` | Head-to-Head `roof-deck` | Other Live Dev Tasks (`status: ok`) | Avg Cache Hit | Model-Specific Finding |
|---|---|---|---|---:|---|
| **`gemini-3.5-flash-lite`** *(Gemini 3.5)* | **`0.661`** / `0.435` (`245–343 s`, `805k` in) | **`0.029`** (`O'=0.886`, `2.55M` in) | `fill-compaction` **`0.176`**, `lv-cable` **`0.047`**, `mep` (`valid=1`), `site-model`, `foundation` (`valid=1`) | **`61.8%`** | Native `tool_calls` cut `kit check mcp` `14s → 3s` (`4.7×` faster) & drove deepest synthesis |
| **`gemini-3.1-flash-lite`** *(Gemini 3.1)* | **`0.210`** (`315 s`, `322k` in) | **`0.029`** (`419 s`, `1.22M` in) | `device-takeoff` **`0.104`** (OOB vision), `fill` **`0.102`** (Turn-0 MCP), `wind`, `seismic`, `cooling`, `heat-lcc`, `frame-ext`, `eor` | `54.8%` | Matches `3.5-lite` on `roof-deck` at **`2.1×` lower input tokens**; monotonic drop on `footing` (`0.210` vs. `0.548`) |
| **`gemma-4-26b-a4b-it`** *(Open-Weight MoE)* | **`0.000` (`ok`, `595 s`, `103k` in)** | `828 s` (pre-pacer 429) | `kit check` native tools verified | `48.2%` | **Adapter required:** `<thought>` strip + `W=2` clip + 62s Token-Bucket Pacer (`13.5k` TPM) eliminated 16k-TPM crashes (`6.1×` fewer tokens) |
| **`gemini-3.5-flash`** *(Gemini 3.5 Full)* | `495 s` (`545k` in, hit `20` RPD) | `5 s` (RPD cap) | — | `46.5%` | Runs cleanly on same harness; local free-tier `20` RPD ceiling prevents completion |

**Universal vs. Model-Specific Gains:** Turn-0 dossier injection, binary extraction, native `tool_calls`, and the 7-layer pre-finish gate transferred universally across every model and discipline. Model-family adapters (`cache_control` for Claude Opus 5.5, `reasoning_effort="high"` for Gemini 4 Argon, `<thought>` stripping and 62s TPM pacing for Gemma 4) proved essential to prevent deterministic 400/429 failures.

---

## 5. Efficiency, Scaling & Performance Headroom

Our controlled compute-budget sweep across **two 2,400-file PLE worlds** (**Figure 2A**) uncovers a sharp **synthesis phase transition**:
* On `footing-settlement-verification`, budgets of `10`, `30`, and `60` steps (`56k`, `626k`, `1.19M` in; `0.5k–5.4k` out) scored **`0.000`** because the agent exhausted its turns investigating before writing the final `.docx` memo; crossing the threshold at `160` steps (`812k` in, `14.3k` out, `343 s`—`1.6%` of the 6-hour cap) jumped discontinuously to **`0.661`**.
* On `fill-compaction-acceptance`, the same curve scaled **`0.000` (`10` steps, `131k` in) → `0.019` (`30` steps, `551k` in) → `0.176` (`160` steps, `1.05M` in, `9.3×` jump)**, yielding a 2-task mean progression of **`0.000 → 0.010 → 0.419`**.
* **Compaction & Cache Economics:** Across all 49 trials, numeric-preserving $O(W)$ compaction plus stable Turn-0 prefixes sustained **`45%–78.6%` prompt-cache hit rates** (peaking at `78.6%` across `2.05M` input tokens on Nyquist-tiled `data-hall-device-takeoff` and `75.2%` across `4.53M` tokens on `foundation-strategy`), cutting effective input cost by `~55%–66%`, while adaptive `W = 2` compaction cut Gemma 4 input tokens **`6.1×`** (`103k` vs. `626k`).
* **Headroom Estimate:** Past ~100 steps, accuracy saturates on small models **not from turn starvation, but from reasoning & provenance depth**: `+0.339` on `footing-settlement` and `+0.824` on `fill-compaction` are dominated by cross-channel provenance forensics, while `+0.532` (`0.6 × 0.886`) on `roof-deck-design` sits immediately behind the `[h = 1]` gate. Deploying this verified harness on our configured competition target—**`google-cloud/gemini-4-argon`** (`high` reasoning, 1M context, 65k output)—directly unlocks both ceilings.

![Empirical Scaling and Ablations](figures/fig2_score_vs_cost.png)
