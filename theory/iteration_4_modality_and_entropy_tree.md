# Iteration 4 — Mathematical Theory of Deterministic File-Modality Extraction & Shannon-Optimal Multi-Discipline Skill Trees

> **Goal:** Transition PLE-Coder from theoretical/synthetic validation to **real multi-format, 4-discipline PLE project folders** (CSV schedules, ASCII DXF CAD drawings, engineering specs, plus Mechanical, Electrical, Civil, and Structural physics solvers) while preserving our math-first workflow.
>
> **Core Theoretical Questions:**
> 1. **Theorem 13:** Quantify the exact downstream safety-gate leverage and MDL efficiency of offloading raw project-file parsing (CSV, DXF, specs) into deterministic file-modality leaves rather than reading raw files directly into LLM context.
> 2. **Theorem 14:** Given PLE's uneven discipline frequencies (Mechanical 35.3%, Electrical 31.8%, Civil 21.2%, Structural 11.8%) plus ubiquitous cross-cutting utilities, prove the **Shannon–Kraft–Huffman lower bound** on expected tree traversal tokens and verify our 4-discipline tree's depth allocation against it.

---

## 1. Theorem 13 — Deterministic File-Modality Extraction & Context-Compression Leverage

### Setup
Consider a PLE project workspace $W_x$ containing dense engineering artifacts (e.g., a 120-row electrical panel schedule CSV, a multi-layer DXF drawing, and a specification memo) totaling $T_{\text{raw}}$ raw tokens, from which $m \ge 1$ numerical parameters or geometric facts must be extracted accurately to feed downstream safety-critical calculations ($S_x = 1$).
- **Raw-File LLM Read:** Injects $T_{\text{raw}}$ tokens into the frozen LLM's context (incurring attention/context degradation factor $p_{\text{succ}}(T_{\text{raw}}) \in (0, 1]$) and suffers independent per-field transcription/parsing error $\delta_{\text{parse}}^{\text{LLM}} \in (0, 1)$ across the $m$ extracted parameters.
- **Deterministic File-Modality Leaf** (e.g., `csv_schedule_auditor`, `dxf_geometry_inspector`, `spec_text_extractor`): Parses files directly on disk ($0$ raw bytes in LLM context), validates headers/types via `ContractError`, and returns a compact structured JSON summary of $T_{\text{struct}} \ll T_{\text{raw}}$ tokens (compression ratio $\rho_{\text{comp}} := T_{\text{raw}} / T_{\text{struct}} > 1$) with zero numerical transcription error on valid records ($\delta_{\text{parse}}^{\text{leaf}} = 0$).

### Statement (Theorem 13 — Multiplicative Extraction Leverage & Cross-Discipline MDL Efficiency)
1. **Exact Safety-Gate Extraction Leverage:** Holding downstream solver accuracy fixed, replacing raw-file LLM reading with a verified file-modality leaf multiplies end-to-end safety-gate passage probability by:
   $$\Lambda_{\text{extract}}(m, T_{\text{raw}}, T_{\text{struct}}) := \frac{\mathbb{P}(S_x = 1 \mid \text{parser leaf})}{\mathbb{P}(S_x = 1 \mid \text{raw LLM read})} = \frac{p_{\text{succ}}(T_{\text{struct}})}{p_{\text{succ}}(T_{\text{raw}})} \cdot \frac{1}{(1 - \delta_{\text{parse}}^{\text{LLM}})^m} \;\ge\; \frac{p_{\text{succ}}(T_{\text{struct}})}{p_{\text{succ}}(T_{\text{raw}})} \cdot \exp\!\big(m\, \delta_{\text{parse}}^{\text{LLM}}\big).$$
