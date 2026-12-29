# PLE-Coder: Hierarchical Skill Trees, Fervo-Inspired Lyapunov–CBF Dispatch, and Cyber-Physical Control for Data-Center Construction

![PLE-Coder Kaggle Write-Up Cover Card](writeup/figures/kaggle_thumbnail_card.png)

> **Official Submission Repository for [Google – Agent Harness on Physical-Engineering's Last Exam (PLE)](https://www.kaggle.com/competitions/physical-engineerings-last-exam)**  
> **Competition Entry:** `ple-coder-v1` · `google-cloud/gemini-4-argon` · `egress: none` · `113 MiB` container · **`kit validate` & Docker `kit check` PASS** · **`194/194` unit tests PASS** · **`119` proved theorems** · **`108` live Harbor trials across `26/29` (`89.7%`) dev tasks**

---

## Plain-Language Description (Kaggle Write-Up Overview)

PLE-Coder is an engineering agent harness built to solve real-world physical construction and infrastructure problems—like designing foundations, roof structures, power feeders, and cooling plants for hyperscale data centers—without changing the underlying language model's weights. Instead of handing an AI model a flat dump of dozens of tools and letting it guess its way through spreadsheets, CAD drawings, specifications, and emails, PLE-Coder organizes 35 contract-verified Python engineering calculators into a compact, top-down **Skill Tree** (`v0.7.0`, maximum 5 choices per level) that the agent navigates step by step. Before the model even takes its first turn, a fast container-side bootstrapper maps the project directory, extracts spreadsheet schemas, reads email/drawing revision headers, and flags cross-document numerical contradictions across 45+ SI and Imperial units. During execution, a Fervo-geothermal-inspired **Lyapunov Primal–Dual controller** throttles thinking effort (`low` on routine file reads, `medium` on scripting, `high` on planning, conflicts, and repairs) while block-epoch context compaction ($E^*=12$) preserves prompt KV-cache prefixes and a **9-layer Three-Gate Closure audit** verifies zip layout, native file parsing (`.xlsx`, `.docx`, `.pdf`, `.dxf`, `.ifc`), vendor SKU grounding, superseded-edition quarantine, and register precision before the agent is allowed to submit.

Across **108 live Docker Harbor trials** spanning **26 of 29 (`89.7%`) PLE dev tasks** across all four engineering disciplines—and **15 positive-scoring data-center and infrastructure tasks** using flash-lite models alone—our math-first, theory-then-empirical workflow proves **119 theorems** showing that engineering agents rarely fail first on textbook physics; they fail on packaging cliffs, edition traps, precision voiding, budget cliffs, and uncalibrated thinking spend. Unifying harness control and data-center physics under one **Cyber-Physical Control Duality**, PLE-Coder uses the same Lyapunov Drift-Plus-Penalty and Discrete-Time Control Barrier Function (DT-CBF) mathematics both to cut live agent output tokens by **59.6%–64.9%** while lifting verified scores **+40%** (`1.99×` faster) and to dispatch coupled 50–65 MW AI data centers with Fervo flexible Enhanced Geothermal Systems (EGS) and Cold Underground Thermal Energy Storage (Cold-UTES) at **1.307 coupled PUE**, **0.0 L/kWh evaporative water**, and **76.0% 24/7 Carbon-Free Energy**. Offline **Sleep consolidation** mines every Harbor trace via Empirical-Bayes structural RL to calibrate routing priors and distill compact Kraft–MDL guardrails for zero-shot deployment on `google-cloud/gemini-4-argon`.

---

## Final Kaggle Write-Up Submission Assets

| Submission Asset | Path in Repo | Status & Verification |
|---|---|---|
| **Stage-1 Technical Write-Up** | [`writeup/STAGE1_WRITEUP.md`](writeup/STAGE1_WRITEUP.md) | **`1,995` raw tokens (`< 2,000` limit)**, **`0` bullet lists**, cohesive academic prose, 4 embedded core figures |
| **Kaggle Cover / Card Thumbnail** | [`writeup/figures/kaggle_thumbnail_card.png`](writeup/figures/kaggle_thumbnail_card.png) | **`1600×900` (16:9)** crisp blueprint cover card with verified headline stats |
| **10 Technical Figures (PNG + SVG)** | [`writeup/figures/`](writeup/figures/) | `fig1`–`fig10` (300 DPI PNG + vector SVG), 100% real data, visually inspected |
| **Official Harness Config** | [`submission.yaml`](submission.yaml) | `name: ple-coder-v1`, `model_api: google-cloud/gemini-4-argon`, `egress: none`, **`kit validate` PASS** |
| **Sleep-Calibrated Skill Tree** | [`ple_coder/leaves/tree_sleep_evolved.json`](ple_coder/leaves/tree_sleep_evolved.json) | `v0.7.0`, **`35` verified leaves**, $b_{\max}=5$, calibrated over **`108` real Harbor trials** |
| **Mathematical Theory & Proofs** | [`theory/`](theory/) | **`35` markdown treatises covering Theorems 1–119**, backed by `194/194` passing unit & Monte Carlo tests |

---

## Headline Controlled Live Harbor Results

| Controlled Live Harbor Evaluation (Artifact-Verified) | Model | Baseline | Upgraded | Verified Causal Impact |
|---|---|---:|---:|---|
| **Lyapunov–CBF + OOD Closure** (`wind`/`heat`, Thms 113–117) | `3.1-lite` | `0.583` prec / `978 s` | **`1.000` prec / `568 s`** | **`+41.7 pp` prec (`0` err)**, **`-42%` time**, **`-56%` in-tok**, zip-root OK |
| **Stratified + Lattice + SKU Closure** (`heat`/`roof`, Thms 107–111) | `3.1-lite` | `0.190` (`0/4` DXF) | **`0.429` (`4/4` DXF)** | **`2.25×` `recall_hard`**, `8→35` rows (`4.38×`), SKU OK, `-35%` time |
| **Fervo Flexible Reasoning Dispatch** (`footing`, `FLEX=0` vs `1`) | `3.1-lite` | `0.161` (`8,230` out) | **`0.226` (`3,321` out)** | **`+40%` score**, **`-59.6%` out** (`-64.9%` rerun), **`1.99×` faster**, **`1.42×` score/\$** |
| **Three-Gate Package & Register Closure** (3 `checks` tasks) | `3.1/3.5` | `0.010` (`66.7%` valid) | **`0.041` (`100%` valid)** | **`4.32×` score**; unlocked `cooling-water` (`0.058`) & `wind` (`0.022`) |
| **Sub-Critical Budget Cure** (`footing`, $B=60$) | `3.5-lite` | `0.000 → 0.210` | **`0.468` / `0.274`** | **`3/3` positive**; `2.23×` vs. BATS, `-27%` time, `22/22` verbatim quotes |
| **Dual-Horizon Anti-Satisficing** (`footing`/`fill`, $B=90$) | `3.1-lite` | `0.145` / `0.019` | **`0.258` / `0.120`** | **`2.31×` mean**; two `3.1-lite` records, `0%` bash exec failures |
| **Block-Epoch KV-Cache Shift** ($E=1$ vs. $E^*=12$, $n=103$) | `3.1/3.5` | `53.9%` ($n=76$) | **`74.9%`** ($n=27$) | **`+21.0 pp`** (Welch $t=8.10, p<10^{-8}$); **`87.7%` peak**, `-61%` uncached |
| **Skill-Tree Ablation** (`lv-cable` / `roof-deck`, Thm 89) | `3.5-lite` | `0.017` / `O'=0.000` | **`0.047` / `O'=0.886`** | **`2.8×` score**; `1.000` precision, `0.043` roof-deck peak |

---

## Visual Walkthrough: How PLE-Coder Works & Performs on Data-Center Construction (10 Figures)

### 1. Two-Container Wake–Sleep Protocol v1 Architecture
PLE-Coder runs as an offline-isolated `113 MiB` Protocol v1 WebSocket server (`serve.py`) separated from the engineering Task Container. Before Turn 1, a `< 2 s` bootstrapper builds a prefix-factored directory map (`-30.7%` tokens), parses templates and email/CAD headers, summarizes MCP tools (~200 B), and runs an Open-Vocabulary SI Contradiction Engine (45+ units) with 40-page PDF + OCR fallback. During Wake, Lyapunov–CBF dispatch coordinates the 35-leaf Skill Tree, Nyquist tiled vision, provenance search, and a 9-layer Three-Gate audit before offline Sleep consolidation updates priors from Harbor traces.

![Figure 1: PLE-Coder Two-Container Wake-Sleep Architecture](writeup/figures/fig1_architecture.png)

---

### 2. Balanced 35-Leaf Progressive-Disclosure Skill Tree (`v0.7.0`, $b_{\max}=5$)
Rather than stuffing 35 engineering calculators into every prompt (causing severe tool shadowing), PLE-Coder exposes a perfectly balanced depth-3 tree: `5` shared modality leaves, `5` verification leaves, and `5×5 = 25` discipline leaves across Civil, Structural, Electrical, Mechanical, and **`domains.energy_datacenter`**. By **Theorem 89**, bounding branching to $b_{\max}=5$ with Sleep-calibrated priors cuts skill-shadowing misrouting from `73.6%` to `33.8%` (`2.2×–2.5×` reduction), confirmed live when disabling the tree dropped `lv-cable-sizing` by `2.8×` and collapsed `roof-deck-design` `O'` to `0.000`.

![Figure 2: Balanced 35-Leaf Skill Tree Topology and Routing Scaling](writeup/figures/fig6_skill_tree_topology.png)

---

### 3. Data-Center Construction Performance Across All Four Engineering Disciplines
Across **108 live Harbor trials** covering **26 of 29 (`89.7%`) dev tasks**, PLE-Coder achieved positive artifact-verified scores on **15 distinct engineering tasks spanning every phase of data-center construction**—from site geotech and foundations (`footing-settlement-verification` `0.661`, `14/14` PE physics/disposition criteria; `fill-compaction` `0.176`; `shoring` `0.066`) to data-hall electrical power (`solar-witness` `0.194`; `data-hall-device-takeoff` `0.104`; `lv-cable-sizing` `0.047`), mechanical cooling and life-safety (`cooling-water-flush-plan` `0.058`; `fire-solve` `0.046`; `fire-test-memo` `0.038`), and structural roof/wind systems (`roof-deck-design` `0.043`; `wind-diaphragm-shear` `0.022`). Offline Sleep calibration consolidates all 108 trials into Empirical-Bayes branch posteriors (`tree_sleep_evolved.json`).

![Figure 3: Data-Center Construction Performance Across 15 Positive Live Tasks and Sleep Calibration](writeup/figures/fig5_datacenter_discipline_performance.png)

---

### 4. Fervo-Inspired Lyapunov Primal–Dual Flexible Reasoning Dispatch
Under PLE's 5:1 output/thinking-token pricing (`\$20/1M` vs. `\$4/1M` on flagship models), running constant `"high"` reasoning on mechanical file reads wastes budget and increases wall-clock risk. Inspired by Fervo Energy's fiber-optic DAS/DTS telemetry and flexible geothermal dispatch, `LyapunovEffortController` (**Theorem 116**) tracks two coupled Lindley virtual queues—obligation backlog $Q_t$ and dollar-spend deficit $Z_t$ with online dual shadow price $\lambda_t = \gamma Z_t / V$—throttling routine discovery to `low`, scripting to `medium`, and instantly surging to `high` on audit blocks, provenance conflicts, and synthesis reserve turns. On live Harbor A/B (`footing`, `3.1-lite`), flexible dispatch delivered **`+40%` higher verified score**, **`-59.6%` to `-64.9%` fewer output tokens**, **`1.99×` faster completion**, and **`1.42×–1.56×` higher score per dollar**.

![Figure 4: Fervo-Inspired Lyapunov Primal-Dual Flexible Reasoning Dispatch](writeup/figures/fig7_lyapunov_flexible_dispatch.png)

---

### 5. Five-Generation Live Harbor Progression on a Data-Center Cooling Plant
Tracking `heat-rejection-life-cycle-cost` (multi-plant cooling-tower selection, DXF schedules, XLSX life-cycle cost models, and governing criteria registers) across five consecutive harness generations shows steady, compounding engineering gains: moving from `0/4` parsed parametric files, `8` register rows, and a fabricated vendor SKU (`'CTX-1350'`) at `1,152 s` (`4.57M` input tokens) to **`4/4` parsed parametric DXF/XLSX**, **`35+` register rows (`4.38×`)**, **`2.25×` `recall_hard`**, passing SKU checks, `2023.pdf` edition quarantine, **`3/3` dynamically induced `LifeCycleCost` sheets (`>= 40` rows)**, restored zip-root packaging, **`-50.7%` lower wall-clock latency (`568 s`)**, and **`-70.3%` fewer input tokens (`1.36M`)**.

![Figure 5: Live Harbor Progression on Data-Center Cooling Plant](writeup/figures/fig9_heat_rejection_progression.png)

---

### 6. Cyber-Physical Control Duality: Coupled Data-Center $\text{PUE}^*$–WUE Frontier & Ville DT-CBF Safety
**Theorems 116–118** prove an exact mathematical isomorphism between AI harness control and hyperscale data-center engineering. On a 50 MW AI data center, interior UPS/PDU losses ($\alpha_{\text{in}}$) couple recursively into hall heat, chillers, and auxiliary pumps with spectral radius $\rho_{\text{dc}} = \alpha_{\text{out}} + \alpha_{\text{in}}(1+\phi) < 1$ and exact Neumann fixed point $\text{PUE}^* = \frac{1+\phi}{1-\rho_{\text{dc}}} = \mathbf{1.3981}$—exposing **`+2.28 MW` / `+2.48 MVA`** of unbudgeted electrical load missed by naive decoupled calculators (`1.3525`), while closed-loop **Geothermal Cold-UTES** hits **`PUE = 1.3652`** at **`WUE = 0.0 L/kWh`** (`-0.094` PUE vs. dry-only). Simultaneously, **Theorem 117** proves Ville's time-uniform DT-CBF supermartingale safety bound $\mathbb{P}(\exists\,t \ge 1 : h(x_t) < 0) \le \exp(-2\mu_{\text{cbf}} h_0 / \sigma^2)$, verified over **10,000 Monte Carlo trajectories** (`33.3×` breach collapse from `72.9%` to `2.2%`, strictly below Ville's `4.4%` analytical certificate).

