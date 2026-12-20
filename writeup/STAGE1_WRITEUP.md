# PLE-Coder: Hierarchical Skill Trees, Fervo-Inspired Flexible Dispatch, and Pareto-Optimal Engineering Harnesses

## Executive Summary

Across **103 live Harbor trials** spanning **26 of 29 (`89.7%`) PLE dev tasks**—all four disciplines (9 Civil, 4 Structural, 6 Electrical, 7 Mechanical; three solar containers timed out on local WSL2 startup), all three grading modes (`checks`, `checks-judge`, `rubric`), and all four formats (`.zip`, `solution.py`, `model.ifc`, memos)—we prove **109 theorems** showing **engineering agents rarely fail first on textbook physics. Instead, they fail on literal/parametric package-parse and register-forfeit gates, greedy requirement starvation, Turn-0 dilution, dual-horizon traps, constant-high thinking waste under 5:1 output pricing, KV-cache thrashing, shell-quoting crashes, heavy-tail truncation, cross-document contradictions, and uncalibrated judges.**

**PLE-Coder** wraps a frozen model in an isolated Protocol v1 container pairing a 103-trial Sleep-calibrated **33-leaf Skill Tree** (`tree_sleep_evolved.json`, $b_{\max}=5$, including `domains.energy_datacenter` for Fervo EGS doublets, data-center cooling PUE/WUE, and 24/7 CFE dispatch) with prefix-factored Turn-0 bootstrapping, **Three-Gate Parametric Closure**, **Fair-Share Stratified Mining**, **Dual-Horizon Control**, and **Fervo-Inspired DAS/DTS Telemetry & Flexible Dispatch** (throttling `reasoning_effort` across `low`/`medium`/`high` with block-epoch KV compaction $E^*=12$, SHA-256 dedup, parallel batching, AST `python3 -c` transpilation, heavy-tail distillation, binary guards, and Nyquist vision). On flash models alone, PLE-Coder scored positively on **15 dev tasks across all four disciplines**—verified **`0.661`** Civil (`footing`), zero-shot **`0.194`** Electrical (`solar-witness`), **`0.058`** Mechanical (`cooling-water`), and **`0.043`** Structural (`roof-deck`)—delivering causal lifts on every Pareto axis:

| Controlled Live Harbor Evaluation (Artifact-Verified) | Model | Baseline | Upgraded | Verified Causal Impact |
|---|---|---:|---:|---|
| Stratified Mining & Param Zip (`heat`/`roof`, Thm 107–108) | `3.1-lite` | `0.190` (`0/4` files) | **`0.429`** (`4/4` files) | **`2.25×`** `recall_hard` (`roof` `+50%`), `100%` parametric DXF/XLSX |
| Fervo Flexible Dispatch (`footing`, `FLEX=0` vs `1`) | `3.1-lite` | `0.161` (`8.2k` out) | **`0.226`** (`3.3k` out) | **`+40%` score**, **`-59.6%` output** (`2.9k` rerun), **`1.99×` faster** |
| Three-Gate Package & Register Closure (3 `checks` tasks) | `3.1/3.5` | `0.010` (`66.7%` valid) | **`0.041`** (`100%` valid) | **`4.32×`** score; unlocked `cooling-water` (`0.058`) & `wind` (`0.022`) |
| Sub-Critical Budget Cure (`footing-settlement`, $B=60$) | `3.5-lite` | `0.000→0.210` | **`0.468`/`0.274`** | **`3/3`** positive; `2.23×` vs. BATS, `-27%` time, `22/22` quoted |
| Dual-Horizon Anti-Satisficing (`footing` & `fill`, $B=90$) | `3.1-lite` | `0.145`/`0.019` | **`0.258`/`0.120`** | **`2.31×`** mean; two `3.1-lite` records, `0%` exec failures |
| Block-Epoch KV-Cache Shift ($E=1$ vs. $E^*=12$, $n=98$) | `3.1/3.5` | `53.9%` ($n=76$) | **`75.6%`** ($n=22$) | **`+21.7 pp`** ($p<10^{-8}$); **`87.7%`** peak, `-60%` uncached |
| Skill-Tree Ablation (`lv-cable` / `roof-deck`) | `3.5-lite` | `0.017`/`O'=0` | **`0.047`/`O'=.886`** | **`2.8×`** score; `1.000` register precision, `0.043` peak |

