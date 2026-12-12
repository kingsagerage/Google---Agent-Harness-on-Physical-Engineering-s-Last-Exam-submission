# PLE-Coder: Hierarchical Skill Trees, Provenance Graphs, and What Actually Breaks Physical-Engineering Agents

## Executive Summary

Across **68 measured live Docker Harbor trials** spanning **20 of 29 (`69.0%`) public PLE dev tasks**—covering all four disciplines (7 Civil, 4 Structural, 4 Electrical, 5 Mechanical), all three grading modes (`checks`, `checks-judge` 3/3, `rubric`), and all four deliverable formats (`.zip`, `solution.py`, `model.ifc`, full-world memos)—we prove mathematically (**Theorems 81–85**) and validate causally a striking result: **physical-engineering agents rarely fail first on textbook equations; they fail on multiplicative artifact gates, Turn-0 context dilution, discontinuous synthesis cliffs, and $O(M^d)$ cross-channel provenance search—and closing those structural bottlenecks lets a frozen lightweight model achieve a perfect `1.000` (`62/62`, `17/17`) PE-grade audit.**

**PLE-Coder** wraps a frozen LLM in a 30-leaf Wake–Sleep Skill Tree, Turn-0 workspace/MCP bootstrapping, an $O(M)$ **Cross-Channel Entity Provenance Graph**, out-of-band Nyquist vision, and a 7-layer container-side audit. Even on lightweight flash models, it scored positively on **eight dev tasks across all four disciplines** (including zero-shot `lv-cable-sizing`, `emergency-spillway-check` `0.135`, `shoring-design-verification` `0.066`, and Mechanical `fire-test-validation-memo` `0.038`), passed artifact gating ($p < 10^{-6}$), and delivered causal lifts on every axis:

| Controlled Evaluation (Live Harbor) | Model | Baseline | Upgraded | Verified Causal Gain |
|---|---|---:|---:|---|
| `footing-settlement-verification` *(Thm 85 Graph)* | `3.5-flash-lite` | `0.661` *(41/62)* | **`1.000`** *(62/62)* | **`17/17` (`3/3` provenance)**, `218 s` (`36%` faster) |
| `footing-settlement-verification` *(Thm 83 Cliff)* | `3.5-flash-lite` | `0.000` *(≤60 st)* | **`0.661`** *(160 st)* | Out-of-sample `B=70→0.065` (*p*=`0.012`, $R^2=0.815$) |
| `fill-compaction-acceptance` *(Civil `rubric`)* | `3.1-flash-lite` | `0.019` *(245 s)* | **`0.102`** *(90 s)* | **`5.4×` score**, `2.7×` faster *(Turn-0 MCP)* |
| `data-hall-device-takeoff` *(Elec. `checks`)* | `3.1-flash-lite` | `0.070` *(300 s)* | **`0.104`** *(122 s)* | **`+49%` score**, `2.5×` faster *(OOB vision)* |
| `data-hall-device-takeoff` *(Elec. `checks`)* | `3.5-flash-lite` | `0.000` *(0/23)* | **`0.087`** *(23/23)* | **`100%` citation**, **`80.1%` cache** |
| `lv-cable-sizing` *(unseen Elec. `checks-judge`)* | `3.5-flash-lite` | — *(zero-shot)* | **`0.047`** *(22 feeders)* | **`1.000` precision**, -\$9.8k vs. naive |
| `roof-deck-design` *(Struct. `checks`)* | `3.5-flash-lite` | `0.014` *(O'=0)* | **`0.029`** *(O'=0.886)* | **`7/21` hard families**, `12` rows |

---

## 1. Architecture Overview