![Figure 6: Cyber-Physical Control Duality — Coupled PUE*-WUE Frontier and Ville DT-CBF Bound](writeup/figures/fig4_cyberphysical_duality.png)

---

### 7. 24-Hour Hyperscale AI Data-Center + Fervo EGS + BESS + Cold-UTES Lyapunov–CBF Dispatch
Applying the exact same Lyapunov Drift-Plus-Penalty + DT-CBF operator inside `domains.energy_datacenter.lyapunov_dc_dispatch` to a 40–65 MW AI campus during a 45 °C desert heatwave and peak afternoon utility tariff (`\$210/MWh`) dispatches campus solar PV, Fervo flexible EGS (`12–40 MW`), `100 MWh` BESS, and `200 MWh_th` Cold-UTES thermal storage with exact zero-residual hourly energy conservation: achieving **`76.0%` 24/7 CFE**, **`1.307` coupled PUE**, **`\$63.25/MWh` blended LCOE**, `154.1 MWh_th` peak thermal shifting, and strict ASHRAE TC 9.9 forward invariance (`max T_hall = 22.75 °C <= 27.0 °C`, Ville thermal-excursion bound `2.40e-5`).

![Figure 7: 24-Hour Hyperscale AI Data-Center Cyber-Physical Dispatch](writeup/figures/fig8_datacenter_microgrid_24h.png)

