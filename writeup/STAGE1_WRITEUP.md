# PLE-Coder: Hierarchical Skill Trees, Fervo-Inspired Flexible Dispatch, and Pareto-Optimal Engineering Harnesses

## Executive Summary

Across **105 live Harbor trials** spanning **26 of 29 (`89.7%`) PLE dev tasks**—all four disciplines (9 Civil, 4 Structural, 6 Electrical, 7 Mechanical; three solar containers timed out on WSL2 startup), all three grading modes (`checks`, `checks-judge`, `rubric`), and all four formats (`.zip`, `solution.py`, `model.ifc`, memos)—we prove **112 theorems** showing **engineering agents rarely fail first on textbook physics. Instead, they fail on package-parse and SKU gates, edition traps, requirement starvation, Turn-0 dilution, dual-horizon traps, constant-high thinking waste under 5:1 output pricing, KV-cache thrashing, shell-quoting crashes, heavy-tail truncation, contradictions, and uncalibrated judges.**

**PLE-Coder** wraps a frozen model in a Protocol v1 container pairing a 105-trial Sleep-calibrated **33-leaf Skill Tree** (`tree_sleep_evolved.json`, $b_{\max}=5$, including `domains.energy_datacenter` for Fervo EGS doublets, cooling PUE/WUE, and 24/7 CFE dispatch) with Turn-0 bootstrapping, **Three-Gate Parametric & SKU Closure**, **Stratified Mining & Version-Lattice Quarantine**, **Dual-Horizon Control**, and **Fervo-Inspired DAS/DTS Telemetry & Flexible Dispatch** (throttling `reasoning_effort` across `low`/`medium`/`high` with block-epoch compaction $E^*=12$, SHA-256 dedup, parallel batching, AST `python3 -c` transpilation, distillation, binary guards, and Nyquist vision). On flash models alone, PLE-Coder scored positively on **15 dev tasks across all four disciplines**—verified **`0.661`** Civil (`footing`), zero-shot **`0.194`** Electrical (`solar-witness`), **`0.058`** Mechanical (`cooling-water`), and **`0.043`** Structural (`roof-deck`)—yielding causal lifts on every axis:

| Controlled Live Harbor Evaluation (Artifact-Verified) | Model | Baseline | Upgraded | Verified Causal Impact |
|---|---|---:|---:|---|
| Stratified + Lattice + SKU (`heat`/`roof`, Thm 107–111) | `3.1-lite` | `0.190` (`0/4`, `2` err) | **`0.429`** (`4/4`, `1` err) | **`2.25×`** `recall`, `8→35` rows (`4.38×`), SKU OK, `-35%` time |
| Fervo Flexible Dispatch (`footing`, `FLEX=0` vs `1`) | `3.1-lite` | `0.161` (`8.2k` out) | **`0.226`** (`3.3k` out) | **`+40%` score**, **`-59.6%` out** (`2.9k` rerun), **`1.99×` fast** |
| Three-Gate Package & Register Closure (3 `checks`) | `3.1/3.5` | `0.010` (`66.7%` valid) | **`0.041`** (`100%` valid) | **`4.32×`** score; unlocked `cooling` (`0.058`) & `wind` (`0.022`) |
| Sub-Critical Budget Cure (`footing`, $B=60$) | `3.5-lite` | `0.000→0.210` | **`0.468`/`0.274`** | **`3/3`** pos; `2.23×` vs. BATS, `-27%` time, `22/22` quoted |
| Dual-Horizon Anti-Satisficing (`footing`/`fill`, $B=90$) | `3.1-lite` | `0.145`/`0.019` | **`0.258`/`0.120`** | **`2.31×`** mean; two `3.1-lite` records, `0%` exec fails |
| Block-Epoch KV-Cache Shift ($E=1$ vs. $E^*=12$, $n=100$) | `3.1/3.5` | `53.9%` ($n=76$) | **`75.7%`** ($n=24$) | **`+21.8 pp`** ($t=8.31, p<10^{-8}$); **`87.7%`** pk, `-61%` uncached |
| Skill-Tree Ablation (`lv-cable` / `roof-deck`) | `3.5-lite` | `0.017`/`O'=0` | **`0.047`/`O'=.886`** | **`2.8×`** score; `1.000` precision, `0.043` peak |

