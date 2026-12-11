# Iteration 12 Mathematical Theory: Cross-Discipline PLE Skill Leaves (NEC Derating, Thermal LCC Discounting, and Clay Consolidation Settlement)

> **Motivation:** Expanding our Skill Tree from 11 to 16 deterministic leaves across all four PLE competition disciplines (`structural`, `electrical`, `mechanical`, `civil`) while strictly preserving Theorem 1's sublinear branching bound ($b_{\max} \le 5$, $b^* = 3$). Each leaf targets high-frequency physical-engineering formulas appearing directly across the 29 official PLE dev tasks (`lv-cable-sizing`, `mv-conveyance-study`, `heat-rejection-life-cycle-cost`, `footing-settlement-verification`, `foundation-strategy`).

---

## Theorem 36 (NEC 310.15 Coupled Thermal-Bundling Ampacity Derating)

For an insulated copper/aluminum conductor with base $75^\circ\text{C}$ ampacity $I_{\text{base}}$ (A) operating at ambient temperature $T_{\text{amb}}$ ($^\circ\text{C}$, temperature correction factor $f_T$) inside a conduit/duct-bank with $N_{\text{ccc}}$ current-carrying conductors (adjustment factor $f_B$), the code-adjusted ampacity is:
$$I_{\text{adj}} = I_{\text{base}} \cdot f_T(T_{\text{amb}}) \cdot f_B(N_{\text{ccc}}), \qquad f_T(T_{\text{amb}}) = \sqrt{\frac{T_{\text{rated}} - T_{\text{amb}}}{T_{\text{rated}} - 30}},$$
and continuous load $I_{\text{load}}$ (with continuous duty factor $k_c = 1.25$) is NEC-compliant iff $I_{\text{adj}} \ge k_c I_{\text{load}}$ AND voltage drop $\Delta V\% \le \Delta V_{\max}\%$.

### Claim
Neglecting either $f_T < 1$ (when $T_{\text{amb}} > 30^\circ\text{C}$) or $f_B < 1$ (when $N_{\text{ccc}} \ge 4$) overestimates true conductor ampacity by a multiplicative factor $(f_T f_B)^{-1} > 1$, producing false-positive safety clearance whenever $I_{\text{adj}} < k_c I_{\text{load}} \le I_{\text{base}}$. Encapsulating exact NEC 310.15 derating + voltage drop into `domains.electrical.cable_ampacity_derating` eliminates false-safe conductor under-sizing ($\eta_j \to 0$). $\square$

---

## Theorem 37 (Exact Discounted Life-Cycle Cost & Uniform-Series Present Worth)

For a mechanical heat-rejection or equipment alternative with initial capital cost $C_{\text{cap}}$, constant annual recurring operating cost $C_{\text{op}} = C_{\text{elec}} + C_{\text{water}} + C_{\text{maint}}$ (with optional annual escalation rate $g \ge 0$), real discount rate $r > 0$, analysis horizon $N \ge 1$ years, and end-of-life salvage value $C_{\text{salv}} \ge 0$, the exact Net Present Value Life-Cycle Cost is:
$$\mathrm{LCC} = C_{\text{cap}} + C_{\text{op}} \cdot \mathrm{UPW}(N, r, g) - \frac{C_{\text{salv}}}{(1 + r)^N},$$
where the exact escalated Uniform Present Worth factor is:
$$\mathrm{UPW}(N, r, g) = \begin{cases} \dfrac{N}{1 + r}, & r = g, \\[8pt] \dfrac{1 - \left(\frac{1 + g}{1 + r}\right)^N}{r - g}, & r \ne g. \end{cases}$$

### Proof
$\sum_{y=1}^N \frac{(1+g)^{y-1}}{(1+r)^y} = \frac{1}{1+r}\sum_{k=0}^{N-1}\left(\frac{1+g}{1+r}\right)^k$. When $r = g$, the ratio equals $1$ giving $N/(1+r)$; when $r \ne g$, summing the finite geometric series gives $\frac{1}{1+r}\frac{1 - ((1+g)/(1+r))^N}{1 - (1+g)/(1+r)} = \frac{1 - ((1+g)/(1+r))^N}{r - g}$. $\square$

---

## Theorem 38 (Coupled Elastic + 1D Terzaghi Clay Consolidation Settlement)

For a spread footing of width $B$ (m) applying net bearing pressure $q_{\text{net}}$ (kPa) over a compressible clay layer of thickness $H_0$ (m), initial void ratio $e_0$, compression index $C_c$, recompression index $C_r$, initial effective vertical overburden stress $\sigma'_0$ (kPa), preconsolidation pressure $\sigma'_p \ge \sigma'_0$ (kPa), and mid-layer stress increment $\Delta\sigma > 0$ (kPa):
$$S_{\text{total}} = S_e + S_c, \qquad S_e = \frac{q_{\text{net}} B (1 - \nu^2) I_s}{E_s},$$
$$S_c = \begin{cases} \dfrac{C_r H_0}{1 + e_0} \log_{10}\!\left(\dfrac{\sigma'_0 + \Delta\sigma}{\sigma'_0}\right), & \sigma'_0 + \Delta\sigma \le \sigma'_p, \\[10pt] \dfrac{C_r H_0}{1 + e_0} \log_{10}\!\left(\dfrac{\sigma'_p}{\sigma'_0}\right) + \dfrac{C_c H_0}{1 + e_0} \log_{10}\!\left(\dfrac{\sigma'_0 + \Delta\sigma}{\sigma'_p}\right), & \sigma'_0 + \Delta\sigma > \sigma'_p. \end{cases}$$

### Claim
Piecewise continuity at $\sigma'_0 + \Delta\sigma = \sigma'_p$ holds identically, and using the normally consolidated branch ($C_c$ across the entire range) on overconsolidated clay ($\sigma'_p > \sigma'_0$) overpredicts settlement by exactly $\frac{(C_c - C_r)H_0}{1+e_0}\log_{10}(\min(\sigma'_p, \sigma'_0+\Delta\sigma)/\sigma'_0) > 0$. Encapsulating exact OC/NC consolidation in `domains.civil.footing_settlement` eliminates both OC-overprediction and unit-conversion errors (m vs mm). $\square$
