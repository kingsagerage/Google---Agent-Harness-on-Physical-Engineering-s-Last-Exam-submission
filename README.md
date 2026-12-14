# PLE-Coder: Wake–Sleep Hierarchical Skill-Tree Harness for PLE

An autonomous agent harness for **Google – Agent Harness on Physical-Engineering's Last Exam (PLE)** built around a **math-first, theory-then-empirical** iteration loop.

## Core Architecture (Option 1: PLE-Coder)

- **Top-Down Progressive-Disclosure Skill Tree (`ple_coder/tree/`):** Organizes engineering knowledge from a compact Trunk → Discipline/Phase Branches → Deterministic, Contract-Validated Python Leaves (`ple_coder/leaves/`).
- **Wake Phase (`ple_coder/harness/`):** Runs inside the PLE WebSocket Protocol v1 container (`serve.py`), navigating top-down without dumping the full library into context, invoking verified leaves, and logging full traversal + ad-hoc script traces.
- **Sleep Phase (`ple_coder/sleep/`):** Offline non-parametric/structural RL loop compatible with PLE's frozen-weights constraint:
  1. **Credit Assignment:** Backpropagates safety-gated rewards $R = S_x \cdot U_x$ up traversed paths to update UCB routing priors.
  2. **Tree Shaping:** Enforces optimal branching factor $b \in [3, 5]$ (Theorem 1).
  3. **Abstraction Mining:** Detects repeated ad-hoc Python helpers across Wake traces for promotion into shared typed leaves.
  4. **MDL + Paired Ablation Gate:** Commits or prunes tree mutations using the Certified Generalization Score $G_n(\mathcal{T}; \delta)$ and a single-task safety-regression guard (Theorem 3).

## Mathematical Theory (Math-First Workflow)

- **Iteration 0:** [theory/iteration_0_skill_tree_theory.md](theory/iteration_0_skill_tree_theory.md)
  - **Theorem 1:** Sublinear $O(k b \log_b N)$ context scaling, unique optimal branching factor $b^* = e \approx 3$, and exact per-hop routing precision threshold for beating flat libraries.
  - **Theorem 2:** Exponential safety-gate leverage of deterministic leaves and exact non-harmfulness contract guard ($\eta_j \to 0$).
  - **Theorem 3:** Uniform Kraft–Hoeffding / MDL generalization lower bound $G_n(\mathcal{T}; \delta)$ tailored to PLE's $n = 29$ public dev tasks.
- **Iteration 1:** [theory/iteration_1_routing_and_abstraction_theory.md](theory/iteration_1_routing_and_abstraction_theory.md)
  - **Theorem 4:** Finite-time supermartingale regret bound for Hierarchical Tree-UCB (H-UCB): exponential speedup from $\Theta(N \ln T)$ to $O((b \log_b N) \ln T)$ under subtree separability.
  - **Theorem 5:** Exact variance reduction $\Delta \mathrm{Var} = w_A w_B (\mu_A - \mu_B)^2$ for branch coherence splits + Maurer–Pontil Empirical-Bernstein paired LCB for small-$n$ counterfactual credit assignment.
  - **Theorem 6:** Exact parametric abstraction minimum reuse threshold $m^* = (\alpha L + \gamma)/(L - L_{\text{call}})$ and lossy compression bound for Sleep-phase AST refactoring.
- **Iteration 2:** [theory/iteration_2_contextual_routing_and_composition.md](theory/iteration_2_contextual_routing_and_composition.md)
  - **Theorem 7:** Prior-Shrunk Contextual Hierarchical UCB (`PS-HUCB`) — proves $O(1)$ calibrated jumpstart *and* guaranteed logarithmic recovery even under adversarially inverted LLM routing priors.
  - **Theorem 8:** Compositional leaf chains — proves exponential reliability leverage of compiled deterministic macro-leaves + exact MDL compilation gate.
  - **Theorem 9:** Prerequisite DAG closure — proves exact context-token savings $r b (D - 1) c_{\text{int}}$ and routing gain $p_{\text{hop}}^{-r D}$ from auto-mounting prerequisite closures.
- **Iteration 3:** [theory/iteration_3_test_time_crystallization.md](theory/iteration_3_test_time_crystallization.md)
  - **Theorem 10:** Amortized wall-clock break-even $M_{\text{time}}^*$ and search capacity expansion under fixed 6-hour PLE budgets.
  - **Theorem 11:** Bayesian correlated latent-bug risk vs. independent error decay — exact minimum independent unit-test gate $k^*$ (and proof that tautological/unverified crystallization is net-harmful).
  - **Theorem 12:** Order-statistics economic utility lift $\mathbb{E}[U_{(M)}]$ under fixed time budget, proving when Verified Test-Time Crystallization lifts both $S_x$ and $U_x$.