2. **Corollary 13.1 (Cross-Discipline MDL Priority Ratio):** Let a shared file-modality leaf apply to fraction $f_{\text{mod}} \in (0, 1]$ of PLE tasks with bit-cost $\Delta \mathrm{DL}_{\text{mod}}$, and a single-discipline solver apply to fraction $f_{\text{disc}} \in (0, 1]$ with comparable bit-cost $\Delta \mathrm{DL}_{\text{disc}} \approx \Delta \mathrm{DL}_{\text{mod}}$ and comparable per-task lift $\Delta r$. Then the marginal generalization efficiency per complexity bit ($\Delta \hat{R}_n / \Delta \mathrm{DL}$) satisfies:
   $$\frac{\text{Eff}(\text{file-modality leaf})}{\text{Eff}(\text{discipline leaf})} \approx \frac{f_{\text{mod}}}{f_{\text{disc}}}.$$
   Since PLE disciplines span $f_{\text{disc}} \in [0.118, 0.353]$ while CSV/spec/CAD parsing spans $f_{\text{mod}} \in [0.75, 1.0]$, **shared file-modality leaves deliver $2.5\times\text{--}8\times$ higher MDL generalization efficiency per bit** than narrow single-discipline leaves and should be prioritized first in tree construction.

### Proof
1. Under raw-file reading, joint uncorrupted extraction of all $m$ required parameters under context load $T_{\text{raw}}$ succeeds with probability $p_{\text{succ}}(T_{\text{raw}})(1 - \delta_{\text{parse}}^{\text{LLM}})^m$. Under a deterministic parser leaf ($\delta_{\text{parse}}^{\text{leaf}} = 0$) returning $T_{\text{struct}}$ tokens, joint extraction succeeds with probability $p_{\text{succ}}(T_{\text{struct}})$. Taking the ratio and applying $1 - x \le e^{-x} \implies (1 - x)^{-m} \ge e^{m x}$ for $x \in [0, 1)$ gives Part 1.
2. Across the full task distribution, expected empirical reward gain is $\Delta \hat{R} = f \cdot \Delta r$. Dividing by $\Delta \mathrm{DL}$ gives efficiency ratio $\frac{f_{\text{mod}} \Delta r / \Delta \mathrm{DL}_{\text{mod}}}{f_{\text{disc}} \Delta r / \Delta \mathrm{DL}_{\text{disc}}} \approx f_{\text{mod}} / f_{\text{disc}}$. $\blacksquare$

---

## 2. Theorem 14 — Shannon–Kraft–Huffman Lower Bound on Multi-Discipline Skill Tree Routing Cost

### Setup
Let a $b$-ary Skill Tree $\mathcal{T}$ have leaf set $\mathcal{L}$ where each leaf $\ell \in \mathcal{L}$ sits at depth $d(\ell) \ge 1$ and is invoked with probability $p(\ell) > 0$ ($\sum_{\ell \in \mathcal{L}} p(\ell) = 1$) across the PLE task distribution (reflecting ubiquitous `shared.*`/`verify.*` calls plus Mechanical $35.3\%$, Electrical $31.8\%$, Civil $21.2\%$, and Structural $11.8\%$ discipline frequencies). Let each internal hop along a root-to-leaf path inspect at most $b$ child summaries of cost $c_{\text{int}}$ tokens, so the expected internal traversal cost is:
$$\mathbb{E}_{\ell \sim p}\big[C_{\text{int}}(\ell)\big] = b\, c_{\text{int}} \sum_{\ell \in \mathcal{L}} p(\ell)\, d(\ell).$$

### Statement (Theorem 14 — Entropy Lower Bound & Depth Allocation Principle)
1. **Shannon–Kraft Lower Bound:** For *every* valid $b$-ary Skill Tree $\mathcal{T}$ ($b \ge 2$), the expected internal routing token cost satisfies:
   $$\mathbb{E}_{\ell \sim p}\big[C_{\text{int}}(\ell)\big] \;\ge\; b\, c_{\text{int}}\, H_b(p) \;=\; \frac{b}{\ln b}\, c_{\text{int}}\, H_e(p), \qquad H_b(p) := -\sum_{\ell \in \mathcal{L}} p(\ell) \log_b p(\ell).$$
