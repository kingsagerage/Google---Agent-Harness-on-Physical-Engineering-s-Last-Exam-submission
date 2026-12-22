# PLE-Coder: Hierarchical Skill Trees, Fervo-Inspired Flexible Dispatch, and Pareto-Optimal Engineering Harnesses

## Executive Summary

Across **107 live Harbor trials** spanning **26/29 (`89.7%`) PLE dev tasks**—all four disciplines (9 Civil, 4 Structural, 6 Electrical, 7 Mechanical; three solar containers timed out on WSL2 startup), all three grading modes (`checks`, `checks-judge`, `rubric`), and all four formats (`.zip`, `solution.py`, `model.ifc`, memos)—we prove **115 theorems**: **engineering agents rarely fail first on textbook physics; they fail on parse, zip-wrapper, and SKU gates, edition and precision traps, requirement starvation, Turn-0 dilution, dual-horizon traps, constant-high thinking under 5:1 output pricing, KV-cache thrashing, shell-quoting crashes, truncation, cross-unit contradictions, and uncalibrated judges.**

**PLE-Coder** wraps a frozen model in a Protocol v1 container pairing a 107-trial Sleep-calibrated **33-leaf Skill Tree** (`tree_sleep_evolved.json`, $b_{\max}=5$, including `domains.energy_datacenter` for Fervo EGS, PUE/WUE cooling, 24/7 CFE) with Turn-0 bootstrapping, **OOD Schema & Precision Closure** (open-vocabulary SI contradictions, dynamic sheets/templates/DXFs, `<w:tr>` `.docx` quarantine, precision gating), **Stratified Mining & Version-Lattice Quarantine**, **Dual-Horizon Control**, and **Fervo-Inspired DAS/DTS & Flexible Dispatch** (`low`/`medium`/`high` `reasoning_effort`, block-epoch $E^*=12$, SHA-256 dedup, parallel batching, AST `python3 -c` transpilation, distillation, binary guards, Nyquist vision). On flash models alone, PLE-Coder scored positively on **15 dev tasks across all four disciplines**—verified **`0.661`** Civil (`footing`), **`0.194`** Electrical (`solar-witness`), **`0.058`** Mechanical (`cooling-water`), **`0.043`** Structural (`roof-deck`):

| Controlled Live Harbor Evaluation (Artifact-Verified) | Model | Baseline | Upgraded | Verified Causal Impact |
|---|---|---:|---:|---|
| OOD Precision & Schema (`wind`/`heat`, Thm 113–115) | `3.1-lite` | `0.583` (`5` err) | **`1.000`** (`0` err) | **`+41.7 pp` prec**, `3/3` `LifeCycleCost`, `78.4%` kv |
| Stratified + Lattice + SKU (`heat`/`roof`, 107–111) | `3.1-lite` | `0.190` (`0/4`, `2` err) | **`0.429`** (`4/4`, `1` err) | **`2.25×`** `rec`, `8→35` rows, SKU OK, `-35%` time |
| Fervo Flexible Dispatch (`footing`, `FLEX=0` vs `1`) | `3.1-lite` | `0.161` (`8.2k` out) | **`0.226`** (`3.3k` out) | **`+40%` score**, **`-59.6%` out** (`2.9k` rerun), **`1.99×` fast** |
| Three-Gate Closure (3 `checks`) | `3.1/3.5` | `0.010` (`66.7%` valid) | **`0.041`** (`100%` valid) | **`4.32×`** score; unlocked `cooling` (`.058`), `wind` (`.022`) |
| Sub-Critical Budget Cure (`footing`, $B=60$) | `3.5-lite` | `0.000→0.210` | **`0.468`/`0.274`** | **`3/3`** pos; `2.23×` vs. BATS, `-27%` time, `22/22` quoted |
| Dual-Horizon Anti-Satisficing (`footing`/`fill`, $B=90$) | `3.1-lite` | `0.145`/`0.019` | **`0.258`/`0.120`** | **`2.31×`** mean; two `3.1-lite` records, `0%` exec fails |
| KV-Cache Shift ($E=1$ vs. $E^*=12$, $n=102$) | `3.1/3.5` | `53.9%` ($n=76$) | **`75.6%`** ($n=26$) | **`+21.7 pp`** ($t=8.59, p<10^{-8}$); **`87.7%`** pk, `-61%` uncached |
| Skill-Tree Ablation (`lv-cable` / `roof-deck`) | `3.5-lite` | `0.017`/`O'=0` | **`0.047`/`O'=.886`** | **`2.8×`** score; `1.000` precision, `0.043` peak |