---

### 8. Sub-Critical Budget Cliff, `B=60` Cure, and 10 Controlled Live Harbor A/B Gains
**Theorem 83** proves budget-blind agents hit a sharp **Wald Inverse-Gaussian synthesis cliff** (`footing`: `0.000` at $B \in \{10, 30, 60\}$ vs. `0.468`/`0.548`/`0.661` at $B \in \{80, 110, 160\}$, out-of-sample $B=70$ at `0.065`; $p=0.012, R^2=0.815, \Delta\text{AIC}=-6.13$). Dual-Horizon control + block-epoch compaction ($E^*=12$) cured the `B=60` cliff (`0.000 → 0.210 → 0.468`, `3/3` positive runs), alongside ten controlled live Harbor A/B lifts spanning OOD precision/schema closure, stratified mining, flexible dispatch, package validity, KV-cache reuse, and Skill-Tree routing.

![Figure 8: Empirical Compute Scaling and 10 Controlled Live Harbor A/B Lifts](writeup/figures/fig2_score_vs_cost.png)

---

### 9. 108-Trial Dev-Set Failure Taxonomy & 103-Trial Empirical KV-Cache Shift
Decomposing all **108 measured Harbor trials** cleanly separates harness-mitigated engineering cliffs (`37.0%`, 40 trials) and local free-tier API quota exits (`16.7%`, 18 trials) from the remaining frontier reasoning headroom (`46.3%`, 50 trials—targeted directly by deploying on `google-cloud/gemini-4-argon`). Across **103 token-instrumented trials**, replacing sliding per-turn compaction (`E = 1`, mean `53.9%`, $n=76$) with **block-epoch compaction + SHA-256 deduplication (`E* = 12`, mean `74.9%`, $n=27$, peak `87.7%`)** delivered a **`+21.0 pp` KV-cache shift** (**Welch $t = 8.10, p < 10^{-8}$**).

