# Iteration 3 — Mathematical Theory of Test-Time (Within-Task) Skill Crystallization

> **Motivation:** Each PLE task grants up to **6 hours** ($21{,}600\text{ s}$) of isolated execution time, and high leaderboard scores require both clearing **every hard safety gate** ($S_x = 1$) and finding an **economically competitive design** ($U_x \to 1$). Real project workspaces routinely contain project-specific parsers, site formulas, or parametric sizing sweeps not present in the permanent Skill Tree.
>
> **Central Question:** When does synthesizing, unit-testing, and mounting a temporary Python leaf *mid-episode* (**Test-Time Skill Crystallization**) strictly beat ad-hoc LLM reasoning — and when does **correlated latent bug risk** make crystallization *net-harmful*?

---

## 1. Theorem 10 — Amortized Wall-Clock Break-Even ($M_{\text{time}}^*$) & Search Expansion

### Setup
Consider a project-specific evaluation subroutine $f_x$ invoked $M \ge 1$ times within a single task episode under remaining wall-clock budget $B > 0$:
- **Ad-hoc LLM evaluation:** Each call incurs latency $t_{\text{LLM}} > 0$ (model inference + reasoning tokens).
- **Test-time crystallization:** Upfront synthesis + $k$ unit tests costs $t_{\text{cryst}}(k) = t_{\text{synth}} + k \cdot t_{\text{test}}$, with expected retry factor $\bar{r} \ge 1$, giving total expected setup time $T_{\text{setup}}(k) = \bar{r}\, t_{\text{cryst}}(k)$. Each subsequent execution of the crystallized Python leaf costs $t_{\text{exec}} \ll t_{\text{LLM}}$.

### Statement (Theorem 10)
1. **Exact Wall-Clock Break-Even ($M_{\text{time}}^*$):** Crystallization strictly reduces expected wall-clock time for $M$ evaluations iff $t_{\text{exec}} < t_{\text{LLM}}$ and:
   $$M \;>\; M_{\text{time}}^* := \frac{T_{\text{setup}}(k)}{t_{\text{LLM}} - t_{\text{exec}}}.$$
2. **Search Capacity Expansion Under Fixed Budget $B$:** Under remaining budget $B > T_{\text{setup}}(k)$, the number of feasible design candidates evaluable within $B$ is $M_{\text{adhoc}} = \lfloor B / t_{\text{LLM}} \rfloor$ vs. $M_{\text{cryst}} = \lfloor (B - T_{\text{setup}}(k)) / t_{\text{exec}} \rfloor$. Whenever $B \ge 2 T_{\text{setup}}(k)$ and $M_{\text{adhoc}} \ge 1$, the capacity expansion ratio satisfies:
   $$\frac{M_{\text{cryst}}}{M_{\text{adhoc}}} \;\ge\; \frac{t_{\text{LLM}}}{2\, t_{\text{exec}}} - 1.$$

### Proof
1. Total expected time for crystallization is $T_{\text{setup}}(k) + M t_{\text{exec}} < M t_{\text{LLM}} \iff T_{\text{setup}}(k) < M(t_{\text{LLM}} - t_{\text{exec}}) \iff M > M_{\text{time}}^*$.
2. Since $B - T_{\text{setup}}(k) \ge B/2$, we have $M_{\text{cryst}} = \lfloor (B - T_{\text{setup}}(k))/t_{\text{exec}} \rfloor \ge \frac{B}{2 t_{\text{exec}}} - 1$. Because $M_{\text{adhoc}} \le B / t_{\text{LLM}}$, dividing gives $\frac{M_{\text{cryst}}}{M_{\text{adhoc}}} \ge \frac{t_{\text{LLM}}}{2 t_{\text{exec}}} - \frac{1}{M_{\text{adhoc}}} \ge \frac{t_{\text{LLM}}}{2 t_{\text{exec}}} - 1$. $\blacksquare$

*(For typical numbers $t_{\text{LLM}} \approx 15\text{ s}$, $t_{\text{exec}} \approx 10^{-3}\text{ s}$, $T_{\text{setup}} \approx 60\text{ s}$, break-even is only $M_{\text{time}}^* \approx 4$ calls, while search capacity expands by $> 7{,}000\times$!)*

---

## 2. Theorem 11 — Correlated Latent-Bug Risk vs. Independent Error Decay (Minimum Test Gate $k^*$)

Wall-clock speed alone is *insufficient*: a subtle bug in a crystallized leaf is **correlated across all $M$ evaluations** and can silently fail PLE's hard safety gate ($S_x = 0$), scoring $0$! We characterize the exact Bayesian verification threshold required to prevent correlated-bug poisoning.