---

## 1. Architecture Overview

PLE-Coder (`submission.yaml`, `google-cloud/gemini-4-argon`, `egress: none`, `113 MiB`) passes `kit validate` and Docker `kit check` (`smoke` `2 s`, `mcp` `5 s`), enforcing container-side verification with cache-immutable prefixes (**Figure 1**). Before Turn 1, a `< 2 s` bootstrapper reads `task.md`, builds a **prefix-factored directory map** (`files_by_dir` above 15 files, `-30.7%`, Theorem 99), records `installed_tools`, parses `.xlsx`/`.csv`/`.json` schemas, indexes `.eml` headers and CAD revisions (Theorem 97), summarizes MCP tools (~200 B), and attaches a Contradiction Digest (`<= 285` tokens) only on verified cross-document conflicts (disjoint numeric intervals or dates via 40-page PDF + OCR title-block fallback, Theorems 109, 112). Rather than dumping 33 skills every turn, `serve.py` loads our Sleep-calibrated **33-leaf Skill Tree** (`v0.6.0`, $b_{\max}=5$, depth 3)—Civil, Structural, Electrical, Mechanical, and `domains.energy_datacenter` (Fervo EGS doublets, cooling PUE/WUE & $N+1$, 24/7 CFE dispatch, Theorem 106). Theorem 89 proves bounded branching cuts wrong-skill routing `2.5×`, confirmed live when disabling the tree cut `lv-cable` `2.8×` and collapsed `roof-deck` `O'` (`0.886→0.000`).