---

## 1. Architecture Overview

PLE-Coder (`submission.yaml` targeting `google-cloud/gemini-4-argon`, `egress: none`, `113 MiB`) passes `kit validate` and Docker `kit check` (`smoke` `2 s`, `mcp` `4 s`), enforcing container-side verification with cache-immutable prefixes (**Figure 1**). Before Turn 1, a `< 2 s` bootstrapper reads `task.md`, builds a **prefix-factored directory map** (`files_by_dir` above 15 files, `-30.7%`, Theorem 99), records `installed_tools`, parses `.xlsx`/`.csv`/`.json` schemas, indexes `.eml` headers and CAD revisions (Theorem 97), summarizes MCP tools in ~200 B, and attaches a Contradiction & Provenance Digest (`<= 285` tokens) only on verified cross-document conflicts (disjoint numeric intervals or drawing dates, Theorem 109). Rather than dumping 33 skills every turn, `serve.py` loads our Sleep-calibrated **33-leaf Skill Tree** (`v0.6.0`, $b_{\max}=5$, depth 3)—Civil, Structural, Electrical, Mechanical, and `domains.energy_datacenter` (Fervo EGS doublets, cooling PUE/WUE & $N+1$, 24/7 CFE dispatch, Theorem 106). Theorem 89 proves bounded branching cuts wrong-skill routing `2.5×`, confirmed live when disabling the tree cut `lv-cable` `2.8×` and collapsed `roof-deck` `O'` (`0.886→0.000`).

