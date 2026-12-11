# Iteration 6 — Mathematical Theory of Safety-Gated Economic Descent, Leaf-ID Disambiguation, and Model Escalation

> **Motivation from Live `gemini-3.1-flash-lite` Smoke Test:**
> Our first live 6-domain Gemini run achieved 100% post-Sleep safety pass rate ($6/6$) and 0.9238 mean reward, while directly exposing two live-agent inefficiencies:
> 1. **Premature Economic Stopping:** On Mechanical (`0.793`), Civil (`0.833`), and Thermal (`0.917`), the LLM found a *safe* design ($S_x = 1$) and stopped 1–2 catalog steps above the minimum-cost global optimum ($U_x = 1.0$).
> 2. **Leaf-ID Hallucination & Root Pollution:** On Mechanical, the LLM guessed `"hvac_duct_calc"` before inspecting `domains.mechanical`, wasting turns and causing `GuardrailDistiller` to fall back to `root` with a nonexistent leaf name.
>
> Iteration 6 formalizes exact mathematical solutions to both (**Theorems 18 & 19**) plus a **Safety-Gated Model Escalation Portfolio** (**Theorem 20**).

---

## 1. Theorem 18 — Exact Complexity & Global Optimality of Safety-Gated Catalog Search

### Setup
Let $\mathcal{C} = (x_1, x_2, \dots, x_M)$ be a discrete engineering standards catalog (e.g., AISC W-shapes sorted by weight lb/ft, NEC copper gauges sorted by $\text{mm}^2$, ASHRAE ducts sorted by perimeter cost, ASTM storm pipes sorted by diameter) ordered in non-decreasing cost:
$$0 < c(x_1) \le c(x_2) \le \dots \le c(x_M).$$
Let $S: \mathcal{C} \to \{0, 1\}$ be the hard safety-gate indicator ($S(x_i) = 1$ iff $x_i$ satisfies every physical/code check), and let economic utility be $U(x_i) = c(x_{i^*}) / c(x_i) \in (0, 1]$, where $i^* := \min\{i \in \{1, \dots, M\} : S(x_i) = 1\}$ is the true minimum-cost safe design (assuming at least one safe entry exists).

We say $\mathcal{C}$ is **safety-monotone** if $S(x_i) = 1 \implies S(x_j) = 1$ for all $j > i$, and **non-monotone** otherwise (e.g., AISC W-shapes where `W21x62` is lighter *and* stiffer than `W12x65`, or storm pipes where oversized diameters violate minimum self-cleansing velocity $V_{\min}$).

### Statement (Theorem 18 — Exact Search Complexity & Non-Monotone Optimality)
1. **Monotone Catalogs (Binary Search Tightness):** Over safety-monotone catalogs of size $M$, any deterministic algorithm guaranteed to find $i^*$ makes at least $\lceil \log_2(M + 1) \rceil$ evaluations of $S$ in the worst case, and Safety-Gated Binary Search finds exact $i^*$ ($U = 1.0$) in at most $\lceil \log_2(M + 1) \rceil$ evaluations.
2. **Non-Monotone Catalogs (Failure of Binary Search vs. Optimality of Cost-Ordered Short-Circuit Scan):** Over general (non-monotone) engineering catalogs, binary search can fail to locate $i^*$ with arbitrarily large economic suboptimality. Conversely, **Cost-Ordered Short-Circuit Scan** (evaluating $x_1, x_2, \dots$ sequentially in ascending cost order and halting at the first $i$ with $S(x_i) = 1$) **provably returns the exact global optimum $i^*$** ($S(x_{i^*}) = 1, U(x_{i^*}) = 1.0$) in exactly $i^* \le M$ deterministic leaf evaluations.
3. **1-Step Optimality Certificate (Monotone Case):** In a safety-monotone catalog, a safe candidate $x_k$ ($S(x_k) = 1$) is globally optimal iff $k = 1$ or $S(x_{k-1}) = 0$.

### Proof
1. There are $M + 1$ distinct monotone indicator vectors $(0^r, 1^{M-r})$ for $r \in \{0, \dots, M\}$. Each binary query $S(x_m) \in \{0, 1\}$ splits the remaining hypothesis set into at most two parts, so any decision tree with $\ge M + 1$ leaves has height $\ge \lceil \log_2(M + 1) \rceil$. Binary search maintains $S(x_{\text{lo}-1}) = 0$ and $S(x_{\text{hi}}) = 1$, halving the search interval each query to achieve $\lceil \log_2(M + 1) \rceil$ worst-case queries.
2. Counterexample for binary search on non-monotone catalogs: set $M \ge 4$, $c(x_2) = 1$, $c(x_M) = C \gg 1$, and $S(x_2) = 1$, $S(x_{\lfloor M/2 \rfloor}) = 0$, $S(x_M) = 1$ (e.g., a light deep beam `W18x50` passes while a heavier shallow beam `W10x49`/`W12x65` fails deflection!). Binary search probes the midpoint, observes $0$, and discards the left half containing $x_2$, incurring utility $1/C \to 0$. Under Cost-Ordered Short-Circuit Scan, halting at the first $i$ with $S(x_i) = 1$ implies $S(x_j) = 0$ for all $j < i$, while every other safe $x_k$ has $k > i \implies c(x_k) \ge c(x_i)$; hence $x_i$ is globally optimal in exactly $i^*$ evaluations.
3. Immediate: if $S(x_{k-1}) = 0$, monotonicity implies $S(x_j) = 0$ for all $j \le k - 1$, so $k = \min\{j : S(x_j) = 1\} = i^*$. $\blacksquare$

