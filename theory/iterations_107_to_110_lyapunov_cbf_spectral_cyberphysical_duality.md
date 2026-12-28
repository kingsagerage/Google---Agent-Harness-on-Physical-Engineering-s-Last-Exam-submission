# Iterations 107–110: Cyber-Physical Control Duality for AI Engineering Harnesses and Hyperscale Data Centers — Lyapunov Drift-Plus-Penalty, Discrete-Time Control Barrier Supermartingales, Spectral Coupling, and Rate–Distortion Optimal Stopping (Theorems 116–119)

## Executive Motivation: One Mathematical Control Theory for Both the Harness and the Data Center

Physical-engineering AI agents and hyperscale AI data centers with Fervo-style Enhanced Geothermal Systems (EGS) and Cold Underground Thermal Energy Storage (Cold-UTES) are usually treated as separate domains: one is an LLM orchestration loop, the other is a coupled thermodynamic–electrical–hydraulic facility. Yet under formal stochastic control theory, **both systems obey the exact same four mathematical structures**:

| Mathematical Structure | AI Agent Harness (`PLE-Coder`) | Hyperscale AI Data Center + Fervo EGS / Cold-UTES |
|---|---|---|
| **Virtual Queues & Primal–Dual Control (Theorem 116)** | Verification/obligation backlog $Q_t$ + dollar-spend virtual queue $Z_t$; effort action $e_t \in \{\text{low}, \text{med}, \text{high}\}$ | Hall thermal excursion queue $Q_t^{\text{th}}$ + BESS/water deficit queue $Z_t^{\text{dc}}$; dispatch action $u_t = (P_{\text{EGS}}, P_{\text{BESS}}, f_{\text{evap}})$ |
| **Safe-Set Forward Invariance (Theorem 117)** | Turn/wall reserve, register precision $p_{\text{reg}} \ge 0.60$, package parseability $h(x_t) \ge 0$ | ASHRAE TC 9.9 ceiling $T_{\text{sup}} \le 27^\circ\text{C}$, $N+1$ firm cooling capacity, $\text{WUE} \le \text{WUE}_{\max}$ |
| **Spectral Coupling & Neumann Amplification (Theorem 118)** | Cross-document assumption error propagation across $K$ coupled deliverables, multiplier $(1 - \rho_{\text{err}})^{-1}$ | Interior UPS/PDU loss $\to$ cooling load $\to$ chiller + aux power $\to$ electrical loss feedback, exact $\text{PUE}^* = \frac{1+\phi}{1-\rho_{\text{dc}}}$ |
| **Rate–Distortion & VoI Stopping (Theorem 119)** | Sufficient-statistic compaction ($E^*=12$) preserving top eigenmodes + Bayes VoI leaf invocation | Sensor telemetry compression (DAS/DTS) + optimal chiller/EGS mode switching under forecast uncertainty |

Below we prove **Theorems 116–119** rigorously from first principles and show how each theorem directly yields a deterministic closed-form operator wired into `ple_coder/harness/lyapunov_controller.py` and `ple_coder/leaves/energy_datacenter/`.

---

## Theorem 116 — Primal–Dual Constrained-MDP & Lyapunov Drift-Plus-Penalty Control of AI Harnesses and Data-Center Microgrids

Consider a discrete-time stochastic controlled system over slots $t \in \{0, 1, \dots, T-1\}$ with action $u_t \in \mathcal{U}$ (in the AI harness: reasoning effort $e_t \in \{\text{low}, \text{medium}, \text{high}\}$; in the data center: joint EGS, BESS, and cooling dispatch $u_t$). Let two coupled virtual queues evolve via Lindley recursions:
$$Q_{t+1} = \max\!\big(0,\; Q_t - \mu_t(u_t) + A_t\big), \qquad Z_{t+1} = \max\!\big(0,\; Z_t + c_t(u_t) - r_B\big),$$
where:
- $Q_t \ge 0$ is the **obligation / thermal backlog queue** (unresolved verification gates, contradictions, or unread strata in the harness; accumulated hall heat excursion in the data center), with bounded arrivals $0 \le A_t \le A_{\max}$ and service rate $0 \le \mu_t(u_t) \le \mu_{\max}$;
- $Z_t \ge 0$ is the **budget / resource deficit virtual queue** tracking cumulative cost above the amortized target rate $r_B > 0$ (target USD/turn in the harness; target electricity/water/carbon budget per hour in the data center), with bounded slot cost $0 \le c_t(u_t) \le c_{\max}$;
- $f_t(u_t) = c_t(u_t) - \alpha\,\Delta \mathcal{I}_t(u_t)$ is the net slot penalty (cost minus $\alpha$-weighted marginal information/CFE utility), bounded in $[f_{\min}, f_{\max}]$.