![Figure 9: 108-Trial Dev-Set Failure Breakdown and 103-Trial KV-Cache Shift](writeup/figures/fig3_failure_breakdown.png)

---

### 10. Out-of-Distribution Closure Generalization & Rate–Distortion Compaction Advantage
Designed for zero-shot transfer to the **56 unseen private test tasks**, **Theorems 113–115** replace static heuristics with domain-agnostic open-vocabulary SI unit-dimension contradictions (`6.38×` OOD recall lift across 4 unseen domains: Substation `MVA`, Geothermal `°C`/`°F`, Cleanroom `dBA`, Bridge `psi`/`MPa`), dynamic specification/template schema induction (`5.51×` compliance lift), row-preserving `<w:tr>` Word table quarantine, and precision-preserving register gating (lifting live `wind-diaphragm-shear` precision from `58.3%` voided to **`100.0%`** with `0` wrong rows). **Theorem 119** proves Gaussian reverse water-filling sufficient-statistic compaction achieves **`4.71×` lower MSE distortion** than uniform raw-log truncation at identical bit-rate ($R = 10.4$ bits), while deterministic Skill-Tree leaves provide **`+0.338`** net Value-of-Information over freehand LLM arithmetic.

![Figure 10: OOD Closure Verification and Rate-Distortion Compaction Advantage](writeup/figures/fig10_three_gate_and_rate_distortion.png)