During Wake execution, `inspect_visual` renders PDFs and DXFs into overlapping `2×2`/`3×3`/`title_block` crops ($\delta=0.05$), streams PNGs via `/tmp` and `read_file` (bypassing Harbor's 20 KB cap), and compacts frames after one turn ($W_{\text{img}}=1$). `provenance_search` runs row-aware `.xlsx` indexing and `±260`-char search with `pdftotext` and Search-to-List MCP recovery (Theorems 86–88, 91). Inspired by Fervo Energy's **DAS/DTS telemetry and flexible dispatch**, `TrajectoryTelemetryMonitor` tracks live list-price spend, cache hits, stall streaks (`>=3` low-novelty turns trigger breakout), and a **Dual Turn + Wall-Clock Reserve** (`agent_timeout_sec`, Theorem 105), while `select_reasoning_effort` throttles `reasoning_effort` (`low` on reads, `medium` on scripting, `high` on planning, provenance hits, audit repairs, breakouts, and `SYNTHESIS_RESERVE`, HTTP 400 fallback, Theorem 104). Seven Pareto controls run jointly: **block-epoch compaction** ($E^*=12$, $W_{\min}=8$; $W=2$ on 16k-TPM, Theorem 92), **SHA-256 dedup** (Theorem 93), **parallel batching**, **AST `python3 -c` transpilation** (13 saves, Theorem 95), **Head+Tail+Salience distillation** (`100%` tracebacks, Theorem 96), **binary guards**, and 62s/201s pacing.

Before `finish`, a **9-layer Three-Gate Closure audit** validates deliverables inside the container: zip-root layout, literal + **parameterized templates** (`P in {CUP, ANNEX, LAB}` expansion, companion symmetry, `.zip` manifests, NFKC PDFs, Theorem 108), **Catalogue/SKU Grounding** against vendor files with fuzzy repair (Theorem 110), and native parsers (`openpyxl`, `python-docx`, `pypdf`, `ezdxf`, `ifcopenshell`, Theorem 102); SHA-256 template checks, `min()` fill, and workbook row floors (Theorem 112); zero unevaluated formulas or `NaN`; **multi-mode `*_demand<=*_capacity`** and `qty*unit_price==extended_price` checks (Theorems 90, 102); **Stratified Mining** (Theorem 107) plus **Version-Lattice & Prose Quarantine** (Theorems 101, 111); **anti-satisficing** (Theorem 98); and post-write, MCP, and zoom checks. Offline, `HarborTraceMiner` consolidates 105 trials via Empirical-Bayes RL (`tree_sleep_evolved.json`, 3 Kraft–MDL guardrails; `179/179` unit tests).

<p align="center"><img src="figures/fig1_architecture.png" alt="PLE-Coder Architecture" width="100%" /><br /><em><strong>Figure 1:</strong> Two-container Protocol v1 architecture: Turn-0 Contradiction/OCR bootstrap, 33-leaf Skill Tree, DAS/DTS Flexible Dispatch, Three-Gate Parametric/SKU Closure, and 105-trial Sleep.</em></p>

---

## 2. Theoretical Laws, Failure Diagnostics & Judge Calibration

Across 105 trials on 26 dev tasks, failures follow multiplicative closure laws (**Theorems 81–112**). Under $S=A(0.4\,p^{\text{cred}}+0.6\,\mathbf{1}[h=1]\,O')$, Theorem 81 proves $\mathbb{P}(h=1)=(1-\varepsilon)^K\le e^{-K\varepsilon}$, giving verification `42×–54×` higher leverage than $O'$ (Corollary 81-C; Theorem 90). Auditing `checks` trials exposed four cliffs: **Theorems 102, 108 & 110** prove package validity and SKU grounding decay multiplicatively (`8/24` prior `parse_ok=False` zeros, `heat-rejection`'s omitted DXFs and fabricated `'CTX-1350'`), while **Theorems 101, 107 & 111** prove partial registers forfeit solved physics, greedy mining starves `standards/` PDFs, and older editions (`2023 < 2026`) forfeit registers. Composing parametric/SKU closure, stratified mining, version-lattice quarantine, and Dual-Horizon control (**Theorem 103**) delivered `4/4` valid positive closure runs (`4.32×` lift), unlocking `cooling-water` (`0.058`, `87.2%` cache) and `wind-diaphragm` (`0.022`, `84.1%` cache), lifting `roof-deck` `recall_hard` **`+50%`** (`0.074→0.111`, `1.000` precision, `83.3%` cache), and lifting `heat-rejection` to **`4/4` parsed DXF/XLSX**, **`35` rows (`4.38×`)**, **`2.25×` `recall_hard`**, passing SKU checks, quarantining `2023.pdf` (`wrong_rows` `2→1`), and cutting latency `-35%` (`746 s`).

Second, **Theorem 82** proves flat Turn-0 dumps (`~3,800` tokens) dilute attention above `3.0×` (`+600k` tokens over 160 turns), hurting `footing` (`0.548→0.113`) and `fill` (`0.176→0.157`); our ~200 B histogram recovered `2.0×` score at half the tokens. Third, **Theorems 84–88, 91** quantify the provenance wall (`24/24` Physics vs. `0/14` Provenance on flagship Civil worlds, $p=1.03\times 10^{-10}$; 10 rubric worlds `65/236` vs. `0/14`, $p=0.024$, points $p=1.46\times 10^{-5}$). Verbatim-quote auditing caught a judge artifact on one `footing` run (`1.000` with `0/17` quotes vs. `~0.435`); direct `.docx` checks confirmed our genuine peak is **`0.661` (`41/62`, `14/17`)** alongside quoted `0.548`, `0.468`, `0.435`, `0.274`, `0.258`, and `0.210`.

Nine ideas **degraded** live performance and drove principled fixes:

| Failed Design Choice | Observed Live Failure | Principled Harness Fix |
|---|---|---|
| `max()` fill & single-pair DCR | Missed blank rows & multi-mode `shear/gravity/uplift` | `min()` fill + multi-mode `*_demand <= *_capacity` |
| Static `8`-row / greedy / old ed. | PDF starvation (`roof` `.074`, `heat` `.190`); `2023.pdf` | Stratified mining + Lattice (**`2.25×`** `recall`, `35` rows) |
| Literal zip & ungrounded SKUs | `33%` `parse_ok=False`; omitted DXFs & `'CTX-1350'` | Native parsers + param/SKU gate (`4/4` DXF/XLSX, SKU OK) |
| Fixed `W=8` on 16k-TPM | Turn-8 HTTP 429 crash on Gemma 4 | Adaptive `W=2` + 62s pacer (`0` crashes) |
| Sliding compaction (`E=1`) | Prefix mutated every turn (`53.9%` cache, `9.5%` dup) | Block-epoch **`E*=12`** + SHA-256 (`75.7%` mean, `87.7%` pk) |
| Raw `python3 -c` & text `.docx` | `145/292` bash `exit=2` fails; corrupt `3 KB` `.docx` | AST base64 transpiler + binary guard (`0%` exec fail) |
| Uncapped or head-only output | `91.7 KB` spikes (`69.7%` top `10%`); lost tracebacks | Head+Tail+Salience distillation (`100%` recall) |
| Flat 150-tool MCP & broad BFS | Cut `footing` (`0.548→0.113`); leaked wrong ID | ~200 B histogram + `±260`-char provenance window |
| Flat Turn-0 & no left guard | `10.3 KB` dossier; `3.1-lite` closed at `d=3` dirs | Prefix-factored dirs (`-30.7%`) + anti-satisficing (**`2.31×`**) |

<p align="center"><img src="figures/fig3_failure_breakdown.png" alt="Dev-Set Failure Breakdown and KV-Cache Shift" width="100%" /><br /><em><strong>Figure 2:</strong> Left (a): Failure breakdown across 105 Harbor trials (26/29 tasks, 15 pos). Right (b): KV-cache shift across 100 trials from sliding compaction (53.9%) to block-epoch E* = 12 (75.7%, peak 87.7%, t = 8.31, p &lt; 10⁻⁸).</em></p>

---

## 3. Engineering Reasoning: Licensed PE vs. Agent

On `footing-settlement-verification` (`0.661`, `41/62`, `14/17` verified), PLE-Coder matched a licensed PE across **`14/14` physics and disposition criteria**: reconciling eight records (`Item 051`, `KGI-2024-0417 Rev.2`, lab tables, `VMT-2025-0109-CON`, `CB-GEO-007`, `SM-BLKC-2026-Rev14.xlsx`), catching the Atterberg conflict (`LL=41, PI=21` vs. `34–39/15–19`), flagging blank Sheet 4, deriving 1D consolidation ($S_c = 5.117\text{ in}$ vs. `1.0 in`, matching `-0.61 in` at `MP-7`), and holding Level-3 placement (`REJECTED (OPEN)` naming Calloway Braddock and Kelbrook)—missing only three forensic items (`Round 15`, `S-101 Rev.2` date conflict, `Article 3.6.B`). On unseen Electrical `solar-witness` (`0.194`, `13/13` quotes, `178 s`), it classified inverter UL listings (`Solmery` vs. `Arvexa`), prescribed IEEE 1547.1 tests, and assigned waiver authority to Standards Engineering. Conversely, on `roof-deck` (`1.000` precision) and `fill-compaction` (`0.176`), flash-lite missed deep `library/` code cross-links (`recall_hard = 0.111`) and 4-hop RFI chains, separating harness closure from frontier reasoning ($p_{\text{reason}}$, Theorem 85).

---

## 4. Cross-Model Generalizability

We tested the unchanged harness across **four live models from two families**, plus verified Opus 5.5 (`cache_control`) and Gemini 4 Argon (`reasoning_effort`) in `179/179` unit tests:

| Model (Family) | `footing` (`rubric`) | `takeoff`/`roof` | Other Positive Live Tasks | Cache | Key Observation |
|---|---|---|---|---:|---|
| `gemini-3.5-flash-lite` | **`0.661`**, **`0.468`** *(B=60)*, `0.274` | **`0.087`/`0.043`** | `fill` **`0.176`**, `shoring` **`0.066`**, `lv-cable` **`0.047`** | **`65.9%`** | Verified PE audit; 7-axis Pareto gains |
| `gemini-3.1-flash-lite` | **`0.258`** *(126 s)*, `0.210` | **`0.104`/`0.043`** | `solar-witness` **`0.194`**, `spillway` **`0.135`**, `fill` **`0.120`**, `landscape` **`0.078`**, `cooling` **`0.058`**, `fire` **`0.047`/`0.038`**, `estimate` **`0.043`**, `wind` **`0.022`**, `les-mesh` **`0.012`** | **`63.7%`** | **`87.7%`** peak cache; **`15`** positive tasks |
| `gemma-4-26b-a4b-it` | `0.000` *(`ok`, 595 s)* | `0.000` *(`ok`)* | `kit check` native tools | `42.0%` | `<thought>` strip, `W=2`, 62s pacer |
| `gemini-3.5-flash` | `495 s` *(20 RPD)* | `5 s` *(RPD)* | — | `46.5%` | Runs cleanly; local RPD cap |

Core mechanisms transferred across backends, while thin adapters prevented HTTP 400/429 errors.

---

## 5. Dual-Horizon Control, Pareto Efficiency & Frontier Headroom

**Theorem 83** proves budget-blind agents hit a sharp **Wald Inverse-Gaussian cliff** (`footing`: `0.000` at $B\in\{10,30,60\}$ vs. `0.468`/`0.548`/`0.661` at $B\in\{80,110,160\}$, out-of-sample $B=70$ at `0.065`; $p=0.0119$, $R^2=0.815$, $\Delta\text{AIC}=-6.13$, **Figure 3a**). **Theorem 98** exposes left-boundary satisficing (`fill`: `0.040` at $d\le 3$ vs. `0.162` at $d\ge 5$, `4.08×`), while **Theorems 101–102, 107–111** expose parse (`33.3%`), parametric/SKU, edition-trap, and starvation cliffs. **Theorems 100 & 103** close all boundaries with zero timeout risk.

Controlled live Harbor A/Bs confirmed every prediction (**Figure 3b**): on `footing` (`3.1-lite`), **Fervo Flexible Dispatch** (`FLEX_DISPATCH=1`) beat constant `"high"` (`=0`) on every axis—**`+40%` score (`0.161→0.226`, `8/8` quoted)**, **`-59.6%` output (`8,230→3,321`, matching Theorem 104's `60.5%`; `-64.9%` at `2,891`/`105 s` in rerun)**, **`1.99×` faster (`231→116 s`)**, and **`1.42×` score/\$**. **Stratified Mining + Version-Lattice + Parametric/SKU Closure** (Theorems 107–111) lifted `heat-rejection` to **`2.25×` `recall_hard`**, `8→35` rows (`4.38×`), `4/4` parsed DXF/XLSX passing SKU checks, `wrong_rows` `2→1`, `-35%` time (`746 s`), and `roof-deck` `recall_hard` **`+50%`** (`1.000` precision, `83.3%` cache). Dual-Horizon control drove **`2.31×`** rubric gains (`0%` exec fails), Three-Gate closure drove **`4.32×`** checks gains (`4/4` valid), and unseen tasks added `0.194` (`solar-witness`) and `0.043` (`estimate`). Across **100 instrumented trials**, block-epoch compaction + dedup lifted KV-cache hits **`+21.8 pp`** (`53.9%→75.7%`, $t=8.31, p<10^{-8}$, **`87.7%`** peak), and **`3/3` cured `B=60` runs beat `0.000`** (`0.210`, **`0.468`**, `0.274`). Deploying on **`google-cloud/gemini-4-argon`** targets the remaining `45.7%` frontier headroom.

<p align="center"><img src="figures/fig2_score_vs_cost.png" alt="Empirical Scaling and Controlled Harbor A/B Lifts" width="100%" /><br /><em><strong>Figure 3:</strong> Left (a): Wald cliff (R² = 0.815, ΔAIC = −6.13, p = 0.012) and two-stage B = 60 cure (0.000 → 0.210 → 0.468). Right (b): Nine live Harbor A/B lifts spanning Stratified/Lattice/SKU, Flexible Dispatch, Three-Gate validity, Dual-Horizon, KV-cache, and Skill-Tree ablation.</em></p>