- **Iteration 4:** [theory/iteration_4_modality_and_entropy_tree.md](theory/iteration_4_modality_and_entropy_tree.md)
  - **Theorem 13:** Deterministic file-modality extraction leverage $\Lambda_{\text{extract}}$ & cross-discipline MDL efficiency ($2.5\text{--}8\times$ higher gain per bit for shared CSV/DXF/spec leaves).
  - **Theorem 14:** Shannon–Kraft–Huffman routing-cost lower bound $b\, c_{\text{int}}\, H_b(p)$ guiding shallow depth-2 placement for shared/verify leaves and depth-3 placement across all 4 PLE disciplines.
- **Iteration 5:** [theory/iteration_5_guardrail_distillation_and_convergence.md](theory/iteration_5_guardrail_distillation_and_convergence.md)
  - **Theorem 15:** Failure-mode guardrail net-benefit criterion & distribution-free residual failure decay bound $(1-\gamma)p_{\text{fail}}^{(0)} + \frac{\gamma K}{e n R}$.
  - **Theorem 16:** Lyapunov finite-step convergence ($T_{\max} \le \lfloor (1 - G_n(\mathcal{T}_0))/\eta \rfloor$) and hard DL anti-bloat ceiling for $\eta$-monotone MDL-gated Sleep.
  - **Theorem 17:** Density-greedy budgeted failure-lesson packing ($(1-\varepsilon)$-optimal for compact lessons) preventing prompt-bloat regressions.
- **Iteration 6:** [theory/iteration_6_economic_descent_and_disambiguation.md](theory/iteration_6_economic_descent_and_disambiguation.md)
  - **Theorems 18–20:** Cost-Ordered Short-Circuit Scan (`verify.catalog_pareto_optimizer`), top-$k$ leaf-ID disambiguation, and safety-gated multi-model escalation.
- **Iterations 7–10:** Container Modality Dispatch, Deliverable/Template/SHA-256/Format-Magic Gates & Linear Context Compaction (**Theorems 21–32**):
  - [iteration_7_container_modality_and_completion_gates.md](theory/iteration_7_container_modality_and_completion_gates.md)
  - [iteration_8_archive_completeness_and_template_parity.md](theory/iteration_8_archive_completeness_and_template_parity.md)
  - [iteration_9_anti_shortcut_and_physics_verification.md](theory/iteration_9_anti_shortcut_and_physics_verification.md)
  - [iteration_10_context_compaction_and_tpm_shaping.md](theory/iteration_10_context_compaction_and_tpm_shaping.md)
- **Iterations 11–15:** Format Magic, Cross-Discipline Leaves, Physics Conservation & Closed-Loop Harbor Sleep Mining (**Theorems 33–40**):
  - [iteration_11_format_integrity_and_structural_leaves.md](theory/iteration_11_format_integrity_and_structural_leaves.md)
  - [iteration_12_cross_discipline_skill_expansion.md](theory/iteration_12_cross_discipline_skill_expansion.md)
  - [iteration_14_harbor_sleep_miner_and_physics_conservation.md](theory/iteration_14_harbor_sleep_miner_and_physics_conservation.md)
- **Iterations 16–25:** Native Tool Calling, Claude/Gemini Model Safety, Turn-0 Workspace Dossier, Numeric-Preserving Compaction & Header Audits (**Theorems 41–52**):
  - [iterations_16_to_19_dossier_toolcalling_and_domain_leaves.md](theory/iterations_16_to_19_dossier_toolcalling_and_domain_leaves.md)
- **Iterations 26–35:** Template Register Row-Completeness, Unevaluated Excel Formula Audit (`data_only=True`), Lexicographic Scoring Dynamics & 25-Leaf Expansion (**Theorems 53–60**):
  - [iterations_26_to_30_register_completeness_and_physics_expansion.md](theory/iterations_26_to_30_register_completeness_and_physics_expansion.md)
- **Iterations 36–50:** Blank-Template Register Cardinality Gate, Multi-Document Requirements Miner, Extended 160-Step Horizon & 30-Leaf Convergence (**Theorems 61–70**):
  - [iterations_36_to_40_register_traceability_and_tree_refactor.md](theory/iterations_36_to_40_register_traceability_and_tree_refactor.md)
