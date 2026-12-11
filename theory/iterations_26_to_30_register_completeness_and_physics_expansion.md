# Iterations 26–30 Mathematical Theory: Template Row-Completeness (Register-Forfeit Elimination), Formula-Evaluation Integrity, Lexicographic Scoring Dynamics, and 25-Leaf Cross-Discipline Expansion

> **Goal:** Eliminate the two largest concrete scoring failure modes revealed by official PLE `paper_score.json` logs (`register forfeit ['R01'..'R32']` on `cooling-water-flush-plan` and partial `mean_h = 0.048` despite `prec = 1.0` on `roof-deck-design`), prove **Theorems 53–60**, and expand the Skill Tree to **25 verified deterministic leaves** strictly respecting $b_{\max} = 5$.

---

## Theorem 53 (Register-Forfeit Survival & Template Row-Completeness Audit)

Consider a graded engineering workbook template containing $N_r$ pre-seeded register/schedule rows (each identified by a non-empty key in column A or B, with $\ge 1$ blank target fields awaiting engineering computation), where leaving any row unpopulated triggers family forfeit with independent hazard $q \in (0, 1]$. If an unchecked agent leaves a fraction $\rho \in (0, 1]$ of pre-seeded rows unpopulated, the probability of avoiding all register forfeits decays exponentially:
$$P(\text{zero forfeit} \mid \rho) = (1 - q)^{\rho N_r}.$$
For $N_r = 32$ register rows (as in `cooling-water-flush-plan`), $\rho = 0.45$, and $q = 0.25$, $P(\text{zero forfeit}) = 0.75^{14.4} = 0.0159$ (**$98.4\%$ forfeit risk**).

Adding a deterministic container-side **Row-Completeness Audit** that compares each template sheet's pre-seeded rows (rows containing a non-empty row key AND at least one blank template column within the header span) against the output sheet and rejects `finish` whenever the unpopulated-row fraction exceeds $\rho_{\max}$ (default $\rho_{\max} = 0.20$) reduces forfeit probability by:
$$\Delta P_{\text{survive}} = \alpha_{\text{rec}} \left(1 - (1 - q)^{\rho N_r}\right)$$
with false-positive rate $\mathrm{FP} = 0$ on fully populated schedules. $\square$

---

## Theorem 54 (Unevaluated Excel Formula Collapse under `data_only=True` Graders)

Automated Python workbook graders open submitted `.xlsx` files via `openpyxl.load_workbook(..., data_only=True)`, which reads cached XML formula values (`<v>`) rather than evaluating Excel formulas. When an agent writes raw formulas (e.g., `=SUM(B2:B10)`) using `openpyxl` without running Excel or LibreOffice headless recalculation, every formula cell stores `<v> = None`. If a fraction $\phi_f \in (0, 1]$ of graded numeric cells are written as unevaluated formulas, the grader observes at most $(1 - \phi_f)$ of the computed cells:
$$\mathbb{E}[R_{\text{grader}}] \le (1 - \phi_f)\, R_{\text{true}}.$$
In particular, if all derived summary/DCR cells use raw `openpyxl` formulas ($\phi_f = 1$), $R_{\text{grader}} = 0$ even when the underlying math is 100% exact! Auditing each output `.xlsx` by pairing `data_only=False` against `data_only=True` and rejecting any sheet containing unevaluated formula cells (`cell_raw.startswith('=') and cell_cached is None`) eliminates silent `None`-cell collapse with $\mathrm{FP} = 0$. $\square$

---

## Theorem 55 (Register-Aware Turn-0 Dossier Completeness)

Extending Theorems 44–46: enriching each sheet entry of the Turn-0 `workspace_dossier.template_schemas` with its exact template row count $N_r$ and a preview of up to $40$ pre-seeded row keys (e.g., `['R01', 'R02', ..., 'R32']`) adds at most $\le 400$ characters per template workbook while reducing row-omission probability from $p_{\text{omit}} > 0$ to $\approx 0$ on Turn 1, strictly preserving $O(1)$ dossier size ($B_{\text{dossier}} \le 12{,}000$ chars). $\square$

---

## Theorem 56 (Lexicographic Marginal Utility under Official PLE Scoring Rule)