### Setup
- **Ad-hoc LLM:** Each of $M$ evaluations fails independently with probability $\delta_{\text{LLM}} \in (0, 1)$, so all-$M$ reliability is $P_{\text{adhoc}}(M) = q_M := (1 - \delta_{\text{LLM}})^M$.
- **Crystallized Leaf with $k$ Independent Unit Tests:** A freshly synthesized script has prior probability $p_0 \in (0, 1)$ of containing a latent bug. Each independent unit test (e.g., hand-checked analytical identity, dimensional consistency, boundary case, conservation law) catches a buggy script with detection power $\theta \in (0, 1]$ (false-pass probability $1 - \theta$), while a bug-free script passes every valid test with probability $1$.

### Statement (Theorem 11 — Exact Minimum Independent Verification Tests $k^*$)
1. **Posterior Latent-Bug Probability:** Conditioned on passing all $k$ independent unit tests, the exact posterior probability that the crystallized leaf still contains a latent bug is:
   $$p_{\text{bug}}(k) = \frac{p_0 (1 - \theta)^k}{(1 - p_0) + p_0 (1 - \theta)^k}.$$
2. **Exact Reliability Dominance Threshold ($k^*$):** Crystallization strictly dominates ad-hoc execution in all-$M$ reliability ($1 - p_{\text{bug}}(k) > (1 - \delta_{\text{LLM}})^M$) iff:
   $$k \;>\; k^*(M, p_0, \theta, \delta_{\text{LLM}}) := \frac{\ln\!\left(\dfrac{p_0 \, q_M}{(1 - p_0)(1 - q_M)}\right)}{\ln\!\left(\dfrac{1}{1 - \theta}\right)}, \qquad q_M := (1 - \delta_{\text{LLM}})^M.$$
3. **Failure Regime (When Crystallization Is Strictly Harmful):**
   - If unit tests are **tautological** ($\theta \to 0$, e.g., testing a buggy script against its own outputs), then $k^* \to +\infty$ and $p_{\text{bug}}(k) \equiv p_0$: crystallization is **strictly harmful** whenever $p_0 > 1 - (1 - \delta_{\text{LLM}})^M$.
   - For small $M$ (one-shot scripts with $M = 1$) and realistic draft bug rates ($p_0 = 0.40 > \delta_{\text{LLM}} = 0.10$), unverified crystallization ($k = 0$) is **strictly harmful** and requires $k \ge 3$ independent tests at $\theta = 0.50$.

### Proof
1. Let $B \in \{0, 1\}$ indicate a latent bug ($\mathbb{P}(B = 1) = p_0$) and $E_k$ indicate passing all $k$ independent tests. By conditional independence, $\mathbb{P}(E_k \mid B = 0) = 1$ and $\mathbb{P}(E_k \mid B = 1) = (1 - \theta)^k$. Applying Bayes' rule gives
   $$p_{\text{bug}}(k) = \mathbb{P}(B = 1 \mid E_k) = \frac{p_0 (1 - \theta)^k}{(1 - p_0)\cdot 1 + p_0 (1 - \theta)^k}.$$
2. We require $1 - p_{\text{bug}}(k) > q_M \iff p_{\text{bug}}(k) < 1 - q_M$. Multiplying through by the positive denominator:
   $$p_0 (1 - \theta)^k < (1 - q_M)(1 - p_0) + (1 - q_M) p_0 (1 - \theta)^k \iff q_M p_0 (1 - \theta)^k < (1 - p_0)(1 - q_M).$$
   Rearranging yields $(1 - \theta)^k < \frac{(1 - p_0)(1 - q_M)}{p_0 q_M}$. Taking natural logarithms and dividing by $\ln(1 - \theta) = -\ln\big(\frac{1}{1-\theta}\big) < 0$ reverses the inequality and gives $k > k^*$.
3. As $\theta \to 0^+$, $\ln\big(\frac{1}{1-\theta}\big) \to 0^+$ while $p_{\text{bug}}(k) \to p_0$, giving Part 3 immediately. $\blacksquare$

---

## 3. Theorem 12 — Economic Optimization Score Lift Under Fixed Time Budget

### Setup
Once a safe feasible design space is parameterized, PLE scores economic competitiveness $U_x(y) \in [0, 1]$ gated by hard safety $S_x(y) \in \{0, 1\}$. Suppose feasible candidate designs drawn from a $d$-dimensional design space have utility $U \in [0, 1]$ satisfying the polynomial upper-tail condition $\mathbb{P}(U > 1 - \epsilon) \ge c\,\epsilon^{\alpha}$ for $\epsilon \in [0, 1]$ (where $\alpha = d \ge 1$ is effective search dimension and $c \in (0, 1]$; for 1D uniform sizing $\alpha = 1, c = 1$). Let $U_{(M)} := \max_{1 \le j \le M} U_j$ be the best utility found across $M$ evaluated feasible designs.