---

## Verified Skill Tree (`v0.7.0` — 35 Leaves, $b_{\max} = 5$, Depth 3)

| Branch | Depth | Leaves ($b=5$ each) |
|---|---:|---|
| **`shared`** | 2 | `workspace_manifest`, `unit_converter`, `csv_schedule_auditor`, `dxf_geometry_inspector`, `spec_text_extractor` |
| **`verify`** | 2 | `safety_gate_checker`, `catalog_pareto_optimizer`, `physics_conservation_checker`, `register_completeness_checker`, `project_requirements_miner` |
| **`domains.civil`** | 3 | `manning_pipe_flow`, `footing_settlement`, `spillway_hydraulics`, `earthwork_compaction`, `retaining_wall_stability` |
| **`domains.structural`** | 3 | `beam_bending`, `diaphragm_shear`, `steel_deck_design`, `seismic_base_shear`, `concrete_beam_flexure` |
| **`domains.electrical`** | 3 | `voltage_drop`, `cable_ampacity_derating`, `feeder_capacity_check`, `short_circuit_fault_current`, `transformer_sizing_and_losses` |
| **`domains.mechanical`** | 3 | `duct_pressure_drop`, `cooling_lcc_analyzer`, `pipe_flushing_velocity`, `cooling_tower_heat_rejection`, `psychrometric_cooling_coil` |
| **`domains.energy_datacenter`** | 3 | `geothermal_egs_doublet`, `datacenter_cooling_pue_wue`, `cfe_24x7_dispatch`, `coupled_pue_wue_pareto`, `lyapunov_dc_dispatch` |