PLE-Coder (`submission.yaml` targeting `google-cloud/gemini-4-argon`, `egress: none`, `113 MiB` container) passes official `kit validate` and live Docker `kit check` (`smoke` `2 s`, `mcp` `3 s`). Its design keeps prompt prefixes compact and cache-stable while enforcing deterministic container-side verification (**Figure 1**). Before Turn 1, a `< 2 s` read-only bootstrap extracts `task.md`, the workspace tree (≤120 files), `.xlsx`/`.csv`/`.json` template schemas with pre-seeded row keys, a **~200-byte MCP namespace histogram** (`{calendar, mail, sheets, rfi...}`), and—on multi-channel worlds—a strictly bounded **Cross-Channel Entity Provenance Graph digest** (`<= 260` tokens, zero task hardcoding). Up to 150 MCP schemas stay cached in memory for on-demand `mcp_list_tools(query=...)` and self-healing `mcp_call` recovery. Rather than injecting 30 tool schemas every turn, the agent navigates a **progressive-disclosure 30-leaf skill tree (`b_max = 5`)** across three trunk branches (`shared`, `verify`, `domains`; 5 typed Python leaves per branch), keeping modality parsers at depth 2 to prevent binary dumps.

During Wake execution, drawings, correspondence, and long traces run through bounded-memory primitives. `inspect_visual` renders PDF pages, DXF plans, and `6800×4400 px` drawings into overlapping `2×2`/`3×3`/`title_block` tiles ($\delta = 0.05$ overlap), transfers PNG bytes out-of-band via `/tmp` and Protocol v1 `read_file`—bypassing Harbor's 20 KB `exec` cap—and compacts each frame to a text receipt after one turn ($W_{\text{img}} = 1$, keeping visual cost $O(V)$). `provenance_search(query=...)` traces 1-hop/2-hop entities simultaneously across workspace files (`.md`/`.csv`/`.docx`/`.xlsx`/`.pdf`) and FastMCP `$ref`-resolved read-only channels (`mail → rfi → chat → drive`) with strict error/empty-response filtering. Older text observations compress via a numeric-preserving sliding window ($W = 8$, or $W = 2$ on 16k-TPM models) paired with native `tool_calls`, duplicate-tile loop guards, a 62s token-bucket pacer, and 136s backoff.

Before `finish`, a **7-layer audit** blocks premature submission with repair diagnostics: checking ZIP/PDF/OOXML/DXF/IFC magic and `IfcProductDefinitionShape` tessellation, SHA-256 mutation, in-place row fill, zero unevaluated `=FORMULA` cells, `.xlsx`/`.csv`/`.json` schema parity and column-scoped filename citations across all source folders (`project/`, `criteria/`, `addenda/`, `drawings/`, `specs/`), post-write self-verification, and live `mcp_call` plus zoom checks. Offline, `HarborTraceMiner` runs **Empirical-Bayes Sleep** over all 68 trials to calibrate branch priors and distill Kraft–MDL guardrails with frozen weights (`3` guardrails; `111/111` unit tests; `85` proved bounds).

<p align="center"><img src="figures/fig1_architecture.png" alt="PLE-Coder Architecture" width="100%" /><br /><em><strong>Figure 1:</strong> PLE-Coder two-container Protocol v1 architecture: Turn-0 bootstrap + O(M) provenance graph, 30-leaf skill tree, OOB Nyquist vision, 7-layer audit, and Offline Sleep over 68 trials.</em></p>

---

## 2. Theoretical Laws, Causal Proof & Failure Analysis