---

## 1. Architecture Overview

PLE-Coder (`submission.yaml`, `google-cloud/gemini-4-argon`, `egress: none`, `113 MiB`) passes `kit validate` and Docker `kit check` (`smoke` `2 s`, `mcp` `4 s`), enforcing container-side verification with cache-immutable prefixes (**Figure 1**). Before Turn 1, a `<2 s` bootstrapper reads `task.md`, builds a **prefix-factored directory map** (`files_by_dir`, `-30.7%`, Thm 99), records `installed_tools`, parses `.xlsx`/`.csv`/`.json` schemas, indexes `.eml` headers and CAD revisions (Thm 97), summarizes MCP tools (~200 B), and attaches a Contradiction Digest (`<=285` tokens) only on verified conflicts via an **Open-Vocabulary SI Engine** across 45+ SI/Imperial units (`°C`/`°F`, `psi`/`MPa`, zero whitelists) plus 40-page PDF and OCR fallback (Thms 109, 112–113). `serve.py` loads our **33-leaf Skill Tree** (`v0.6.0`, $b_{\max}=5$, depth 3)—Civil, Structural, Electrical, Mechanical, `domains.energy_datacenter` (Thm 106). Theorem 89 proves bounded branching cuts misrouting `2.5×`, confirmed live when disabling it cut `lv-cable` `2.8×` and collapsed `roof-deck` `O'` (`0.886→0.000`).

During Wake, `inspect_visual` renders PDFs/DXFs into `2×2`/`3×3`/`title_block` crops ($\delta=0.05$), streams PNGs via `/tmp` and `read_file`, and compacts frames after one turn ($W_{\text{img}}=1$). `provenance_search` runs row-aware `.xlsx` indexing and `±260`-char search with `pdftotext` and Search-to-List MCP recovery (Thms 86–88, 91). Following Fervo Energy's **DAS/DTS & flexible dispatch**, `TrajectoryTelemetryMonitor` tracks spend, cache, stalls (`>=3` turns trigger breakout), and a **Dual Turn + Wall-Clock Reserve** (Thm 105), while `select_reasoning_effort` throttles `reasoning_effort` (`low` reads, `medium` scripting, `high` planning/provenance/audit/reserve, HTTP 400 fallback, Thm 104). Seven Pareto controls run jointly: **block-epoch compaction** ($E^*=12$, $W_{\min}=8$; $W=2$ on 16k-TPM, Thm 92), **SHA-256 dedup** (Thm 93), **parallel batching**, **AST `python3 -c` transpilation** (13 saves, Thm 95), **Head+Tail+Salience distillation** (`100%` tracebacks, Thm 96), **binary guards**, and 62s/201s pacing.

Before `finish`, a **9-layer Three-Gate audit** validates deliverables inside the container with zero task literals: zip-root layout (catching `output/` wrappers), literal + **parameterized templates** (`P in {CUP, ANNEX, LAB}`, companion symmetry, `.zip` manifests, NFKC PDFs, Thm 108), **Catalogue/SKU Grounding** with fuzzy repair (Thm 110), **Schema-Induced Closure** (prompt-named `.xlsx` sheets, `.docx` headings & `FROM`/`TO`/`CC`, non-null DXF fields, Thm 114), and native parsers (`openpyxl`, `python-docx`, `pypdf`, `ezdxf`, `ifcopenshell`, Thm 102); SHA-256 templates, `min()` fill, row floors (Thm 112); zero unevaluated formulas/`NaN`; **multi-mode `*_demand<=*_capacity`** (Thms 90, 102); **Stratified Mining** (Thm 107), **Version-Lattice & `<w:tr>` Word Quarantine** (Thms 101, 111, 115), **Precision-Preserving Register Gating** (blocking `task.md`/placeholder filler to protect `0.60`, Thm 115); **anti-satisficing** (Thm 98); and post-write, MCP, and zoom checks. Offline, `HarborTraceMiner` consolidates 107 trials via Empirical-Bayes RL (`tree_sleep_evolved.json`, 3 Kraft–MDL guardrails; `185/185` tests across 4 unseen OOD domains).