---

## Mathematical Theory Index (35 Treatises, Theorems 1–119)

| Iterations | Theorems | Core Theoretical Results | Primary Treatise |
|---|---|---|---|
| **0–6** | **1–20** | Sublinear $O(k b \log_b N)$ tree scaling ($b^*=e\approx 3$), H-UCB & PS-HUCB regret, Kraft–Hoeffding MDL, Test-Time Crystallization, Lyapunov Sleep convergence, Cost-Ordered Pareto Scan | [`iteration_0_skill_tree_theory.md`](theory/iteration_0_skill_tree_theory.md) – [`iteration_6_economic_descent_and_disambiguation.md`](theory/iteration_6_economic_descent_and_disambiguation.md) |
| **7–35** | **21–60** | Container modality dispatch, SHA-256 template parity, format magic, physics conservation, native tool calling, Turn-0 workspace dossier, `data_only=True` formula audits | [`iteration_7_container_modality_and_completion_gates.md`](theory/iteration_7_container_modality_and_completion_gates.md) – [`iterations_26_to_30_register_completeness_and_physics_expansion.md`](theory/iterations_26_to_30_register_completeness_and_physics_expansion.md) |
| **36–60** | **61–80** | Register cardinality gates, progressive MCP namespace histograms, $W_{\text{img}}=1$ Nyquist tiled vision, column-scoped citations, Empirical-Bayes Harbor Sleep training | [`iterations_36_to_40_register_traceability_and_tree_refactor.md`](theory/iterations_36_to_40_register_traceability_and_tree_refactor.md) – [`iterations_59_to_60_citation_grounding_and_harbor_sleep.md`](theory/iterations_59_to_60_citation_grounding_and_harbor_sleep.md) |
| **61–90** | **81–103** | Multiplicative feasibility collapse, Turn-0 dilution, Wald IG synthesis cliff, BATS reserve control, 2-hop provenance BFS, Skill Shadowing, block-epoch $E^*=12$ KV-cache, AST transpilation, Three-Gate Closure | [`iterations_61_to_64_surprising_laws.md`](theory/iterations_61_to_64_surprising_laws.md) – [`iterations_87_to_90_executable_package_and_register_closure.md`](theory/iterations_87_to_90_executable_package_and_register_closure.md) |
| **91–106** | **104–115** | Fervo DAS/DTS Flexible Dispatch, Dual Turn+Wall Reserve, EGS/DC Physics Branch, Stratified Mining, Parametric/SKU Closure, Version-Lattice & `<w:tr>` Word Quarantine, Open-Vocab SI Contradictions, Precision Register Gating | [`iterations_91_to_94_fervo_dispatch_telemetry_and_egs_datacenter.md`](theory/iterations_91_to_94_fervo_dispatch_telemetry_and_egs_datacenter.md) – [`iterations_103_to_106_ood_generalization_schema_and_precision_closure.md`](theory/iterations_103_to_106_ood_generalization_schema_and_precision_closure.md) |
| **107–110** | **116–119** | **Cyber-Physical Control Duality:** Primal–Dual CMDP & Lyapunov Drift-Plus-Penalty ($[O(1/V), O(V)]$), Time-Uniform Ville DT-CBF Supermartingale Safety, Neumann-Series Coupled $\text{PUE}^*$/Cold-UTES Pareto, Gaussian Water-Filling Rate–Distortion & Snell/VoI Optimal Stopping | [`iterations_107_to_110_lyapunov_cbf_spectral_cyberphysical_duality.md`](theory/iterations_107_to_110_lyapunov_cbf_spectral_cyberphysical_duality.md) |