Define the **Quadratic Lyapunov Function** $L(\Theta_t) = \frac{1}{2}\big(Q_t^2 + \gamma Z_t^2\big)$ with weight $\gamma > 0$, state $\Theta_t = (Q_t, Z_t)$, and one-step conditional Lyapunov drift $\Delta(\Theta_t) := \mathbb{E}\big[L(\Theta_{t+1}) - L(\Theta_t) \mid \Theta_t\big]$.

**Online Primal–Dual Drift-Plus-Penalty Policy (trade-off parameter $V > 0$):** At every slot $t$, select
$$u_t^* \in \arg\max_{u \in \mathcal{U}} \Big\{ Q_t\,\hat{\mu}_t(u) + V\alpha\,\widehat{\Delta\mathcal{I}}_t(u) - \big(V + \gamma Z_t\big)\,c_t(u) \Big\}.$$

### Claims
1. **Exact One-Step Drift-Plus-Penalty Upper Bound:** For every slot $t$ and every action $u_t \in \mathcal{U}$,
   $$\Delta(\Theta_t) + V\,\mathbb{E}\big[f_t(u_t) \mid \Theta_t\big] \le B_0 + Q_t\,\mathbb{E}\big[A_t - \mu_t(u_t) \mid \Theta_t\big] + \gamma Z_t\,\mathbb{E}\big[c_t(u_t) - r_B \mid \Theta_t\big] + V\,\mathbb{E}\big[f_t(u_t) \mid \Theta_t\big],$$
   where the finite drift constant is
   $$B_0 = \frac{1}{2}\Big(\mu_{\max}^2 + A_{\max}^2 + \gamma \max(c_{\max} - r_B,\, r_B)^2\Big).$$
2. **$[O(1/V),\, O(V)]$ Global Pareto Optimality & Mean-Rate Stability:** Assume Slater's interior feasibility condition holds: there exists $\epsilon > 0$ and a stationary randomized policy $\pi^{\text{slater}}$ satisfying $\mathbb{E}[\mu_t(\pi^{\text{slater}}) - A_t] \ge \epsilon$ and $\mathbb{E}[r_B - c_t(\pi^{\text{slater}})] \ge \epsilon$. Let $J^*$ be the infimum time-average penalty achievable by *any* causal or omniscient feasible policy. Then under $u_t^*$ with zero initial queues ($L(\Theta_0) = 0$):
   $$\limsup_{T \to \infty} \frac{1}{T}\sum_{t=0}^{T-1} \mathbb{E}\big[f_t(u_t^*)\big] \le J^* + \frac{B_0}{V},$$
   $$\limsup_{T \to \infty} \frac{1}{T}\sum_{t=0}^{T-1} \mathbb{E}\big[Q_t + \gamma Z_t\big] \le \frac{B_0 + V\,(f_{\max} - J^*)}{\epsilon}.$$
3. **Shadow-Price Dual Interpretation & Automatic Phase Modulation:** Defining the online dual price $\lambda_t := \gamma Z_t / V \ge 0$, the policy maximizes marginal verification-plus-information utility minus the shadow-priced cost $(1 + \lambda_t) c_t(u)$. Thus:
   - When spending outpaces target ($Z_t \uparrow \implies \lambda_t \uparrow$) on low-backlog discovery turns ($Q_t \approx 0$), the controller **provably sheds expensive thinking tokens** (`high → medium → low`).
   - Whenever a hard audit failure, contradiction, or thermal excursion arrives ($A_t > 0 \implies Q_t \uparrow$), the backlog pressure $Q_t \hat{\mu}_t(u)$ strictly dominates $(V + \gamma Z_t) c_t(u)$ above the critical threshold
     $$Q_t > Q_{\text{crit}}(Z_t) := \frac{(V + \gamma Z_t)\big(c_t(\text{high}) - c_t(\text{med})\big) - V\alpha\big(\Delta\mathcal{I}(\text{high}) - \Delta\mathcal{I}(\text{med})\big)}{\hat{\mu}_t(\text{high}) - \hat{\mu}_t(\text{med})},$$
     forcing an immediate, zero-heuristic surge to full `high` reasoning (or full EGS/chiller ramp in the data center).

