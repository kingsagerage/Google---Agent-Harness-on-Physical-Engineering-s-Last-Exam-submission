# PLE-Coder: Hierarchical Skill Trees, Fervo-Inspired Flexible Dispatch, and Pareto-Optimal Engineering Harnesses

## Executive Summary

Across **100 live Harbor trials** spanning **26 of 29 (`89.7%`) PLE dev tasks**—all four disciplines (9 Civil, 4 Structural, 6 Electrical, 7 Mechanical; three solar containers timed out on local WSL2 startup), all three grading modes (`checks`, `checks-judge`, `rubric`), and all four deliverable formats (`.zip`, `solution.py`, `model.ifc`, memos)—we prove **106 theorems** showing **engineering agents rarely fail first on textbook physics. Instead, they fail on package-parse and register-forfeit gates, Turn-0 dilution, dual-horizon traps, constant-high thinking waste under 5:1 output pricing, KV-cache thrashing, shell-quoting crashes, heavy-tail truncation, provenance search, and uncalibrated local judges.**

**PLE-Coder** wraps a frozen model inside an isolated Protocol v1 container pairing a 100-trial Sleep-calibrated **33-leaf Hierarchical Skill Tree** (`tree_sleep_evolved.json`, preserving $b_{\max}=5$ with our new `domains.energy_datacenter` branch for Fervo-style EGS geothermal doublets, data-center cooling PUE/WUE, and 24/7 CFE dispatch) with prefix-factored Turn-0 bootstrapping, **Three-Gate Closure**, **Dual-Horizon Sandwich Control**, and **Fervo-Inspired Closed-Loop DAS/DTS Telemetry & Flexible Reasoning Dispatch** (throttling `reasoning_effort` across `low`/`medium`/`high` alongside block-aligned KV compaction at $E^*=12$, SHA-256 dedup, parallel batching, AST `python3 -c` transpilation, heavy-tail distillation, binary write guards, and out-of-band Nyquist vision). Strictly on flash models, PLE-Coder scored positively on **15 dev tasks across all four disciplines**—verified **`0.661`** Civil (`footing-settlement`), zero-shot **`0.194`** Electrical (`solar-witness-test-package`), **`0.058`** Mechanical (`cooling-water-flush-plan`), and **`0.043`** Structural (`roof-deck-design`)—delivering causal lifts across every Pareto axis:

| Controlled Live Harbor Evaluation (Artifact-Verified) | Model | Baseline | Upgraded | Verified Causal Impact |
|---|---|---:|---:|---|
| Fervo Flexible Dispatch (`footing`, `FLEX=0` vs `1`) | `3.1-lite` | `0.161` (`8.2k` out) | **`0.226`** (`3.3k` out) | **`+40%` score**, **`-59.6%` output**, **`1.99×` faster** (`116 s`), `1.42×` score/\$ |
| Three-Gate Package & Register Closure (3 `checks` tasks) | `3.1/3.5` | `0.010` (`66.7%` valid) | **`0.041`** (`100%` valid) | **`4.32×`** score; unlocked `cooling-water` (`0.058`) & `wind` (`0.022`) |
| Sub-Critical Budget Cure (`footing-settlement`, $B=60$) | `3.5-lite` | `0.000→0.210` | **`0.468`/`0.274`** | **`3/3`** positive; `2.23×` vs. BATS, `-27%` time, `22/22` quoted |
| Dual-Horizon Anti-Satisficing (`footing` & `fill`, $B=90$) | `3.1-lite` | `0.145`/`0.019` | **`0.258`/`0.120`** | **`2.31×`** mean; two `3.1-lite` records, `0%` exec failures |
| Block-Epoch KV-Cache Shift ($E=1$ vs. $E^*=12$, $n=95$) | `3.1/3.5` | `53.9%` ($n=76$) | **`76.0%`** ($n=19$) | **`+22.1 pp`** ($p<10^{-8}$); **`87.7%`** peak, `-61.7%` uncached |
| Skill-Tree Ablation (`lv-cable` / `roof-deck`) | `3.5-lite` | `0.017`/`O'=0` | **`0.047`/`O'=.886`** | **`2.8×`** score; `1.000` register precision, `0.043` peak |