Official PLE `paper_score.json` grades tasks via the coupled safety-economic rule:
$$S(p, h, O') = 0.4\,p + 0.6\,\mathbf{1}[h = 1]\,O', \qquad p \in [0, 1],\; O' \in [0, 1],\; h \in \{0, 1\}.$$
Let a design have $K_h$ hard constraints with $k < K_h$ currently satisfied ($h = 0$). Then:
1. **Zero economic gradient when infeasible:** $\left.\frac{\partial S}{\partial O'}\right|_{h=0} = 0$. Spending turns optimizing cost before clearing all hard constraints yields **zero** score gain.
2. **Discontinuous feasibility jump:** Clearing the final violated constraint ($k = K_h - 1 \to K_h$) yields discrete reward jump:
   $$\Delta S_{\text{last}} = \frac{0.4}{K_h} + 0.6\,O'.$$
Hence, any optimal agent policy MUST follow **Lexicographic Verification Priority**: clear all $K_h$ hard constraints and register rows first (`verify.safety_gate_checker` + `verify.physics_conservation_checker`), and only then invoke `verify.catalog_pareto_optimizer` over the feasible set $\mathcal{F} = \{x : h(x) = 1\}$. $\square$

---

## Theorems 57–60 (Four New Cross-Discipline PLE Physics Leaves — 25 Leaves Total, $b_{\max} = 5$)

1. **Theorem 57 (`domains.structural.seismic_base_shear`):** ASCE 7 Equivalent Lateral Force (ELF) seismic response coefficient $C_s = \min\!\left(\frac{S_{DS}}{R / I_e}, \frac{S_{D1}}{T (R / I_e)}\right)$ bounded below by $C_{s,\min} = \max(0.044 S_{DS} I_e, 0.01)$, total base shear $V = C_s W$, vertical story distribution $F_x = \frac{w_x h_x^k}{\sum w_i h_i^k} V$, and roof/story diaphragm design force $F_{px}$ bounded by $[0.2 S_{DS} I_e w_{px},\; 0.4 S_{DS} I_e w_{px}]$.
2. **Theorem 58 (`domains.structural.concrete_beam_flexure`):** ACI 318 singly-reinforced rectangular beam nominal & design flexural strength $\phi M_n = \phi A_s f_y (d - a/2)$ with Whitney stress block $a = \frac{A_s f_y}{0.85 f'_c b}$, tension-controlled strain check $\varepsilon_t = 0.003(d - c)/c$, minimum steel $A_{s,\min}$, and concrete shear capacity $\phi V_c = \phi (2 \lambda \sqrt{f'_c} b_w d)$.
3. **Theorem 59 (`domains.mechanical.cooling_tower_heat_rejection`):** Condenser-water heat rejection $Q_{\text{btuh}} = 500 \cdot \text{GPM} \cdot \Delta T_{\text{range}}$ ($\text{tons} = Q / 12000$), wet-bulb approach $T_{\text{CWS}} - T_{\text{wb}}$, evaporation rate $E \approx 0.0008 \cdot \text{GPM} \cdot \Delta T$, drift $D$, blowdown $B = E / (\text{COC} - 1) - D$, and total make-up water $M = E + B + D$ (verified against mass conservation!).
4. **Theorem 60 (`domains.electrical.short_circuit_fault_current`):** Three-phase symmetrical bolted fault current $I_{sc} = \frac{V_{LL}}{\sqrt{3}\,Z_{\text{th}}}$ combining utility source impedance $Z_{\text{util}} = V_{LL}^2 / S_{sc,\text{util}}$, transformer impedance $Z_{\text{xfmr}} = (\%Z / 100)\cdot V_{LL}^2 / S_{\text{xfmr}}$, and feeder cable impedance, checked directly against switchgear/breaker AIC interrupting rating ($I_{sc} \le \text{AIC}$).

All four leaves strictly preserve Theorem 1's branching cap ($b_{\max} = 5$: `domains.structural` = 5, `domains.civil` = 4, `domains.mechanical` = 4, `domains.electrical` = 4, `shared` = 5, `verify` = 3, `domains` = 4, `root` = 3). $\square$