- **Iterations 51–60:** Grounded CSV+XLSX Registers, In-Place Row Fill (`min()`), Post-Write Self-Audit, Two-Stage Progressive MCP Namespace Discovery, Ephemeral $W_{\text{img}}=1$ Out-of-Band Nyquist Tiled Vision, Full-Format Schema Parity, Column-Scoped Citation Grounding & Empirical-Bayes Harbor Sleep Training (**Theorems 71–80**):
  - [iterations_51_to_54_forensic_register_and_self_audit.md](theory/iterations_51_to_54_forensic_register_and_self_audit.md)
  - [iterations_55_to_57_multimodal_mcp_and_schema_parity.md](theory/iterations_55_to_57_multimodal_mcp_and_schema_parity.md)
  - [iteration_58_multiscale_visual_tiling.md](theory/iteration_58_multiscale_visual_tiling.md)
  - [iterations_59_to_60_citation_grounding_and_harbor_sleep.md](theory/iterations_59_to_60_citation_grounding_and_harbor_sleep.md)
- **Iterations 61–74:** Multiplicative Feasibility Collapse (Correlated FKG/Beta-Binomial), Sub-Gaussian Turn-0 Dilution, Renewal-Horizon Cliff (Wald IG vs. Gaussian CDF), BATS Reserve-Horizon Phase-Transition Control, Cross-Channel Provenance Graph & Local-Window Scoping, Skill Shadowing Bound, Iterative Constraint-Repair Convergence, and Row-Aware Workbook / Search-to-List MCP Fallback (**Theorems 81–91 & Corollaries 81-C–83-C, 88-B**):
  - [iterations_61_to_64_surprising_laws.md](theory/iterations_61_to_64_surprising_laws.md)
  - [iteration_65_harness_vs_scale_and_provenance_graph.md](theory/iteration_65_harness_vs_scale_and_provenance_graph.md)
  - [iteration_66_two_hop_multichannel_closure.md](theory/iteration_66_two_hop_multichannel_closure.md)
  - [iterations_67_to_70_budget_control_multihop_and_shadowing.md](theory/iterations_67_to_70_budget_control_multihop_and_shadowing.md)
  - [iterations_71_to_74_constraint_repair_and_row_provenance.md](theory/iterations_71_to_74_constraint_repair_and_row_provenance.md)

## Stage 1 Technical Write-Up & Figures

- [writeup/STAGE1_WRITEUP.md](writeup/STAGE1_WRITEUP.md) (`< 2,000` raw tokens, cohesive narrative prose, with calm-palette SVG & 3000 px Retina PNG figures in [writeup/figures/](writeup/figures/)).
- Production `serve.py` loads the Sleep-evolved Skill Tree [ple_coder/leaves/tree_sleep_evolved.json](ple_coder/leaves/tree_sleep_evolved.json) (calibrated over all measured live Harbor trials, with fallback to [ple_coder/leaves/tree.json](ple_coder/leaves/tree.json)).

## Verified Skill Tree (`v0.5.0` — 30 Leaves, $b_{\max} = 5$)

- `shared` ($b=5$, depth 2): `workspace_manifest`, `unit_converter`, `csv_schedule_auditor`, `dxf_geometry_inspector`, `spec_text_extractor`
- `verify` ($b=5$, depth 2): `safety_gate_checker`, `catalog_pareto_optimizer`, `physics_conservation_checker`, `register_completeness_checker`, `project_requirements_miner`
- `domains.structural` ($b=5$, depth 3): `beam_bending`, `diaphragm_shear`, `steel_deck_design`, `seismic_base_shear`, `concrete_beam_flexure`
- `domains.mechanical` ($b=5$, depth 3): `duct_pressure_drop`, `cooling_lcc_analyzer`, `pipe_flushing_velocity`, `cooling_tower_heat_rejection`, `psychrometric_cooling_coil`
- `domains.electrical` ($b=5$, depth 3): `voltage_drop`, `cable_ampacity_derating`, `feeder_capacity_check`, `short_circuit_fault_current`, `transformer_sizing_and_losses`
- `domains.civil` ($b=5$, depth 3): `manning_pipe_flow`, `footing_settlement`, `spillway_hydraulics`, `earthwork_compaction`, `retaining_wall_stability`

## Quickstart

```bash
# Install editable package (plus pytest for dev)
pip install -e ".[dev]"

# Run full unit & theoretical regression suite
py -m unittest discover -s tests -v

# Run final 50-iteration structural, mathematical, and Harbor Sleep audit
py experiments/final_50_iteration_audit.py

# Offline PLE WebSocket Protocol v1 self-check
py -m ple_coder.kit_check

# Official google-research/ple validation (from ../ple inside Linux/WSL2)
uv run python -m kit validate ../Google---Agent-Harness-on-Physical-Engineering-s-Last-Exam-submission
uv run python -m kit check ../Google---Agent-Harness-on-Physical-Engineering-s-Last-Exam-submission
```