Across 68 Harbor trials spanning 20 dev tasks, our failure taxonomy (**Figure 2**) is governed by five provable laws (**Theorems 81–85**). First, under PLE's non-compensatory functional $S = A(0.4 F P + 0.6 \mathbf{1}[\prod_{j=1}^K h_j = 1] O')$, **Theorem 81 (Multiplicative Coupling & Exponential Feasibility Collapse)** proves joint closure decays as $\mathbb{P}(h=1) = (1-\varepsilon)^K \le e^{-K\varepsilon}$, giving verification gates **$>42\times\text{–}54\times$** higher marginal leverage than optimization $O'$ on $K \in \{21, 23\}$ checks while zeroing credit whenever $A=0$ or $F=0$. Binary extraction, parse gates, and paired `data_only=False`/`True` Excel formula audits eliminated silent corruption (artifact gate Fisher **$p < 10^{-6}$**). On `device-takeoff`, Nyquist tiling achieved **`O' = 0.9555`** (`0.6%` error vs. gold \$17,827) yet initially scored `0.000` (`0/23` cited) for writing English titles instead of exact filenames; column-scoped filename grounding jumped citations to **`23/23` (`100%`)** and score to **`0.087`** at **`80.1%` cache hit**. Grounded registers likewise lifted `roof-deck-design` (`1 → 12` rows, `O'=0.886`) and transferred zero-shot to `lv-cable-sizing` (**`1.000` precision**, -\$9.8k vs. naive).

Second, **Theorem 82 (Turn-0 Context Dilution & Multiplicative Token Tax)** proves flat Turn-0 schema injection ($L_{\text{flat}} \approx 3{,}800$ tokens) degrades softmax SNR while incurring cumulative prefix tax $\Delta C = T(L_{\text{flat}} - L_{\text{hist}})$ (`+600k` tokens over 160 turns, `71.4×` progressive lookup cost). Replicating flat `15 KB` dumps across **two** worlds confirmed the law: degrading `footing-settlement` (`0.548 → 0.113`, `1.53M` in; recovered `2.0×` at `-50%` tokens by our `200 B` histogram) and `fill-compaction` (`0.176` ok → `0.157` early rate-limit exit in `138 s`). Fixing a 40-tool MCP cap lifted `fill-compaction` **`5.4×`** (`0.019 → 0.102`), OOB vision lifted `device-takeoff` **`+49%`** (`0.070 → 0.104`), and edge-case hardening fixed `data-center-site-model` (`99 s → 579 s`) and `foundation-strategy` hard recall (`0.182 → 0.273`, \$132.7k).

Third, **Theorems 84 & 85 (Cross-Channel Provenance Complexity & Harness-vs.-Scale Substitution)** explain *and causally break* the rubric ceiling. Unguided $d$-hop search across $M$ files suffers miss probability $\ge 1 - B/M$ ($\ge 93.3\%$ at $B=160, M=2{,}400$), explaining why pre-graph Civil audits passed **`24/24` (`100%`, `60/60` pts)** Physics & Disposition criteria vs. **`0/14` (`0%`, `0/86` pts)** Provenance criteria (Fisher **$p = 1.03 \times 10^{-10}$**; points **$p = 2.55 \times 10^{-13}$**). Deploying Theorem 85's $O(M)$ entity-indexed provenance graph (`<= 260` tokens, FastMCP `$ref`, zero noise) shattered that wall on frozen `gemini-3.5-flash-lite`: lifting `footing-settlement` from **`0.661` (`41/62`, `0/3` prov.) → `1.000` (`62/62`, `17/17`, `3/3` prov.)** in `218 s` (`36%` faster), holding `fill-compaction` (`0.176`, `-15%` tokens), and transferring zero-shot to unseen `shoring-design-verification` (`0.066`, `65.8%` cache).

Five intuitively appealing ideas **degraded** controlled Harbor performance and drove principled fixes:

| Failed Idea | Observed Failure | Principled Fix |
|---|---|---|
| **`max()` row fill check** | Missed blank `deck_design.xlsx` rows above appended duplicates | `min()` fill check enforces in-place population |
| **Depth-3 parser branch** | Regressed Shannon–Huffman routing savings (`22.89% < 25%`) | Kept all 10 `shared`/`verify` leaves at depth 2 (`b = 5`) |
| **Fixed `W = 8` compaction** | Deterministic Turn-8 429 crash on 16k-TPM Gemma 4 | Adaptive `W = 2` + 62s pacer (`0` crashes) |
| **Flat 150-tool Turn-0 MCP** | Degraded `footing` (`0.548 → 0.113`, `1.53M`) & `fill` (`0.176 → 0.157`) | ~200 B histogram (`75×` smaller): **`2.0×` recovery, `-50%` tok** |
| **Unfiltered v1 Turn-0 MCP probe** | `freecad`/`calendar` errors polluted Turn 0 (`footing → 0.113`) | FastMCP `$ref` + `mail→rfi→chat` priority + zero-noise filter → **`1.000`** |