2. **Near-Optimality of Frequency-Stratified Depths:** Assigning depths $d^*(\ell) = \lceil -\log_b p(\ell) \rceil$ (or $b$-ary Huffman coding) yields a valid $b$-ary tree satisfying:
   $$b\, c_{\text{int}}\, H_b(p) \;\le\; \mathbb{E}_{\ell \sim p}\big[C_{\text{int}}^*(\ell)\big] \;<\; b\, c_{\text{int}}\,\big(H_b(p) + 1\big).$$
   Consequently, high-frequency cross-cutting leaves (`shared.*` and `verify.*`) **must reside at shallow depth ($d = 2$)** while lower-frequency discipline leaves (`domains.{mechanical,electrical,civil,structural}.*`) reside at depth $d = 3$ — whereas inverting this hierarchy incurs strictly higher expected context cost on every task.

### Proof
Every leaf set $\mathcal{L}$ of a valid $b$-ary tree corresponds to a prefix-free $b$-ary code of word lengths $\{d(\ell)\}_{\ell \in \mathcal{L}}$, hence satisfies **Kraft's inequality**:
$$Z := \sum_{\ell \in \mathcal{L}} b^{-d(\ell)} \le 1.$$
Define the normalized distribution $q(\ell) := b^{-d(\ell)} / Z$. By non-negativity of Kullback–Leibler divergence (Gibbs' inequality),
$$0 \le D_{\mathrm{KL}}(p \,\|\, q) = \sum_{\ell \in \mathcal{L}} p(\ell) \log_b \frac{p(\ell)}{b^{-d(\ell)} / Z} = -H_b(p) + \sum_{\ell \in \mathcal{L}} p(\ell)\, d(\ell) + \log_b Z.$$
Because $Z \le 1 \implies \log_b Z \le 0$, we obtain $\sum_{\ell} p(\ell)\, d(\ell) \ge H_b(p)$. Multiplying by $b\, c_{\text{int}}$ proves Part 1 (and note the prefactor $\frac{b}{\ln b}$ independently recovers Theorem 1's optimal integer branching factor $b^* = 3$!). For Part 2, setting $d^*(\ell) = \lceil -\log_b p(\ell) \rceil$ satisfies $\sum_\ell b^{-d^*(\ell)} \le \sum_\ell p(\ell) = 1$ (so a valid $b$-ary tree exists by Kraft's converse) and $d^*(\ell) < -\log_b p(\ell) + 1$, giving $\mathbb{E}[d^*(\ell)] < H_b(p) + 1$. $\blacksquare$

---

## 3. Falsifiable Empirical Predictions for Iteration 4

| Prediction | Theorem | Experimental Test (`experiments/iteration_4_validation.py`) | Pass Criterion |
| :--- | :---: | :--- | :--- |
| **P13 (Modality Compression & Reliability)** | Thm 13 | Parse real generated 120-row CSV panel schedule, multi-layer DXF floorplan (with HVAC/structural clash), and engineering spec; simulate 15k downstream safety checks. | Context compression $\rho_{\text{comp}} > 5\times$ on CSV & DXF; empirical reliability leverage matches $(1 - \delta_{\text{parse}})^{-m}$ within $0.05$. |
| **P14 (Entropy-Aligned Tree Efficiency)** | Thm 14 | Evaluate updated 4-discipline `tree.json` under PLE empirical task frequencies vs. Shannon–Kraft lower bound and vs. an inverted-depth tree. | Actual `tree.json` expected cost exceeds Shannon bound by $< 1.5$ hops and beats the inverted-depth tree by $> 25\%$. |
| **P15 (End-to-End 4-Discipline Project Suite)** | Thms 1–14 | Run `DevSuiteRunner` across 4 real multi-file project folders (Mechanical, Electrical, Civil, Structural) with deterministic verifiers + `SleepEngine`. | 4/4 projects pass hard safety gates ($S_x = 1$), achieve mean PLE score $\ge 0.85$, and produce credited UCB stats & mined leaf chains in Sleep. |