### Proof
Using the elementary inequality $\max(0, q - b + a)^2 \le q^2 + b^2 + a^2 + 2q(a - b)$ for all $q, a, b \ge 0$ (since if $q - b + a \le 0$ the LHS is $0$ while the RHS equals $(q - b)^2 + a^2 + 2qa \ge 0$), we obtain:
$$\frac{1}{2}(Q_{t+1}^2 - Q_t^2) \le \frac{\mu_{\max}^2 + A_{\max}^2}{2} + Q_t(A_t - \mu_t(u_t)).$$
Similarly, since $|c_t(u_t) - r_B| \le \max(c_{\max} - r_B, r_B)$,
$$\frac{\gamma}{2}(Z_{t+1}^2 - Z_t^2) \le \frac{\gamma}{2}\max(c_{\max} - r_B, r_B)^2 + \gamma Z_t(c_t(u_t) - r_B).$$
Summing both inequalities, taking conditional expectation given $\Theta_t$, and adding $V\,\mathbb{E}[f_t(u_t) \mid \Theta_t]$ yields Claim 1. Because $u_t^*$ minimizes the RHS over all $u \in \mathcal{U}$, it achieves a RHS value no larger than *any* alternative policy $\pi$ plugged into the RHS:
- Plugging the optimal feasible stationary policy $\pi^*$ (which satisfies $\mathbb{E}[A_t - \mu_t(\pi^*)] \le 0$, $\mathbb{E}[c_t(\pi^*) - r_B] \le 0$, and $\mathbb{E}[f_t(\pi^*)] = J^*$) gives
  $$\Delta(\Theta_t) + V\,\mathbb{E}[f_t(u_t^*) \mid \Theta_t] \le B_0 + V J^*.$$
  Taking total expectations, telescoping over $t = 0, \dots, T-1$, dividing by $VT$, and using $L(\Theta_T) \ge 0$ gives
  $$\frac{1}{T}\sum_{t=0}^{T-1}\mathbb{E}[f_t(u_t^*)] \le J^* + \frac{B_0}{V} + \frac{\mathbb{E}[L(\Theta_0)]}{VT} \xrightarrow{T \to \infty} J^* + \frac{B_0}{V}.$$
- Plugging $\pi^{\text{slater}}$ gives
  $$\Delta(\Theta_t) + V\,\mathbb{E}[f_t(u_t^*) \mid \Theta_t] \le B_0 - \epsilon(Q_t + \gamma Z_t) + V f_{\max}.$$
  Rearranging and telescoping over $t = 0, \dots, T-1$ yields
  $$\frac{\epsilon}{T}\sum_{t=0}^{T-1}\mathbb{E}[Q_t + \gamma Z_t] \le B_0 + V\big(f_{\max} - \frac{1}{T}\sum_{t=0}^{T-1}\mathbb{E}[f_t(u_t^*)]\big) + \frac{\mathbb{E}[L(\Theta_0)]}{T}.$$
  Since $\liminf \frac{1}{T}\sum \mathbb{E}[f_t(u_t^*)] \ge J^*$ for any mean-rate stable policy, dividing by $\epsilon$ establishes the exact $O(V)$ queue stability bound in Claim 2. Claim 3 follows directly by solving the pairwise dominance inequality between `high` and `medium` in the argmax objective. $\blacksquare$

---

## Theorem 117 — Discrete-Time Stochastic Control Barrier Function (DT-CBF) & Time-Uniform Ville Supermartingale Safety Certificate