---

## 2. Theorem 19 — Leaf-ID Hallucination Overhead & Top-$k$ Disambiguation Savings

### Setup
Suppose when invoking a code leaf without first inspecting its parent branch, a frozen LLM hallucinates a non-existent `leaf_id` with probability $p_{\text{hal}} \in (0, 1)$.
- **Blind Error Feedback** (`"Unknown node_id"`): Each hallucination wastes $1$ failed call plus $D_{\text{rem}} \ge 1$ tree-inspection hops to locate the true leaf (or repeats geometrically on blind retry), giving expected recovery step overhead per target leaf:
  $$\mathbb{E}[\Delta T_{\text{blind}}] = \frac{p_{\text{hal}}}{1 - p_{\text{hal}}}\,(1 + D_{\text{rem}}).$$
- **Top-$k$ Disambiguation Feedback:** Upon an unknown `leaf_id`, `SkillTreeRegistry.run_leaf()` deterministically computes lexical/token similarity against all registered leaves and returns the top-$k$ closest real `(leaf_id, title, summary)` matches inside the `ContractError` message. Let $q_{\text{hit}}(k) \in [0, 1]$ be the probability that the intended leaf is included in those top-$k$ suggestions (allowing immediate 1-step recovery without extra tree traversal).

### Statement (Theorem 19 — Exact Step Reduction & Zero-Pollution MDL Guarantee)
1. **Expected Recovery Step Reduction:** Top-$k$ disambiguation lowers expected hallucination recovery overhead to:
   $$\mathbb{E}[\Delta T_{\text{disambig}}(k)] = p_{\text{hal}} \left( 1 + \big(1 - q_{\text{hit}}(k)\big) \cdot \frac{1 + D_{\text{rem}}}{1 - p_{\text{hal}}} \right),$$
   yielding strict step savings $\Delta T_{\text{saved}} = \mathbb{E}[\Delta T_{\text{blind}}] - \mathbb{E}[\Delta T_{\text{disambig}}(k)] > 0$ whenever $q_{\text{hit}}(k) > \frac{1 - p_{\text{hal}}}{1 + D_{\text{rem}}}$ — and in particular as $q_{\text{hit}}(k) \to 1$, recovery cost collapses from $\frac{p_{\text{hal}}}{1 - p_{\text{hal}}}(1 + D_{\text{rem}})$ down to just $p_{\text{hal}}$!
2. **Zero Bogus-ID Pollution in Sleep:** Classifying `leaf_id not in tree.nodes` as a single canonical `hallucinated_leaf_id` failure mode (rather than emitting one per-string contract lesson per guessed name) bounds the description-length overhead at a single constant $O(1)$ guardrail instead of $O(H)$ bits across $H$ distinct hallucinated strings.

### Proof
Under blind geometric retries (each attempt failing with probability $p_{\text{hal}}$ and costing $1 + D_{\text{rem}}$ steps until a valid invocation), the number of failed attempts before success follows $\mathrm{Geometric}(1 - p_{\text{hal}})$ on $\{0, 1, 2, \dots\}$ with mean $\frac{p_{\text{hal}}}{1 - p_{\text{hal}}}$, giving $\mathbb{E}[\Delta T_{\text{blind}}] = \frac{p_{\text{hal}}}{1 - p_{\text{hal}}}(1 + D_{\text{rem}})$. Under top-$k$ disambiguation, with probability $1 - p_{\text{hal}}$ no hallucination occurs ($0$ extra steps); with probability $p_{\text{hal}}$, the first hallucinated call costs $1$ step and succeeds immediately on the next step with probability $q_{\text{hit}}(k)$ ($0$ further wasted steps), or falls back to blind recovery with probability $1 - q_{\text{hit}}(k)$ (expected $\frac{1 + D_{\text{rem}}}{1 - p_{\text{hal}}}$ further steps). Taking expectations gives $\mathbb{E}[\Delta T_{\text{disambig}}(k)]$. Comparing $\mathbb{E}[\Delta T_{\text{disambig}}] < \mathbb{E}[\Delta T_{\text{blind}}]$ cancels $p_{\text{hal}} > 0$ and simplifies directly to $1 + (1 - q_{\text{hit}}(k))\frac{1 + D_{\text{rem}}}{1 - p_{\text{hal}}} < \frac{1 + D_{\text{rem}}}{1 - p_{\text{hal}}} \iff q_{\text{hit}}(k) > \frac{1 - p_{\text{hal}}}{1 + D_{\text{rem}}}$. Part 2 is immediate by counting distinct guardrail templates ($1$ vs. $H$). $\blacksquare$

---

## 3. Theorem 20 — Safety-Gated Multi-Model Escalation Portfolio