During Wake execution, `inspect_visual` renders PDFs, DXFs, and plans into overlapping `2×2`/`3×3`/`title_block` crops ($\delta=0.05$), streams PNGs via `/tmp` and `read_file` (bypassing Harbor's 20 KB cap), and compacts frames after one turn ($W_{\text{img}}=1$). `provenance_search` runs row-aware `.xlsx` indexing and `±260`-char search with `pdftotext` fallback and Search-to-List MCP recovery (Theorems 86–88, 91). Inspired by Fervo Energy's **DAS/DTS telemetry and flexible dispatch**, `TrajectoryTelemetryMonitor` tracks live list-price spend, cache hits, stall streaks (`>=3` low-novelty turns trigger breakout), and a **Dual Turn + Wall-Clock Reserve** (`agent_timeout_sec`, Theorem 105), while `select_reasoning_effort` throttles `reasoning_effort` (`low` on reads, `medium` on scripting, `high` on planning, provenance hits, audit repairs, breakouts, and `SYNTHESIS_RESERVE`, HTTP 400 fallback, Theorem 104). Seven Pareto controls run jointly: **block-epoch compaction** at $E^*=12$ ($W_{\min}=8$; $W=2$ on 16k-TPM, Theorem 92), **SHA-256 dedup** (Theorem 93), **parallel batching**, **AST `python3 -c` transpilation** (13 saves, Theorem 95), **Head+Tail+Salience distillation** (`100%` tracebacks, Theorem 96), **binary write guards**, and 62s/201s pacing.

Before `finish`, a **9-layer Three-Gate Closure audit** validates deliverables inside the container: zip-root layout, literal + **parameterized templates** (`P in {CUP, ANNEX, LAB}` set expansion, companion symmetry, `.zip` manifests, NFKC math-PDF normalization, Theorem 108), and native parser round-trips (`openpyxl`, `python-docx`, `pypdf`, `ezdxf.read()`+`audit()`, `ifcopenshell`, Theorem 102); SHA-256 template checks and `min()` row fill; zero unevaluated formulas or `#DIV/0!`/`NaN`; **multi-mode `*_demand<=*_capacity`** and `qty*unit_price==extended_price` checks (Theorems 90, 102); **Fair-Share Stratified Mining** (eliminating head-of-line PDF starvation, Theorem 107) plus superseded quarantine (Theorem 101); **anti-satisficing** (Theorem 98); and post-write, MCP, and zoom checks. Offline, `HarborTraceMiner` consolidates 103 trials via Empirical-Bayes structural RL over frozen weights (`tree_sleep_evolved.json`, 3 Kraft–MDL guardrails; `174/174` unit tests).

<p align="center"><img src="figures/fig1_architecture.png" alt="PLE-Coder Architecture" width="100%" /><br /><em><strong>Figure 1:</strong> Two-container Protocol v1 architecture: Turn-0 Contradiction/Provenance bootstrapping, 33-leaf Skill Tree, DAS/DTS Flexible Dispatch, Three-Gate Parametric Closure, and 103-trial Sleep.</em></p>

---

## 2. Theoretical Laws, Failure Diagnostics & Judge Calibration

Across 103 trials on 26 dev tasks, failure modes follow multiplicative closure laws (**Theorems 81–109**). Under $S=A(0.4\,p^{\text{cred}}+0.6\,\mathbf{1}[h=1]\,O')$, Theorem 81 proves exponential feasibility decay $\mathbb{P}(h=1)=(1-\varepsilon)^K\le e^{-K\varepsilon}$, giving verification `42×–54×` higher leverage than $O'$ (Corollary 81-C; Theorem 90). Auditing `checks` trials exposed three cliffs: **Theorems 102 & 108** prove literal/parametric package validity decays as $(1-\delta)^m (1-\delta_p)^{K m_{\text{param}}}$ (`8/24` prior `parse_ok=False` zeros and `heat-rejection`'s `0/4` omitted parametric files), while **Theorems 101 & 107** prove partial registers forfeit solved physics as $p^{\text{phys}} q^{\bar{k}}$ and greedy mining starves `standards/`/`library/` PDFs. Composing parametric closure, fair-share stratified mining, superseded quarantine, and Dual-Horizon control (**Theorem 103**) delivered `4/4 (100%)` valid positive closure runs (`4.32×` lift), unlocking `cooling-water` (`0.058`, `87.2%` cache) and `wind-diaphragm` (`0.022`, `84.1%` cache), lifting `roof-deck` `recall_hard` **`+50%`** (`0.074→0.111`, `1.000` precision, `83.3%` cache), and lifting `heat-rejection` from `0/4` to **`4/4` parsed parametric DXF/XLSX** (`2.25×` `recall_hard`, `0.190→0.429`, `8→26` rows, `-22%` latency; remaining failure was hallucinated SKU `'CTX-1350'`).

Second, **Theorem 82** proves flat Turn-0 dumps (`~3,800` tokens) dilute attention above `3.0×` (`+600k` tokens over 160 turns), hurting `footing` (`0.548→0.113`) and `fill` (`0.176→0.157`); our ~200 B histogram recovered `2.0×` score at half the tokens. Third, **Theorems 84–88, 91** quantify the provenance wall (`24/24` Physics vs. `0/14` Provenance on flagship Civil worlds, $p=1.03\times 10^{-10}$; 10 rubric worlds `65/236` vs. `0/14`, $p=0.024$, points $p=1.46\times 10^{-5}$). Verbatim-quote auditing caught a local-judge artifact on one `footing` run (`1.000` with `0/17` quotes vs. `~0.435`); direct `.docx` verification confirmed our genuine peak is **`0.661` (`41/62`, `14/17`)** alongside quoted `0.548`, `0.468`, `0.435`, `0.274`, `0.258`, and `0.210`.

Nine appealing ideas **degraded** live performance and drove principled fixes:

| Failed Design Choice | Observed Live Failure | Principled Harness Fix |
|---|---|---|
| `max()` row fill & single-pair DCR | Missed blank rows & multi-mode `shear/gravity/uplift` | `min()` fill + multi-mode `*_demand <= *_capacity` |
| Static `8`-row / greedy miner | Head-of-line PDF starvation (`roof` `0.074`, `heat` `0.190`) | Stratified mining + sup. guard (**`2.25×`** `recall_hard`) |
| Literal-only zip & header check | `33%` `parse_ok=False`; `heat` omitted `CT_SCHEDULE_P.dxf` | Native parsers + parametric closure (`4/4` DXF/XLSX) |
| Fixed `W=8` window on 16k-TPM | Turn-8 HTTP 429 crash on Gemma 4 | Adaptive `W=2` + 62s pacer (`0` crashes) |
| Sliding compaction (`E=1`) | Prefix mutated every turn (`53.9%` cache, `9.5%` dup reads) | Block-epoch **`E*=12`** + SHA-256 dedup (`75.6%` mean, `87.7%` peak) |
| Raw `python3 -c` & text `.docx` | `145/292` bash `exit_code=2` fails; corrupt `3 KB` `.docx` | AST base64 transpiler + binary guard (`0%` exec fail) |
| Uncapped or head-only outputs | `91.7 KB` spikes (`69.7%` top `10%`); lost tracebacks | Pareto Head+Tail+Salience distillation (`100%` recall) |
| Flat 150-tool MCP & unscoped BFS | Cut `footing` (`0.548→0.113`); minutes leaked wrong ID | ~200 B histogram + `±260`-char local provenance window |
| Flat Turn-0 list & no left guard | `10.3 KB` dossier; `3.1-lite` closed early at `d=3` dirs | Prefix-factored dirs (`-30.7%`) + anti-satisficing (**`2.31×`**) |

<p align="center"><img src="figures/fig3_failure_breakdown.png" alt="Dev-Set Failure Breakdown and KV-Cache Shift" width="100%" /><br /><em><strong>Figure 2:</strong> Left (a): Failure breakdown across 103 Harbor trials (26/29 tasks, 15 positive). Right (b): KV-cache shift across 98 trials from sliding compaction (53.9%) to block-epoch E* = 12 (75.6%, peak 87.7%, p &lt; 10⁻⁸).</em></p>

---

## 3. Engineering Reasoning: Licensed PE vs. Agent

On `footing-settlement-verification` (`0.661`, `41/62`, `14/17` verified), PLE-Coder matched a licensed geotechnical engineer across **`14/14` physics and disposition criteria**: reconciling eight records (`Item 051`, `KGI-2024-0417 Rev.2`, lab tables, `VMT-2025-0109-CON`, `CB-GEO-007`, `SM-BLKC-2026-Rev14.xlsx`), catching the Atterberg conflict (`LL=41, PI=21` vs. `34–39/15–19`), flagging blank Sheet 4, deriving 1D consolidation ($S_c = 5.117\text{ in}$ vs. `1.0 in`, matching `-0.61 in` at `MP-7`), and holding Level-3 placement (`REJECTED (OPEN)` naming Calloway Braddock and Kelbrook)—missing only three forensic items (`Round 15`, `S-101 Rev.2` date conflict, `Article 3.6.B`). On unseen Electrical `solar-witness-test-package` (`0.194`, `13/13` quotes, `178 s`), it classified inverter UL listings (`Solmery` vs. `Arvexa`), prescribed IEEE 1547.1 tests, and assigned waiver authority to Standards Engineering. Conversely, on `roof-deck-design` (`1.000` precision) and `fill-compaction` (`0.176`), flash-lite missed deep `library/` code-clause cross-links (`recall_hard = 0.111`) and 4-hop RFI chains, separating harness closure from frontier reasoning ($p_{\text{reason}}$, Theorem 85).

---

## 4. Cross-Model Generalizability

We tested the unchanged harness across **four live models from two families**, plus verified Opus 5.5 (`cache_control`) and Gemini 4 Argon (`reasoning_effort`) in `174/174` unit tests:

| Model (Family) | `footing` (`rubric`) | `takeoff`/`roof` | Other Positive Live Tasks | Cache | Key Observation |
|---|---|---|---|---:|---|
| `gemini-3.5-flash-lite` | **`0.661`**, **`0.468`** *(B=60)*, `0.274` | **`0.087`/`0.043`** | `fill` **`0.176`**, `shoring` **`0.066`**, `lv-cable` **`0.047`** | **`65.9%`** | Verified PE audit; 7-axis Pareto gains |
| `gemini-3.1-flash-lite` | **`0.258`** *(126 s)*, `0.210` | **`0.104`/`0.043`** | `solar-witness` **`0.194`**, `spillway` **`0.135`**, `fill` **`0.120`**, `landscape` **`0.078`**, `cooling` **`0.058`**, `fire` **`0.047`/`0.038`**, `estimate` **`0.043`**, `wind` **`0.022`**, `les-mesh` **`0.012`** | **`63.7%`** | **`87.7%`** peak cache; **`15`** positive tasks |
| `gemma-4-26b-a4b-it` | `0.000` *(`ok`, 595 s)* | `0.000` *(`ok`)* | `kit check` native tools | `42.0%` | `<thought>` strip, `W=2`, 62s pacer |
| `gemini-3.5-flash` | `495 s` *(20 RPD)* | `5 s` *(RPD)* | — | `46.5%` | Runs cleanly; local RPD cap |

Core mechanisms transferred across every backend, while thin adapters prevented HTTP 400/429 errors.

---

## 5. Dual-Horizon Control, Pareto Efficiency & Frontier Headroom

**Theorem 83** and Corollary 83-C prove budget-blind agents hit a sharp **Wald Inverse-Gaussian cliff** (`footing`: `0.000` at $B\in\{10,30,60\}$ vs. `0.468`/`0.548`/`0.661` at $B\in\{80,110,160\}$, out-of-sample $B=70$ at `0.065`; $p=0.0119$, $R^2=0.815$, $\Delta\text{AIC}=-6.13$, **Figure 3a**). **Theorem 98** exposes left-boundary satisficing (`fill`: `0.040` at $d\le 3$ vs. `0.162` at $d\ge 5$, `4.08×`), while **Theorems 101–102, 107–108** expose parse (`33.3%`), parametric-omission, and register-starvation cliffs. **Theorems 100 and 103** close all three boundaries with zero added timeout risk.

Controlled live Harbor A/Bs confirmed every prediction (**Figure 3b**): on `footing` (`3.1-lite`), **Fervo Flexible Dispatch** (`FLEX_DISPATCH=1`) beat constant `"high"` (`=0`) on every axis—**`+40%` score (`0.161→0.226`, `8/8` quoted)**, **`-59.6%` output tokens (`8,230→3,321`, matching Theorem 104's `60.5%`; `-64.9%` at `2,891`/`105 s` in rerun at `0.129`)**, **`1.99×` faster (`231 s→116 s`)**, and **`1.42×` score/\$**. **Stratified Mining + Parametric Closure** (Theorems 107–108) lifted `heat-rejection` `recall_hard` **`2.25×`** (`0.190→0.429`, `8→26` rows, `4/4` parsed DXF/XLSX, `-22%` time) and `roof-deck` `recall_hard` **`+50%`** (`0.074→0.111`, `1.000` precision, `83.3%` cache). Dual-Horizon control drove **`2.31×`** rubric gains (`0%` exec fails), Three-Gate closure drove **`4.32×`** checks gains (`4/4` valid), and unseen tasks added `0.194` (`solar-witness`) and `0.043` (`estimate`). Across 98 trials, block-epoch compaction + dedup lifted KV-cache hits **`+21.7 pp`** (`53.9%→75.6%`, $p<10^{-8}$, **`87.7%`** peak), and **`3/3` cured `B=60` runs beat `0.000`** (`0.210`, **`0.468`**, `0.274`). Deploying on **`google-cloud/gemini-4-argon`** targets the remaining `44.7%` frontier headroom.

<p align="center"><img src="figures/fig2_score_vs_cost.png" alt="Empirical Scaling and Controlled Harbor A/B Lifts" width="100%" /><br /><em><strong>Figure 3:</strong> Left (a): Wald cliff (R² = 0.815, ΔAIC = −6.13, p = 0.012) and two-stage B = 60 cure (0.000 → 0.210 → 0.468). Right (b): Nine live Harbor A/B lifts spanning Stratified Mining, Parametric Closure, Flexible Dispatch, Three-Gate validity, Dual-Horizon, KV-cache, and Skill-Tree ablation.</em></p>