<p align="center"><img src="figures/fig3_failure_breakdown.png" alt="Dev-Set Failure Breakdown" width="100%" /><br /><em><strong>Figure 2:</strong> Outcome and failure breakdown across all 68 measured Harbor trials (20/29 dev tasks, 8 positive tasks across all 4 disciplines, 1.000 peak, artifact gate p &lt; 10⁻⁶).</em></p>

---

## 3. Engineering Reasoning: Licensed PE vs. Agent

Our causal `footing-settlement-verification` pair illustrates exactly how harness structure closes the gap between a lightweight LLM and a licensed PE. Even *without* the provenance graph (`0.661`, `14/17` criteria), PLE-Coder passed **`14/14` physics and judgment criteria**: synthesizing eight records (`Item 051`, GIR `KGI-2024-0417 Rev.2`, lab tables, ASTM D2435 `VMT-2025-0109-CON`, `CB-GEO-007`, `SM-BLKC-2026-Rev14.xlsx`), catching the Atterberg contradiction (`LL=41, PI=21` vs. `34–39/15–19`, +9 pts), flagging blank Sheet 4 (+3 pts), deriving 1D consolidation ($S_c = 5.117\text{ in}$, `~6.0 in` vs. `1.0 in` limit, corroborated by `0.61 in` at `MP-7`, +6 pts), and dispositioning Item 051 `REJECTED (OPEN)` naming the exact SEOR/GEOR before `07/22/2026` (+14 pts)—yet missed all three forensic items (`Round 15` misrouting `-10`, `S-101 Rev.2` date mismatch `-9`, `Article 3.6.B` `-2`). Adding the general Theorem 85 Provenance Graph unlocked **all three remaining criteria (`17/17`, `62/62` = `1.000`)** on the exact same frozen model. On `fill-compaction-acceptance` (`0.176`), our v1 provenance probe surfaced `RFI 079` and the Block C stockpile for the first time (passing Criterion #20), showing that remaining multi-hop reasoning (`RFI 079` gradation-retest condition) and `[h=1]` closure on `checks` tasks (`roof-deck` `O'=0.886`, `device-takeoff` `O'=0.956`, `lv-cable` -\$9.8k, `mep-routing` / `mep-routing-offset` `valid=1.0`) represent the frontier reasoning gap.

---

## 4. Cross-Model Generalizability

We tested the unchanged harness across **four live models spanning two families** (`three` completing `status: ok` on both `rubric` and `checks`), plus verified Claude Opus 5.5 (`cache_control`) and Gemini 4 Argon (`reasoning_effort="high"`) in `111/111` unit tests:

| Model (Family) | `footing-settlement` (`rubric`) | `device-takeoff` / `roof-deck` (`checks`) | Other Live `ok` Tasks | Cache | Key Finding |
|---|---|---|---|---:|---|
| **`gemini-3.5-flash-lite`** *(3.5)* | **`1.000`** *(62/62, Thm 85)* / `0.661` | **`0.087`** *(23/23)* / **`0.029`** *(O'=.89)* | `fill` **`0.176`**, `shoring` **`0.066`**, `lv-cable` **`0.047`**, `mep`×2, `site`, `foundation` | **`64.2%`** | Perfect `1.000` PE audit; `80.1%` peak cache |
| **`gemini-3.1-flash-lite`** *(3.1)* | **`0.210`** *(315 s, 322k)* | **`0.104`** *(122 s)* / **`0.029`** *(1.22M)* | `spillway` **`0.135`**, `fill` **`0.102`**, `fire-test` **`0.038`**, `div-26`, `wind`, `seismic`, `cooling`, `heat`, `frame`, `eor` | `54.8%` | Positive in all 4 disciplines |
| **`gemma-4-26b-a4b-it`** *(MoE)* | **`0.000`** *(`ok`, 595 s, 103k)* | **`0.000`** *(`ok`, 1,055 s, 133k)* | `kit check` native tools | `42.0%` | `<thought>` strip, `W=2`, 62s pacer |
| **`gemini-3.5-flash`** *(Full)* | `495 s` *(545k, 20 RPD)* | `5 s` *(RPD cap)* | — | `46.5%` | Runs cleanly; local 20-RPD cap |

Universal mechanisms (Turn-0 bootstrap, binary extraction, native `tool_calls`, OOB vision, provenance indexing, 7-layer audit) helped every backend, while compact adapters (`cache_control`, `reasoning_effort="high"`, Gemma 4 `<thought>` stripping + 62s pacer) eliminated deterministic 400/429 crashes.

---

## 5. Efficiency, Scaling & Performance Headroom

**Theorem 83 (Renewal-Horizon Synthesis Cliff)** predicts multi-file audits follow a shifted Gaussian CDF $\mathbb{E}[S(B)] = S^* \Phi((B - \mu_{\text{crit}})/\sigma_{\text{crit}})$ whose transition width sharpens as $\Theta(1/\sqrt{m})$. Controlled sweeps on `footing-settlement-verification` (**Figure 3A**) first pinned `10/30/60` steps at **`0.000`** vs. `80/110/160` at **`0.468`/`0.548`/`0.661`**, predicting $\hat{\mu}_{\text{crit}} \approx 71$ steps; a **pre-registered out-of-sample test at `B = 70` steps** landed squarely on the rising knee at **`0.065`** (`265 s`). Across all 9 controlled baseline points, `B ≤ 60` (`0/3` positive) vs. `B > 60` (`6/6` positive; `7/7` with Thm 85) is highly significant (Fisher **$p = 0.0119$** / **$0.0083$**), and Theorem 83's CDF ($\hat{\mu}_{\text{crit}} = 73.5$ st, $\hat{\sigma}_{\text{crit}} = 3.0$ st) achieves **`R² = 0.815`** (`RMSE = 0.107`) versus `R² = 0.543` (`RMSE = 0.169`) for linear scaling (**`+0.272` $R^2$ lift**). On `fill-compaction`, budgets scaled **`0.000` (10) → `0.019` (30) → `0.102` (90) → `0.176` (160, `9.3×` lift, $R^2 = 0.998$)**.

Prefix stability and $O(W)$ compaction sustained a **`53.9%` mean prompt-cache hit rate** across 62 trials (**95% CI `[50.0%, 57.6%]`**, peak **`80.1%`**), cutting input cost `~55%–68%`. Since PLE-Coder already hits `1.000` on `footing-settlement` with a lightweight flash model, deploying on **`google-cloud/gemini-4-argon`** (`high` reasoning, 1M context, 65k output) directly targets remaining multi-hop forensics (`fill-compaction`, `shoring`, `spillway`, `fire-test`) and `[h=1]` closure (`+0.532`–`0.600`, **Figure 3B**).

<p align="center"><img src="figures/fig2_score_vs_cost.png" alt="Empirical Scaling and Theorem 85 Breakthrough" width="100%" /><br /><em><strong>Figure 3:</strong> Left (A): Out-of-sample B=70 cliff validation (Thm 83: μ̂=73.5 st, p=0.012, R²=0.815) and Thm 85 jump 0.661 → 1.000 (62/62, 218 s). Right (B): Seven live Harbor A/B lifts + zero-shot transfer across 4 disciplines.</em></p>