### Setup
Consider two frozen foundation models available via PLE's gateway: a fast model $M_1$ (cost/latency $c_1$, safety pass rate $p_1$, conditional utility $u_1$) and a stronger model $M_2$ (cost $c_2 > c_1$, pass rate $p_2 > p_1$, conditional utility $u_2 \ge u_1$), paired with our deterministic verifier `verify.safety_gate_checker` (failure-detection recall $\rho_{\text{det}} \in (0, 1]$, zero false rejections).

**Safety-Gated Escalation Policy $\pi_{\text{esc}}$:** Always run $M_1$ first; invoke $M_2$ *only* when the deterministic safety gate reports $S_x = 0$ (which happens with probability $(1 - p_1)\rho_{\text{det}}$).

### Statement (Theorem 20 — Simultaneous Reliability Lift & Cost Dominance)
Assuming conditional independence of $M_2$'s outcome upon escalation:
1. **Expected Safety-Gated Reward:**
   $$\mathbb{E}[R_{\text{esc}}] = p_1 u_1 + (1 - p_1)\,\rho_{\text{det}}\, p_2 u_2.$$
   Whenever $u_1 = u_2 = u$ and $\rho_{\text{det}} = 1$, $\pi_{\text{esc}}$ achieves safety pass rate $1 - (1 - p_1)(1 - p_2) > \max(p_1, p_2)$ — strictly beating *even the stronger model alone*!
2. **Expected Cost & Strict Cost Dominance:**
   $$\mathbb{E}[C_{\text{esc}}] = c_1 + (1 - p_1)\,\rho_{\text{det}}\, c_2 \;<\; c_2 \iff \frac{c_1}{c_2} < 1 - (1 - p_1)\,\rho_{\text{det}}.$$
   Plug in our live `gemini-3.1-flash-lite` pass rate ($p_1 = 5/6 \approx 0.833$, $\rho_{\text{det}} = 1$, $c_1 / c_2 = 0.10$): $\pi_{\text{esc}}$ costs only **$0.267\, c_2$** (**73.3% cost savings** vs. running $M_2$ everywhere) while boosting safety pass rate from $83.3\%$ to $> 98\%$!

### Proof
By the law of total expectation over $M_1$'s outcome: with probability $p_1$, $M_1$ passes ($S_x = 1$), yielding reward $u_1$ and total cost $c_1$; with probability $(1 - p_1)\rho_{\text{det}}$, failure is detected and escalated to $M_2$, yielding expected reward $p_2 u_2$ and total cost $c_1 + c_2$; with probability $(1 - p_1)(1 - \rho_{\text{det}})$, failure goes undetected ($0$ reward, cost $c_1$). Summing yields $\mathbb{E}[R_{\text{esc}}]$ and $\mathbb{E}[C_{\text{esc}}]$. For $u_1 = u_2 = u, \rho_{\text{det}} = 1$, $p_1 + (1 - p_1)p_2 = 1 - (1 - p_1)(1 - p_2) > \max(p_1, p_2)$. Dividing $\mathbb{E}[C_{\text{esc}}] < c_2$ by $c_2$ gives $c_1/c_2 < 1 - (1 - p_1)\rho_{\text{det}}$. $\blacksquare$

---

## 4. Falsifiable Empirical Predictions for Iteration 6

| Prediction | Theorem | Experimental Test (`experiments/iteration_6_validation.py` + live Gemini) | Pass Criterion |
| :--- | :---: | :--- | :--- |
| **P19 (Non-Monotone Catalog Optimality)** | Thm 18 | Test `verify.catalog_pareto_optimizer` on all 4 real standards CSVs (AISC, NEC, ASHRAE, ASCE) AND construct a real non-monotone AISC W-shape case where binary search fails while Cost-Ordered Short-Circuit Scan hits exact $U = 1.000$. | Short-Circuit Scan achieves $1.000$ exact optimality on 100% of 24 real-standards tasks across all 4 catalogs; binary search fails on the non-monotone AISC case. |
| **P20 (Top-$k$ Disambiguation & Zero Pollution)** | Thm 19 | Test hallucinated leaf IDs (`"hvac_duct_calc"`, `"beam_calc"`, `"pipe_manning"`, `"csv_audit"`) against `SkillTreeRegistry.run_leaf()` top-3 suggestions AND test `GuardrailDistiller` emits 1 canonical routing lesson instead of $H$ bogus leaf names. | Top-3 disambiguation recall $q_{\text{hit}}(3) = 1.00$; `GuardrailDistiller` emits 0 bogus leaf names on `root`. |
| **P21 (Escalation Portfolio & Live Gemini Lift)** | Thm 20 & 18 | (a) Verify escalation portfolio beats both models in 20k-trial simulation; (b) Re-run live `gemini-3.1-flash-lite` 6-domain smoke test with Iteration 6 harness upgrades. | (a) Escalation achieves $> 98\%$ safety at $< 30\%$ strong-model cost; (b) Live Gemini uses `verify.catalog_pareto_optimizer` / disambiguation cleanly and lifts Round 0 score over our prior `0.7849` baseline! |