<p align="center"><img src="figures/fig1_architecture.png" alt="PLE-Coder Architecture" width="100%" /><br /><em><strong>Figure 1:</strong> Two-container Protocol v1 architecture: Turn-0 Open-Vocab SI/OCR bootstrap, 33-leaf Skill Tree, DAS/DTS Flexible Dispatch, Three-Gate OOD Closure, and 107-trial Sleep.</em></p>

---

## 2. Theoretical Laws, Failure Diagnostics & Judge Calibration

Across 107 trials on 26 dev tasks, failures follow multiplicative closure laws (**Theorems 81–115**). Under $S=A(0.4\,p^{\text{cred}}+0.6\,\mathbf{1}[h=1]\,O')$, Theorem 81 proves $\mathbb{P}(h=1)=(1-\varepsilon)^K\le e^{-K\varepsilon}$, giving verification `42×–54×` higher leverage than $O'$ (Corollary 81-C; Thm 90). Auditing `checks` trials exposed five cliffs: **Theorems 102, 108, 110 & 114** prove validity, schema compliance, and SKU grounding decay multiplicatively (`8/24` prior `parse_ok=False` zeros, omitted DXFs, `'CTX-1350'`, `GPMTOTAL=None`, `output/` zip-wrappers), while **Theorems 101, 107, 111 & 115** prove partial registers forfeit solved physics, greedy mining starves `standards/` PDFs, older editions (`2023 < 2026`) forfeit registers, and filler breaches the `0.60` precision floor. Composing these gates delivered `4/4` valid closure runs (`4.32×` lift), unlocking `cooling-water` (`0.058`, `87.2%` cache) and `wind-diaphragm` (`0.022`, `84.1%` cache), lifting `roof-deck` `recall_hard` **`+50%`** (`.074→.111`, `1.000` prec, `83.3%` cache), lifting `wind-diaphragm` precision **`0.583→1.000`** (`5→0` err, **`+41.7 pp`**), and driving `heat-rejection` to **`4/4` parsed DXF/XLSX**, **`35` rows (`4.38×`)**, **`2.25×` `recall_hard`**, SKU pass, `3/3` `LifeCycleCost` sheets (`>=40` rows), and `-35%` time (`746 s`).

Second, **Theorem 82** proves flat Turn-0 dumps (`~3.8k` tokens) dilute attention above `3.0×` (`+600k` over 160 turns), hurting `footing` (`.548→.113`) and `fill` (`.176→.157`); our ~200 B histogram recovered `2.0×` score at half the tokens. Third, **Theorems 84–88, 91** quantify the provenance wall (`24/24` Physics vs. `0/14` Provenance on Civil, $p=1.03\times 10^{-10}$; 10 rubric worlds `65/236` vs. `0/14`, $p=0.024$, points $p=1.46\times 10^{-5}$). Verbatim-quote auditing caught a judge artifact on one `footing` run (`1.000`, `0/17` quotes vs. `~0.435`); direct `.docx` checks confirmed our genuine peak is **`0.661` (`41/62`, `14/17`)** plus quoted `0.548`, `0.468`, `0.435`, `0.274`, `0.258`, and `0.210`.

Nine ideas **degraded** live performance and drove principled fixes:

| Failed Design Choice | Observed Live Failure | Principled Harness Fix |
|---|---|---|
| `max()` fill & single-pair DCR | Missed blank rows & multi-mode `shear/gravity/uplift` | `min()` fill + multi-mode `*_demand <= *_capacity` |
| Static `8`-row / filler / old ed. | PDF starvation (`roof` `.074`, `heat` `.190`); `wind` `.583` | Stratified + Lattice + Prec (`2.25×` `rec`, `1.000` prec) |
| Literal zip & ungrounded SKUs | `33%` parse fail; `output/` wrap, omitted DXF, `'CTX-1350'` | Native parsers + schema/SKU/root (`4/4` DXF/XLSX, `3/3` tabs) |
| Fixed `W=8` on 16k-TPM | Turn-8 HTTP 429 crash on Gemma 4 | Adaptive `W=2` + 62s pacer (`0` crashes) |
| Sliding compaction (`E=1`) | Prefix mutated every turn (`53.9%` cache, `9.5%` dup) | Block-epoch **`E*=12`** + SHA-256 (`75.6%` mean, `87.7%` pk) |
| Raw `python3 -c` & text `.docx` | `145/292` bash `exit=2`; corrupt `3 KB` `.docx` | AST base64 transpiler + binary guard (`0%` fail) |
| Uncapped or head-only output | `91.7 KB` spikes (`69.7%` top `10%`); lost tracebacks | Head+Tail+Salience distillation (`100%` recall) |
| Flat 150-tool MCP & broad BFS | Cut `footing` (`0.548→0.113`); leaked wrong ID | ~200 B histogram + `±260`-char provenance window |
| Flat Turn-0 & no left guard | `10.3 KB` dossier; `3.1-lite` closed at `d=3` dirs | Prefix-factored dirs (`-30.7%`) + anti-satisficing (**`2.31×`**) |

<p align="center"><img src="figures/fig3_failure_breakdown.png" alt="Dev-Set Failure Breakdown and KV-Cache Shift" width="100%" /><br /><em><strong>Figure 2:</strong> Left (a): Failure breakdown across 107 Harbor trials (26/29 tasks, 15 pos). Right (b): KV-cache shift across 102 trials from sliding compaction (53.9%) to block-epoch E* = 12 (75.6%, peak 87.7%, t = 8.59, p &lt; 10⁻⁸).</em></p>

---

## 3. Engineering Reasoning: Licensed PE vs. Agent

On `footing-settlement-verification` (`0.661`, `41/62`, `14/17` verified), PLE-Coder matched a licensed PE on **`14/14` physics and disposition criteria**: reconciling eight records (`Item 051`, `KGI-2024-0417 Rev.2`, lab tables, `VMT-2025-0109-CON`, `CB-GEO-007`, `SM-BLKC-2026-Rev14.xlsx`), catching the Atterberg conflict (`LL=41, PI=21` vs. `34–39/15–19`), flagging blank Sheet 4, deriving 1D consolidation ($S_c = 5.117\text{ in}$ vs. `1.0 in`, matching `-0.61 in` at `MP-7`), and holding Level-3 placement (`REJECTED (OPEN)`, Calloway Braddock, Kelbrook)—missing only three forensic items (`Round 15`, `S-101 Rev.2` date conflict, `Article 3.6.B`). On unseen `solar-witness` (`0.194`, `13/13` quotes, `178 s`), it classified UL listings (`Solmery` vs. `Arvexa`), prescribed IEEE 1547.1 tests, and assigned waiver authority to Standards Engineering. On `roof-deck` (`1.000` prec) and `fill-compaction` (`0.176`), flash-lite missed deep `library/` cross-links (`recall_hard = 0.111`) and 4-hop RFI chains, separating closure from frontier reasoning ($p_{\text{reason}}$, Thm 85).

---

## 4. Cross-Model Generalizability

We tested the unchanged harness across **four live models from two families**, plus Opus 5.5 (`cache_control`), Gemini 4 Argon (`reasoning_effort`), and 4 unseen OOD domains (Substation MVA, Geothermal `°C`/`°F`, Cleanroom `dBA`, Bridge `psi`/`MPa`) in `185/185` tests:

| Model (Family) | `footing` (`rubric`) | `takeoff`/`roof` | Other Positive Live Tasks | Cache | Key Observation |
|---|---|---|---|---:|---|
| `gemini-3.5-flash-lite` | **`0.661`**, **`0.468`** *(B=60)*, `0.274` | **`0.087`/`0.043`** | `fill` **`0.176`**, `shoring` **`0.066`**, `lv-cable` **`0.047`** | **`65.9%`** | Verified PE audit; 7-axis Pareto gains |
| `gemini-3.1-flash-lite` | **`0.258`** *(126 s)*, `0.210` | **`0.104`/`0.043`** | `solar-witness` **`.194`**, `spillway` **`.135`**, `fill` **`.120`**, `landscape` **`.078`**, `cooling` **`.058`**, `fire` **`.047/.038`**, `estimate` **`.043`**, `wind` **`.022`**, `les-mesh` **`.012`** | **`63.7%`** | **`87.7%`** peak cache; **`15`** positive tasks |
| `gemma-4-26b-a4b-it` | `0.000` *(`ok`, 595 s)* | `0.000` *(`ok`)* | `kit check` native tools | `42.0%` | `<thought>` strip, `W=2`, 62s pacer |
| `gemini-3.5-flash` | `495 s` *(20 RPD)* | `5 s` *(RPD)* | — | `46.5%` | Clean execution; local RPD cap |

Core mechanisms transferred across backends; thin adapters prevented HTTP 400/429 errors.

---

## 5. Dual-Horizon Control, Pareto Efficiency & Frontier Headroom

**Theorem 83** proves budget-blind agents hit a sharp **Wald Inverse-Gaussian cliff** (`footing`: `0.000` at $B\in\{10,30,60\}$ vs. `0.468`/`0.548`/`0.661` at $B\in\{80,110,160\}$, out-of-sample $B=70$ at `0.065`; $p=0.0119$, $R^2=0.815$, $\Delta\text{AIC}=-6.13$, **Figure 3a**). **Theorem 98** exposes left-boundary satisficing (`fill`: `0.040` at $d\le 3$ vs. `0.162` at $d\ge 5$, `4.08×`), while **Theorems 101–102, 107–115** expose parse (`33.3%`), parametric/SKU, schema/wrapper, edition, precision, and starvation cliffs; **Theorems 100 & 103** close all boundaries without timeout risk.

Live Harbor A/Bs confirmed every prediction (**Figure 3b**): on `footing` (`3.1-lite`), **Fervo Flexible Dispatch** (`FLEX_DISPATCH=1`) beat constant `"high"` (`=0`) everywhere—**`+40%` score (`.161→.226`, `8/8` quoted)**, **`-59.6%` output (`8.2k→3.3k`, vs. Thm 104's `60.5%`; `2.9k`/`105 s` rerun)**, **`1.99×` faster (`231→116 s`)**, **`1.42×` score/\$**. **OOD Precision, Schema, Stratified & SKU Closure** (Thms 107–115) lifted `wind-diaphragm` precision **`+41.7 pp` (`.583→1.000`, `5→0` err)**, drove `heat-rejection` to **`2.25×` `recall_hard`**, `8→35` rows, `4/4` parsed DXF/XLSX passing SKU checks, `3/3` `LifeCycleCost` sheets (`>=40` rows, `78.4%` kv), `-35%` time (`746 s`), and lifted `roof-deck` `recall_hard` **`+50%`** (`1.000` prec, `83.3%` kv). Dual-Horizon control drove **`2.31×`** rubric gains (`0%` fails), Three-Gate closure drove **`4.32×`** checks gains (`4/4` valid), and unseen tasks added `.194` (`solar-witness`) and `.043` (`estimate`). Across **102 trials**, block-epoch + dedup lifted KV-cache **`+21.7 pp`** (`53.9%→75.6%`, $t=8.59, p<10^{-8}$, **`87.7%`** pk), and **`3/3` cured `B=60` runs beat `0.000`** (`.210`, **`.468`**, `.274`). Deploying on **`google-cloud/gemini-4-argon`** targets the `45.8%` frontier headroom.

<p align="center"><img src="figures/fig2_score_vs_cost.png" alt="Empirical Scaling and Controlled Harbor A/B Lifts" width="100%" /><br /><em><strong>Figure 3:</strong> Left (a): Wald cliff (R² = 0.815, ΔAIC = −6.13, p = 0.012) and two-stage B = 60 cure (0.000 → 0.210 → 0.468). Right (b): Ten live Harbor A/B lifts spanning OOD Precision/Schema, Stratified/SKU, Flexible Dispatch, Three-Gate validity, Dual-Horizon, KV-cache, and Skill-Tree ablation.</em></p>