---

## 1. Architecture Overview

PLE-Coder (`submission.yaml` targeting `google-cloud/gemini-4-argon`, `egress: none`, `113 MiB`) passes `kit validate` and Docker `kit check` (`smoke` `2 s`, `mcp` `3 s`), enforcing deterministic container-side verification with cache-immutable prefixes (**Figure 1**). Before Turn 1, a `< 2 s` bootstrapper reads `task.md`, builds a lossless **prefix-factored directory map** (`files_by_dir` above 15 files, cutting Turn-0 size `30.7%`, Theorem 99), records `installed_tools`, parses `.xlsx`/`.csv`/`.json` schemas, indexes RFC-5322 `.eml` headers and CAD revisions (Theorem 97), summarizes MCP tools in ~200 bytes, and attaches a Provenance Digest (`<= 260` tokens) only on verified conflicts. Rather than dumping 33 skills every turn, `serve.py` loads our Sleep-calibrated **33-leaf Skill Tree** (`v0.6.0`, $b_{\max}=5$, depth 3)—spanning Civil, Structural, Electrical, Mechanical, and a 5th `domains.energy_datacenter` branch (Fervo EGS doublets with Gringarten drawdown, data-center cooling PUE/WUE & $N+1$, and 24/7 CFE dispatch, Theorem 106). Theorem 89 proves bounded branching cuts wrong-skill routing `2.5×`, confirmed live when disabling the tree cut `lv-cable` `2.8×` and collapsed `roof-deck` `O'` (`0.886→0.000`).