### Statement (Theorem 12 — Order-Statistics Utility Convergence & Expected PLE Score)
1. **Suboptimality Decay of $M$-Candidate Sweep:**
   $$\mathbb{E}\big[1 - U_{(M)}\big] \;\le\; \frac{\Gamma(1 + 1/\alpha)}{(c\, M)^{1/\alpha}} \qquad \left(\text{and exact } \mathbb{E}[U_{(M)}] = \frac{M}{M + 1} \text{ for } U \sim \mathrm{Uniform}[0, 1]\right).$$
2. **Expected PLE Reward Comparison Under Remaining Budget $B$:**
   Even under the most generous assumption for ad-hoc search (only the final selected design suffers error $\delta_{\text{final}}$, while crystallized sweeps risk correlated bug $p_{\text{bug}}(k)$):
   $$\mathbb{E}[R_{\text{cryst}}(B, k)] \ge \big(1 - p_{\text{bug}}(k)\big)\left(1 - \frac{\Gamma(1 + 1/\alpha)}{(c\, M_{\text{cryst}})^{1/\alpha}}\right), \qquad \mathbb{E}[R_{\text{adhoc}}(B)] \approx (1 - \delta_{\text{final}})\,\mathbb{E}[U_{(M_{\text{adhoc}})}].$$
   Combining Theorems 10, 11, and 12: whenever $M_{\text{cryst}} \gg M_{\text{adhoc}}$ and $k$ satisfies $p_{\text{bug}}(k) < \delta_{\text{final}}$, **Verified Test-Time Crystallization strictly lifts BOTH safety-gate passage AND economic utility simultaneously**.

### Proof
Since $1 - U_{(M)} \in [0, 1]$ is non-negative, integrating its survival function gives:
$$\mathbb{E}[1 - U_{(M)}] = \int_0^1 \mathbb{P}\big(1 - U_{(M)} > \epsilon\big)\, d\epsilon = \int_0^1 \big(1 - \mathbb{P}(U > 1 - \epsilon)\big)^M d\epsilon \le \int_0^1 (1 - c\epsilon^\alpha)^M d\epsilon.$$
Using $1 - z \le e^{-z}$ and extending the upper limit to $\infty$:
$$\int_0^1 (1 - c\epsilon^\alpha)^M d\epsilon \le \int_0^\infty e^{-M c \epsilon^\alpha} d\epsilon.$$
Substituting $u = M c \epsilon^\alpha$ ($\epsilon = (u / (M c))^{1/\alpha}$, $d\epsilon = \frac{1}{\alpha}(M c)^{-1/\alpha} u^{1/\alpha - 1} du$) yields $\frac{1}{\alpha}(c M)^{-1/\alpha}\Gamma(1/\alpha) = \frac{\Gamma(1 + 1/\alpha)}{(c M)^{1/\alpha}}$. For $U \sim \mathrm{Uniform}[0, 1]$, $\int_0^1 (1 - \epsilon)^M d\epsilon = \frac{1}{M+1}$, giving $\mathbb{E}[U_{(M)}] = \frac{M}{M+1}$. Multiplying by independent safety-gate passage probability yields Part 2. $\blacksquare$

---

## 4. Falsifiable Empirical Predictions for Iteration 3

| Prediction | Theorem | Experimental Test (`experiments/iteration_3_validation.py`) | Pass Criterion |
| :--- | :---: | :--- | :--- |
| **P10 (Wall-Clock Break-Even & Expansion)** | Thm 10 | Verify break-even $M_{\text{time}}^*$ and search expansion on a budgeted parametric sizing task. | Exact break-even inequality holds; crystallized sweep evaluates $> 20\times$ more designs in less wall-clock time. |
| **P11 (Correlated-Bug Risk vs. $k^*$ Gate)** | Thm 11 | 20,000-trial Bayesian simulation across $(M, k, \theta)$ comparing Ad-Hoc, Unverified Crystallization ($k=0$), Tautological Tests ($\theta=0$), and Verified Crystallization ($k \ge k^*$). | Posterior bug rate matches Bayes' exact formula within $0.01$; $k=0$ and $\theta=0$ are **harmful** at small $M$, while $k \ge k^*$ strictly beats Ad-Hoc. |
| **P12 (Real Economic Sizing Lift + Wake-to-Sleep)** | Thm 12 | Real structural beam economic cost-minimization benchmark using `TaskLocalCrystallizer` + `PLECoderAgent` Wake-to-Sleep flow. | Verified Crystallization beats both Ad-Hoc Search and Unverified Crystallization in expected safety-gated PLE score $S_x \cdot U_x$; buggy leaf is rejected; verified leaf executes cleanly & gets mined by `SleepEngine`. |