---

## Honest Scientific Caveats & Frontier Headroom

- **Local testing used flash-lite models (`gemini-3.1-flash-lite`, `gemini-3.5-flash-lite`, `gemma-4-26b-a4b-it`)** under personal free-tier API quotas; competition evaluation deploys the unchanged container on **`google-cloud/gemini-4-argon`**, directly targeting the `46.3%` frontier reasoning headroom (deep 4-hop cross-channel provenance and multi-plant optimization).
- **Verbatim artifact verification:** Direct `.docx` inspection caught one judge calibration artifact (`1.000` with `0/17` quotes on an earlier `footing` run); all headline figures and tables report strictly verbatim-verified scores (genuine peak **`0.661`**, `41/62`, `14/17` quotes).
- **No task hardcoding:** Every Turn-0 bootstrapper, SI contradiction detector, schema inducer, version-lattice quarantine, and Three-Gate closure check operates strictly from generic workspace structure, `task.md`, and `templates/` for zero-shot OOD generalization to the 56 unseen private PLE tasks.

---

## Quickstart & Verification

```bash
# 1. Install editable package with dev dependencies
pip install -e ".[dev]"

# 2. Run the full 194-test mathematical, Monte Carlo, OOD, and harness suite
py -m unittest discover -s tests

# 3. Verify Cyber-Physical Duality (10,000-trial Ville MC, 50 MW Neumann PUE*, 24h microgrid)
py experiments/validate_cyberphysical_duality.py

# 4. Run the full structural, mathematical, and 108-trial Harbor Sleep audit
py experiments/final_50_iteration_audit.py

# 5. Offline PLE Protocol v1 self-check
py -m ple_coder.kit_check

# 6. Regenerate all 10 publication figures + 16:9 Kaggle thumbnail card
py experiments/generate_writeup_figures.py
py experiments/generate_readme_showcase_figures.py

# 7. Official google-research/ple validation & Docker check (from ../ple inside Linux/WSL2)
uv run python -m kit validate ../Google---Agent-Harness-on-Physical-Engineering-s-Last-Exam-submission
uv run python -m kit check ../Google---Agent-Harness-on-Physical-Engineering-s-Last-Exam-submission
```

---

## Repository Structure

```text
.
├── submission.yaml                            # Official PLE entry (google-cloud/gemini-4-argon, egress: none)
├── serve.py                                   # Protocol v1 WebSocket harness server
├── pyproject.toml / requirements.txt          # Package configuration & runtime dependencies
├── README.md                                  # Plain 2-paragraph overview, 10+ figures, & Kaggle prep
├── writeup/
│   ├── STAGE1_WRITEUP.md                      # Final Stage-1 technical write-up (1,995 tokens < 2,000, 0 bullets)
│   └── figures/                               # Kaggle 16:9 thumbnail card + fig1-fig10 (300 DPI PNG + vector SVG)
├── ple_coder/
│   ├── harness/                               # Agent loop, Lyapunov-CBF controller, Flexible Dispatch, Provenance Graph,
│   │                                          # Authority/SKU Closure, OOD Schema Inducer, LLM adapters, Vision tiler
│   ├── tree/                                  # Hierarchical Skill Tree schema, registry, UCB/PS-HUCB router
│   ├── leaves/                                # 35 contract-verified leaves across shared, verify, civil, structural,
│   │   ├── tree.json                          #   electrical, mechanical, and energy_datacenter (v0.7.0, b_max = 5)
│   │   └── tree_sleep_evolved.json            # 108-trial Sleep-calibrated production tree
│   └── sleep/                                 # HarborTraceMiner, Empirical-Bayes RL, Kraft-MDL guardrails, theory_metrics
├── theory/                                    # 35 rigorous mathematical treatises proving Theorems 1-119
├── experiments/                               # Audit, 108-trial statistical proofs, Sleep trainer, duality validator, figure scripts
└── tests/                                     # 194 unit, OOD, matrix, Monte Carlo, and Protocol v1 integration tests
```