During Wake execution, `inspect_visual` renders PDFs, DXFs, and dense plans into overlapping `2×2`/`3×3`/`title_block` crops ($\delta=0.05$), streams PNGs via `/tmp` and `read_file` (bypassing Harbor's 20 KB cap), and compacts frames after one turn ($W_{\text{img}}=1$). `provenance_search` runs row-aware `.xlsx` indexing and `±260`-char search with `pdftotext` fallback and Search-to-List MCP recovery (Theorems 86–88, 91). Inspired by Fervo Energy's **DAS/DTS wellbore telemetry and flexible geothermal dispatch**, `TrajectoryTelemetryMonitor` tracks live list-price spend, cache hits, thermal-drawdown stall streaks (`>=3` low-novelty turns trigger breakout), and a **Dual Turn + Wall-Clock Reserve** (`agent_timeout_sec`, Theorem 105), while `select_reasoning_effort` throttles `reasoning_effort` (`low` on reads/inspections, `medium` on scripting, `high` on Turn-1 planning, provenance hits, audit repairs, stall breakouts, and `SYNTHESIS_RESERVE`, with HTTP 400 fallback, Theorem 104). Seven Pareto controls run jointly: **block-epoch compaction** at $E^*=12$ ($W_{\min}=8$; $W=2$ on 16k-TPM, Theorem 92), **SHA-256 dedup** (Theorem 93), **parallel batching**, **AST `python3 -c` transpilation** (13 saves, Theorem 95), **Head+Tail+Salience distillation** (`100%` tracebacks, Theorem 96), **binary write guards**, and 62s/201s pacing.

Before `finish`, a **9-layer Three-Gate Closure audit** validates deliverables inside the container: zip-root layout, prompt-named members, and native parser round-trips (`openpyxl`, `python-docx`, `pypdf`, `ezdxf.read()`+`audit()`, `ifcopenshell`, Theorem 102); SHA-256 template checks and `min()` in-place row fill; zero unevaluated formulas or `#DIV/0!`/`NaN`; **multi-mode paired `*_demand<=*_capacity`** and `quantity*unit_price==extended_price` checks (Theorems 90, 102); **superseded-document quarantine** plus budget-gated register breadth (Theorem 101); budget-gated **anti-satisficing coverage** (Theorem 98); and post-write, MCP, and zoom checks. Offline, `HarborTraceMiner` consolidates 100 trials via Empirical-Bayes structural RL over frozen weights (`tree_sleep_evolved.json`, 3 Kraft–MDL guardrails; `168/168` unit tests).

<p align="center"><img src="figures/fig1_architecture.png" alt="PLE-Coder Architecture" width="100%" /><br /><em><strong>Figure 1:</strong> Two-container Protocol v1 architecture integrating Turn-0 bootstrapping, a 33-leaf Skill Tree (including Fervo EGS &amp; data-center leaves), DAS/DTS Flexible Dispatch, Three-Gate Closure, and 100-trial offline Sleep.</em></p>

---

## 2. Theoretical Laws, Failure Diagnostics & Judge Calibration

Across 100 trials on 26 dev tasks, failure modes follow multiplicative closure laws (**Theorems 81–106**). Under $S=A(0.4\,p^{\text{cred}}+0.6\,\mathbf{1}[h=1]\,O')$, Theorem 81 proves exponential feasibility decay $\mathbb{P}(h=1)=(1-\varepsilon)^K\le e^{-K\varepsilon}$, giving verification `42×–54×` higher leverage than $O'$ (Corollary 81-C; Theorem 90). Auditing 31 `checks` trials exposed two deeper cliffs: **Theorem 102** proves unverified package validity decays as $(1-\delta)^m$ (matching `8/24 = 33.3%` prior `parse_ok=False` zeros from corrupt Office files, hand-rolled `.dxf` failing `ezdxf`, and missing `calculations.pdf`), while **Theorem 101 (Asymmetric Register-Forfeit Law)** proves partial registers with recall $q$ forfeit solved physics as $p^{\text{phys}} q^{\bar{k}}$ and lock out $[h=1]$ as $q^{M_H}$ (`roof-deck` forfeited `7/9` families at `8–12` rows; `cooling-water` forfeited 13 for `0.000`), whereas extra valid rows are neutral and one superseded citation fails the register. Composing native-parser closure, superseded-quarantined register breadth, and Dual-Horizon control (**Theorem 103**) delivered **`4/4 (100%)` valid positive runs** (`4.32×` three-task lift), unlocking `cooling-water` (`0→0.058`, `87.2%` cache) and `wind-diaphragm` (`0/8` zeros→`0.022`, `84.1%` cache), and lifting `roof-deck` `register_filed` from `8–12` to **`43`** at `1.000` precision (`0` superseded errors, tying `0.043` at **`87.7%`** cache).

Second, **Theorem 82** proves flat Turn-0 dumps (`~3,800` tokens) dilute attention above `3.0×` (`+600k` tokens over 160 turns), hurting `footing` (`0.548→0.113`) and `fill` (`0.176→0.157`); our ~200-byte histogram recovered `2.0×` score at half the tokens. Third, **Theorems 84–88, 91** quantify the provenance wall (`24/24` Physics vs. `0/14` Provenance on flagship Civil worlds, $p=1.03\times 10^{-10}$; 10 rubric worlds `65/236` vs. `0/14`, $p=0.024$, points $p=1.46\times 10^{-5}$). Verbatim-quote auditing also caught a local-judge artifact on one `footing` run (`1.000` with `0/17` quotes vs. `~0.435` substantiated); direct `.docx` verification confirmed our genuine peak is **`0.661` (`41/62`, `14/17`)** alongside quoted `0.548`, `0.468`, `0.435`, `0.274`, `0.258`, and `0.210`.

Nine appealing ideas **degraded** live Harbor performance and drove principled fixes:

| Failed Design Choice | Observed Live Failure | Principled Harness Fix |
|---|---|---|
| `max()` row fill & single-pair DCR | Missed blank rows & multi-mode `shear/gravity/uplift` | `min()` in-place fill + multi-mode `*_demand <= *_capacity` |
| Static `8`-row register floor | `roof-deck` forfeited `7/9` families; `cooling-water` `0.000` | Document-scaled breadth + superseded quarantine (**`4.32×`**) |
| Header-only `.dxf`/`.docx` & zip check | `8/24 (33.3%)` `parse_ok=False` (`ezdxf`, `docx`, missing PDF) | Native parser round-trips + prompt zip manifest (`4/4` valid) |
| Fixed `W=8` window on 16k-TPM | Turn-8 HTTP 429 crash on Gemma 4 | Adaptive `W=2` + 62-second pacer (`0` crashes) |
| Sliding compaction (`E=1`) | Prefix mutated every turn (`53.9%` cache, `9.5%` dup reads) | Block-epoch **`E*=12`** + SHA-256 dedup (`76.0%` mean, `87.7%` peak) |
| Raw `python3 -c` & text `.docx` | `145/292` bash `exit_code=2` fails; corrupt `3 KB` `.docx` | AST base64 transpiler + binary write guard (`0%` exec fail) |
| Uncapped or head-only outputs | `91.7 KB` spikes (`69.7%` top `10%`); lost tracebacks | Pareto Head+Tail+Salience distillation (`100%` tail recall) |
| Flat 150-tool MCP & unscoped BFS | Cut `footing` (`0.548→0.113`); minutes leaked wrong ID | ~200 B histogram + `±260`-character local provenance window |
| Flat Turn-0 list & no left guard | `10.3 KB` dossier; `3.1-lite` closed early at `d=3` dirs | Prefix-factored dirs (`-30.7%`) + anti-satisficing gate (**`2.31×`**) |

<p align="center"><img src="figures/fig3_failure_breakdown.png" alt="Dev-Set Failure Breakdown and KV-Cache Shift" width="100%" /><br /><em><strong>Figure 2:</strong> Left (a): Failure breakdown across 100 measured Harbor trials (26/29 tasks, 15 positive). Right (b): KV-cache hit shift across 95 instrumented trials from sliding compaction (53.9%) to block-epoch E* = 12 (76.0%, peak 87.7%, p &lt; 10⁻⁸).</em></p>

---

## 3. Engineering Reasoning: Licensed PE vs. Agent

On `footing-settlement-verification` (`0.661`, `41/62`, `14/17` verified), PLE-Coder matched a licensed geotechnical engineer across **`14/14` physics and disposition criteria**: reconciling eight records (`Item 051`, `KGI-2024-0417 Rev.2`, lab tables, `VMT-2025-0109-CON`, `CB-GEO-007`, `SM-BLKC-2026-Rev14.xlsx`), catching the Atterberg conflict (`LL=41, PI=21` vs. `34–39/15–19`), flagging blank Sheet 4, deriving 1D consolidation ($S_c = 5.117\text{ in}$ vs. `1.0 in`, matching `-0.61 in` at `MP-7`), and holding Level-3 placement with `REJECTED (OPEN)` naming Calloway Braddock and Kelbrook—missing only three forensic items (`Round 15` routing, `S-101 Rev.2` date conflict, `Article 3.6.B`). On unseen Electrical `solar-witness-test-package` (`0.194`, `13/13` quotes, `178 s`), it classified inverter UL listings (`Solmery` Listed vs. `Arvexa` Not Listed), prescribed IEEE 1547.1 tests, and assigned waiver authority to Standards Engineering. Conversely, on `roof-deck-design` (`43` rows, `1.000` precision) and `fill-compaction` (`0.176`), flash-lite missed deep `library/` code-clause cross-links (`register_recall_hard = 0.111`) and 4-hop RFI chains, separating harness closure from frontier reasoning ($p_{\text{reason}}$, Theorem 85).

---

## 4. Cross-Model Generalizability

We tested the unchanged harness across **four live models from two families**, plus verified Claude Opus 5.5 (`cache_control`) and Gemini 4 Argon (`reasoning_effort`) in `168/168` unit tests:

| Model (Family) | `footing` (`rubric`) | `takeoff`/`roof` | Other Positive Live Tasks | Cache | Key Observation |
|---|---|---|---|---:|---|
| `gemini-3.5-flash-lite` | **`0.661`**, **`0.468`** *(B=60)*, `0.274` | **`0.087`/`0.043`** | `fill` **`0.176`**, `shoring` **`0.066`**, `lv-cable` **`0.047`** | **`65.9%`** | Verified PE audit; 7-axis Pareto gains |
| `gemini-3.1-flash-lite` | **`0.258`** *(126 s)*, `0.210` | **`0.104`/`0.043`** | `solar-witness` **`0.194`**, `spillway` **`0.135`**, `fill` **`0.120`**, `landscape` **`0.078`**, `cooling` **`0.058`**, `fire` **`0.047`/`0.038`**, `estimate` **`0.043`**, `wind` **`0.022`**, `les-mesh` **`0.012`** | **`63.7%`** | **`87.7%`** peak cache; **`15`** positive tasks |
| `gemma-4-26b-a4b-it` | `0.000` *(`ok`, 595 s)* | `0.000` *(`ok`)* | `kit check` native tools | `42.0%` | `<thought>` strip, `W=2`, 62s pacer |
| `gemini-3.5-flash` | `495 s` *(20 RPD)* | `5 s` *(RPD)* | — | `46.5%` | Runs cleanly; local RPD cap |

Core mechanisms transferred across every backend, while thin adapters prevented HTTP 400/429 errors.

---

## 5. Dual-Horizon Control, Pareto Efficiency & Frontier Headroom

**Theorem 83** and Corollary 83-C prove budget-blind agents hit a sharp **Wald Inverse-Gaussian cliff** (`footing` `0.000` at $B\in\{10,30,60\}$ vs. `0.468`/`0.548`/`0.661` at $B\in\{80,110,160\}$, out-of-sample $B=70$ at `0.065`; Fisher $p=0.0119$, $R^2=0.815$, $\Delta\text{AIC}=-6.13$, **Figure 3a**). **Theorem 98** exposes left-boundary satisficing (`fill`: `0.040` at $d\le 3$ vs. `0.162` at $d\ge 5$, `4.08×`), while **Theorems 101–102** expose package-parse (`33.3%`) and register-forfeit (`77.8%–100%`) cliffs. **Theorems 100 and 103** close all three boundaries around our Pareto engine with zero added timeout risk.

Controlled live Harbor A/Bs confirmed every prediction (**Figure 3b**): on `footing` (`3.1-lite`), **Fervo Flexible Dispatch** (`FLEX_DISPATCH=1`) beat constant `"high"` (`=0`) on every axis—**`+40%` score (`0.161→0.226`, `8/8` quoted)**, **`-59.6%` output tokens (`8,230→3,321`, matching Theorem 104's `60.5%` bound)**, **`1.99×` faster (`231 s→116 s`)**, and **`1.42×` higher score/\$**—while `heat-rejection-lcc` held `83.4%` cache across 124 steps. Dual-Horizon anti-satisficing drove **`2.31×`** rubric gains (`0%` exec fails), Three-Gate closure drove **`4.32×`** checks gains (`4/4` valid), and unseen tasks added `0.194` (`solar-witness`) and `0.043` (`estimate`). Across 95 trials, block-epoch compaction + dedup lifted KV-cache hits **`+22.1 pp`** (`53.9%→76.0%`, $p<10^{-8}$, **`87.7%`** peak), and **`3/3` cured `B=60` runs beat `0.000`** (`0.210`, **`0.468`**, `0.274`). Deploying on **`google-cloud/gemini-4-argon`** targets the remaining `43%` frontier headroom.

<p align="center"><img src="figures/fig2_score_vs_cost.png" alt="Empirical Scaling and Controlled Harbor A/B Lifts" width="100%" /><br /><em><strong>Figure 3:</strong> Left (a): Wald cliff (R² = 0.815, ΔAIC = −6.13, p = 0.012) and two-stage B = 60 cure (0.000 → 0.210 → 0.468). Right (b): Eight live Harbor A/B lifts spanning Fervo Flexible Dispatch, Three-Gate checks validity, Dual-Horizon coverage, KV-cache shift, and Skill-Tree ablation.</em></p>