Let $\mathcal{C} = \{x \in \mathcal{X} : h(x) \ge 0\}$ denote the **Hard-Constraint Safe Set**:
- In the **AI Harness**: $h_{\text{har}}(x_t) = \min\big(\frac{B - t - \tau_{\text{syn}}}{B},\; \frac{T_{\text{wall}} - w_t - \tau_{\text{wall}}}{T_{\text{wall}}},\; p_{\text{reg}}(x_t) - \tau_p,\; 1 - \text{DCR}_{\max}(x_t)\big)$, where $h_{\text{har}}(x_T) < 0$ triggers total score collapse ($h = 0$ in $S = A(0.4 p^{\text{cred}} + 0.6 \mathbf{1}[h=1] O')$).
- In the **Hyperscale Data Center**: $h_{\text{dc}}(x_t) = \min\big(T_{\text{ashrae,max}} - T_{\text{hall},t},\; \text{WUE}_{\max} - \text{WUE}_t,\; P_{\text{firm},N+1} - Q_{\text{rej},t}\big)$, where $h_{\text{dc}}(x_t) < 0$ represents an ASHRAE TC 9.9 thermal excursion or $N+1$ cooling failure.

Suppose a supervisory **DT-CBF Safety Filter** (Three-Gate Closure + Dual-Horizon Reserve in the harness; Cold-UTES thermal buffer + EGS flexible ramp in the data center) enforces a positive restorative drift $\mu_{\text{cbf}} > 0$ whenever the system operates inside $\mathcal{C}$, subject to conditionally $\sigma$-sub-Gaussian disturbances $\eta_t$ (LLM stochasticity or ambient wet-bulb/IT-spike shocks):
$$h(x_t) \ge h(x_{t-1}) + \mu_{\text{cbf}} + \eta_t, \qquad \mathbb{E}\!\big[e^{-\theta \eta_t} \mid \mathcal{F}_{t-1}\big] \le \exp\!\left(\frac{\theta^2 \sigma^2}{2}\right)\quad \forall\,\theta > 0,$$
starting from initial safety margin $h_0 = h(x_0) > 0$.

### Claims
1. **Deterministic Forward Invariance ($\sigma = 0$):** Under any affine DT-CBF condition $h(x_{t+1}) \ge (1 - \kappa) h(x_t)$ with $\kappa \in (0, 1]$, $h(x_0) \ge 0 \implies h(x_t) \ge (1 - \kappa)^t h(x_0) \ge 0$ for all $t \ge 0$.
2. **Time-Uniform (Infinite-Horizon) Exponential Safety Certificate:** For $\mu_{\text{cbf}} > 0$ and $\sigma > 0$, the probability of **ever** breaching the safe set $\mathcal{C}$ across *all* future steps $t \ge 1$ simultaneously satisfies the exact Cramér–Lundberg / Ville supermartingale inequality:
   $$\mathbb{P}\!\left(\exists\, t \ge 1 : h(x_t) < 0\right) \le \exp\!\left(-\frac{2\,\mu_{\text{cbf}}\,h_0}{\sigma^2}\right).$$
3. **Finite-Horizon Zero-Drift Comparison ($\mu_{\text{cbf}} = 0$ vs. $\mu_{\text{cbf}} > 0$):** Without active restorative CBF drift ($\mu_{\text{cbf}} = 0$), the finite-horizon exit bound decays with horizon length $T$ as $\exp\!\big(-h_0^2 / (2\sigma^2 T)\big) \to 1$ as $T \to \infty$ (explaining why long-horizon budget-blind agents and unbuffered cooling plants inevitably breach cliffs). Restoring strictly positive drift $\mu_{\text{cbf}} > 0$ via active barrier projection makes the exit probability **horizon-independent**!
4. **Multiplicative Score Protection:** Under PLE scoring, maintaining $h(x_T) \ge 0$ with breach probability $\le \delta_{\text{cbf}} = \exp(-2\mu_{\text{cbf}} h_0 / \sigma^2)$ guarantees expected hard-gate survival $\mathbb{E}[\mathbf{1}[h=1]] \ge 1 - \delta_{\text{cbf}}$, protecting at least $0.60\,O'(1 - \delta_{\text{cbf}})$ of the objective bonus.

### Proof
By induction on the recursion $h(x_t) \ge h(x_{t-1}) + \mu_{\text{cbf}} + \eta_t$, we have $h(x_t) \ge h_0 + \mu_{\text{cbf}} t - S_t$ where $S_t := -\sum_{s=1}^{t} \eta_s$ and $S_0 = 0$. Therefore the breach event $\{\exists\, t \ge 1 : h(x_t) < 0\}$ is contained in $\{\sup_{t \ge 1} (S_t - \mu_{\text{cbf}} t) > h_0\}$.
Choose the optimal Cramér tilt $\theta^* := \frac{2\mu_{\text{cbf}}}{\sigma^2} > 0$ and define the stochastic process
$$M_t := \exp\!\Big(\theta^*\big(S_t - \mu_{\text{cbf}} t\big)\Big) > 0, \qquad M_0 = 1.$$
Computing the conditional expectation given filtration $\mathcal{F}_{t-1}$:
$$\mathbb{E}\big[M_t \mid \mathcal{F}_{t-1}\big] = M_{t-1}\, e^{-\theta^* \mu_{\text{cbf}}}\,\mathbb{E}\big[e^{-\theta^* \eta_t} \mid \mathcal{F}_{t-1}\big] \le M_{t-1}\,\exp\!\left(-\theta^* \mu_{\text{cbf}} + \frac{(\theta^*)^2 \sigma^2}{2}\right) = M_{t-1}\cdot e^0 = M_{t-1}.$$
Hence $(M_t)_{t \ge 0}$ is a non-negative supermartingale with $\mathbb{E}[M_0] = 1$. By **Ville's Maximal Inequality** for non-negative supermartingales, for any threshold $a = e^{\theta^* h_0} > 0$:
$$\mathbb{P}\!\left(\sup_{t \ge 1} (S_t - \mu_{\text{cbf}} t) \ge h_0\right) = \mathbb{P}\!\left(\sup_{t \ge 1} M_t \ge e^{\theta^* h_0}\right) \le \frac{\mathbb{E}[M_0]}{e^{\theta^* h_0}} = \exp\!\left(-\frac{2\,\mu_{\text{cbf}}\,h_0}{\sigma^2}\right).$$
For $\mu_{\text{cbf}} = 0$, $M_t(\theta) = \exp(\theta S_t - \frac{1}{2}\theta^2\sigma^2 t)$ is a supermartingale for every $\theta > 0$, so Ville's inequality gives $\mathbb{P}(\max_{1 \le t \le T} S_t \ge h_0) \le \inf_{\theta > 0} \exp(-\theta h_0 + \frac{1}{2}\theta^2\sigma^2 T) = \exp(-h_0^2 / (2\sigma^2 T))$, proving Claims 2–3. $\blacksquare$

---

## Theorem 118 — Spectral Graph Coupling, Neumann-Series PUE* Fixed Point, and Geothermal Cold-UTES Pareto Dominance in Hyperscale Data Centers

Consider a hyperscale AI data center serving critical IT load $P_{\text{IT}} > 0$ with coupled electrical, thermal, auxiliary-pumping, and water balances:
- Interior electrical power-chain losses (UPS, PDU, RPP inside the cooled thermal envelope): $P_{\text{loss,in}} = \alpha_{\text{in}}\, P_{\text{fac}}$,
- Exterior electrical losses (substation transformers, MV switchgear outside the cooled hall): $P_{\text{loss,out}} = \alpha_{\text{out}}\, P_{\text{fac}}$,
- Hall thermal load requiring active cooling: $Q_{\text{hall}} = P_{\text{IT}} + \alpha_{\text{in}}\, P_{\text{fac}}$,
- Mechanical/chiller cooling electrical draw: $P_{\text{cool}} = Q_{\text{hall}} / \text{COP}$,
- Total condenser/plant heat rejection: $Q_{\text{rej}} = Q_{\text{hall}} + P_{\text{cool}} = \left(1 + \frac{1}{\text{COP}}\right) Q_{\text{hall}}$,
- Auxiliary condenser pumps & cooling-tower/dry-cooler fans: $P_{\text{aux}} = \gamma_{\text{aux}}\, Q_{\text{rej}}$,
- Total facility electrical meter conservation: $P_{\text{fac}} = P_{\text{IT}} + (\alpha_{\text{in}} + \alpha_{\text{out}}) P_{\text{fac}} + P_{\text{cool}} + P_{\text{aux}}$.

Define the cooling electric intensity $\phi := \frac{1}{\text{COP}} + \gamma_{\text{aux}}\!\left(1 + \frac{1}{\text{COP}}\right)$ and the **Coupled Thermal–Electrical Spectral Radius**:
$$\rho_{\text{dc}} := \alpha_{\text{out}} + \alpha_{\text{in}}\,(1 + \phi).$$

### Claims
1. **Perron–Frobenius Existence & Exact Neumann-Series PUE Fixed Point:** Expressing the coupled balance as $x = A x + b$ on $x = [P_{\text{fac}}, Q_{\text{hall}}, P_{\text{cool}}, Q_{\text{rej}}]^T$, the non-negative coupling matrix $A$ has spectral radius $\rho(A) = \rho_{\text{dc}}$ (up to exact $k$-cycle root scaling $\rho(A)^m = \rho_{\text{dc}}$, so $\rho(A) < 1 \iff \rho_{\text{dc}} < 1$). A unique, strictly positive physical equilibrium exists if and only if $\rho_{\text{dc}} < 1$, given in closed form by the converging Neumann series $(I - A)^{-1}b$:
   $$\text{PUE}^* = \frac{P_{\text{fac}}^*}{P_{\text{IT}}} = \frac{1 + \phi}{1 - \rho_{\text{dc}}} = \frac{1 + \phi}{1 - \alpha_{\text{out}} - \alpha_{\text{in}}(1 + \phi)}, \qquad Q_{\text{rej}}^* = \left(1 + \frac{1}{\text{COP}}\right)\!\big(1 + \alpha_{\text{in}}\text{PUE}^*\big)\,P_{\text{IT}}.$$
2. **Strict Positive Underestimation of Naive Decoupled Calculators:** A decoupled estimate $\text{PUE}_{\text{naive}} = 1 + \alpha_{\text{out}} + \alpha_{\text{in}} + \phi$ ignores the cascading loop (electrical loss $\to$ hall heat $\to$ chiller load $\to$ electrical loss). Its exact bias is strictly positive for all $\alpha_{\text{in}} + \alpha_{\text{out}} > 0$ and $\phi > 0$:
   $$\Delta\text{PUE}_{\text{cascade}} := \text{PUE}^* - \text{PUE}_{\text{naive}} = \frac{\alpha_{\text{in}}\phi + \rho_{\text{dc}}(\phi + \alpha_{\text{out}} + \alpha_{\text{in}})}{1 - \rho_{\text{dc}}} > 0.$$
   For a realistic 50 MW AI data center ($\alpha_{\text{in}} = 0.045, \alpha_{\text{out}} = 0.025, \text{COP} = 4.2, \gamma_{\text{aux}} = 0.045$), $\phi = 0.2938$, $\rho_{\text{dc}} = 0.0832$, $\text{PUE}_{\text{naive}} = 1.3638$, whereas the exact coupled equilibrium is **$\text{PUE}^* = 1.4112$** (`+0.0474` PUE error = **`+2.37 MW`** of unbudgeted electrical load and **`+2.58 MVA`** of under-sized substation transformer capacity!).
3. **Exact Analytical PUE–WUE Pareto Frontier & Geothermal Cold-UTES Dominance:** Parameterize hybrid heat rejection by evaporative fraction $f_{\text{evap}} \in [0, 1]$ with effective plant $\text{COP}(f_{\text{evap}}) = \text{COP}_{\text{dry}} + f_{\text{evap}}\Delta\text{COP}$ ($\Delta\text{COP} > 0$) and cooling-tower cycles of concentration $\text{CoC} > 1$ (latent heat $h_{fg} = 2.26\text{ MJ/kg}$). Then:
   $$\text{WUE}(f_{\text{evap}}) = \frac{3.6}{h_{fg}}\,\frac{\text{CoC}}{\text{CoC} - 1}\,f_{\text{evap}}\,\left(1 + \frac{1}{\text{COP}(f_{\text{evap}})}\right)\!\big(1 + \alpha_{\text{in}}\text{PUE}^*(f_{\text{evap}})\big)\quad [\text{L/kWh}_{\text{IT}}].$$
   Along $f_{\text{evap}} \in [0, 1]$, $\frac{\partial \text{PUE}^*}{\partial f_{\text{evap}}} < 0$ and $\frac{\partial \text{WUE}}{\partial f_{\text{evap}}} > 0$, tracing a strictly monotone Pareto frontier. Integrating **closed-loop Geothermal Cold-UTES** raises $\text{COP}_{\text{dry}} \mapsto \text{COP}_{\text{dry}} + \Delta\text{COP}_{\text{geo}}$ at $f_{\text{evap}} = 0$, strictly **Pareto-dominating** the entire evaporative curve (lowering PUE at every fixed WUE and lowering WUE at every fixed PUE)!
4. **Exact Jacobian Sensitivities (Schur Complement):**
   $$\frac{\partial \text{PUE}^*}{\partial \text{COP}} = -\frac{(1 + \gamma_{\text{aux}})(1 - \alpha_{\text{out}})}{\text{COP}^2\,(1 - \rho_{\text{dc}})^2} < 0, \qquad \frac{\partial \text{WUE}}{\partial \text{CoC}} = -\frac{\text{WUE}}{\text{CoC}(\text{CoC} - 1)} < 0.$$
5. **Harness Cross-Document Error Coupling Isomorphism:** In a multi-deliverable engineering task where assumption errors propagate across $K$ coupled artifacts with feedback coupling $\rho_{\text{err}} \in [0, 1)$, total downstream discrepancy scales by $(1 - \rho_{\text{err}})^{-1}$, proving why Turn-0 contradiction resolution (Theorem 113) achieves $(1 - \rho_{\text{err}})^{-1}$ leverage over isolated post-hoc checks.

### Proof
Substituting $P_{\text{cool}} + P_{\text{aux}} = \phi Q_{\text{hall}} = \phi(P_{\text{IT}} + \alpha_{\text{in}} P_{\text{fac}})$ into $P_{\text{fac}} = P_{\text{IT}} + (\alpha_{\text{in}} + \alpha_{\text{out}})P_{\text{fac}} + P_{\text{cool}} + P_{\text{aux}}$ yields $P_{\text{fac}} = (1 + \phi) P_{\text{IT}} + [\alpha_{\text{out}} + \alpha_{\text{in}}(1 + \phi)] P_{\text{fac}} = (1 + \phi) P_{\text{IT}} + \rho_{\text{dc}} P_{\text{fac}}$. For $\rho_{\text{dc}} < 1$, $(1 - \rho_{\text{dc}})^{-1} = \sum_{k=0}^\infty \rho_{\text{dc}}^k$ converges absolutely, giving Claim 1. Subtracting $\text{PUE}_{\text{naive}} = (1 + \phi) + (\alpha_{\text{out}} + \alpha_{\text{in}})$ from $(1 + \phi)/(1 - \rho_{\text{dc}})$ gives
$$\frac{(1+\phi) - (1+\phi)(1-\rho_{\text{dc}}) - (\alpha_{\text{out}}+\alpha_{\text{in}})(1-\rho_{\text{dc}})}{1-\rho_{\text{dc}}} = \frac{\rho_{\text{dc}}(1+\phi) - (\alpha_{\text{out}}+\alpha_{\text{in}})(1-\rho_{\text{dc}})}{1-\rho_{\text{dc}}} = \frac{\alpha_{\text{in}}\phi + \rho_{\text{dc}}(\phi + \alpha_{\text{out}} + \alpha_{\text{in}})}{1-\rho_{\text{dc}}} > 0,$$
proving Claim 2. Differentiating $\text{PUE}^* = \frac{1+\phi}{1-\alpha_{\text{out}}-\alpha_{\text{in}}(1+\phi)}$ with respect to $\phi$ yields $\frac{\partial \text{PUE}^*}{\partial \phi} = \frac{1 - \alpha_{\text{out}}}{(1 - \rho_{\text{dc}})^2} > 0$, and multiplying by $\frac{\partial \phi}{\partial \text{COP}} = -\frac{1+\gamma_{\text{aux}}}{\text{COP}^2}$ gives Claim 4. Since $\text{COP}$ increases with $f_{\text{evap}}$ and $\text{COP}_{\text{dry}}$, Claim 3 follows immediately. $\blacksquare$

---

## Theorem 119 — Information-Theoretic Rate–Distortion Compaction & Bayes Value-of-Information (VoI) Optimal Stopping for Hierarchical Skill-Tree Harnesses

Let the true latent engineering parameter vector be $Y \sim \mathcal{N}(\mu_0, \Sigma_0)$ in $\mathbb{R}^m$ with eigenvalues $\lambda_1 \ge \lambda_2 \ge \dots \ge \lambda_m > 0$ (where the top $k$ eigenmodes represent governing load/capacity/SKU/code specifications and the remaining $m - k$ modes represent formatting boilerplate). Suppose context compaction compresses trajectory history $H_t$ into a bounded context state $S_t$ of bit-rate $R$ (proportional to context tokens), yielding estimator $\hat{Y}(S_t)$ with distortion $D = \mathbb{E}[\|Y - \hat{Y}(S_t)\|_2^2]$.

### Claims
1. **Shannon Water-Filling Rate–Distortion Lower Bound on Safe Compaction:** Any compaction operator achieving MSE distortion $\le D$ requires bit-rate at least
   $$R(D) = \frac{1}{2}\sum_{i=1}^{m} \max\!\left(0,\; \log_2 \frac{\lambda_i}{\theta}\right), \qquad \text{where } \theta > 0 \text{ solves } \sum_{i=1}^{m} \min(\lambda_i, \theta) = D.$$
   Consequently, **sufficient-statistic compaction** (preserving exact structured Turn-0 schemas, Contradiction Digests, and deterministic Skill-Tree leaf outputs covering the top-$k$ eigenmodes while shedding zero-information raw logs) strictly dominates uniform raw-text truncation at identical token budget $R$:
   $$D_{\text{suff}}(R) = \sum_{i=1}^{k} \theta_k + \sum_{i=k+1}^{m} \lambda_i \;\ll\; D_{\text{unif}}(R)$$
   whenever $\lambda_1, \dots, \lambda_k \gg \lambda_{k+1}, \dots, \lambda_m$.
2. **Snell-Envelope / One-Step Lookahead VoI Optimal Stopping Rule:** Under PLE reward $S = A(0.4 p^{\text{cred}} + 0.6 \mathbf{1}[h=1] O')$ with shadow budget price $\lambda_t > 0$ (from Theorem 116), continuing with exploration/verification action $a$ strictly dominates stopping immediately (`finish`) if and only if
   $$\text{VoI}_t(a) := 0.6\,O'_t\,\Delta \hat{p}_h(a) + 0.4\,\Delta \hat{p}_{\text{cred}}(a) \;>\; \lambda_t\,c(a).$$
3. **Deterministic Skill-Tree Leaf Dominance Theorem:** Comparing a deterministic Skill-Tree leaf $L$ (zero arithmetic error $\sigma_L = 0$, cost $c_L$) against freehand LLM arithmetic (Gaussian estimation error $e_{\text{llm}} \sim \mathcal{N}(0, \sigma_{\text{llm}}^2)$ failing a tolerance $\delta_{\text{tol}}$ with probability $q_{\text{err}} = \text{erfc}(\delta_{\text{tol}}/(\sqrt{2}\sigma_{\text{llm}}))$ at cost $c_{\text{llm}}$), invoking the deterministic leaf is strictly Bayes-optimal whenever:
   $$0.6\,O'\,\text{erfc}\!\left(\frac{\delta_{\text{tol}}}{\sqrt{2}\,\sigma_{\text{llm}}}\right) \;>\; \lambda_t\,(c_L - c_{\text{llm}}).$$
   Whenever $c_L \le c_{\text{llm}}$ (or even slightly above), deterministic leaves **strictly dominate** freehand LLM calculations on every safety-critical engineering check (coupled $\text{PUE}^*$, Gringarten EGS drawdown, NEC 310.15 ampacity, 24/7 CFE Lyapunov dispatch).

### Proof
Claim 1 is the exact Gaussian vector rate–distortion theorem (Cover & Thomas, Ch. 10) via reverse water-filling on the eigendecomposition $\Sigma_0 = U \Lambda U^T$. For Claim 2, the Snell envelope $V_t = \max\big(U_{\text{stop}}(x_t),\; \max_a \{\mathbb{E}[V_{t+1} \mid x_t, a] - \lambda_t c(a)\}\big)$ yields the one-step lookahead continuation rule $\mathbb{E}[U_{\text{stop}}(x_{t+1}) - U_{\text{stop}}(x_t) \mid a] > \lambda_t c(a)$. Substituting $\mathbb{E}[U_{\text{stop}}] = 0.4 \hat{p}_{\text{cred}} + 0.6 O' \hat{p}_h$ gives Claim 2. For Claim 3, the exact probability that a zero-mean Gaussian arithmetic error exceeds tolerance $\delta_{\text{tol}}$ is $2\Phi(-\delta_{\text{tol}}/\sigma_{\text{llm}}) = \text{erfc}(\delta_{\text{tol}}/(\sqrt{2}\sigma_{\text{llm}}))$, so replacing freehand calculation with an exact deterministic leaf raises hard-gate pass probability by $\Delta \hat{p}_h = \text{erfc}(\delta_{\text{tol}}/(\sqrt{2}\sigma_{\text{llm}}))$, immediately yielding the dominance inequality. $\blacksquare$
