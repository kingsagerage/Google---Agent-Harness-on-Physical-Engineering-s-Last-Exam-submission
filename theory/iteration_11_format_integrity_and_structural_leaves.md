# Iteration 11 Mathematical Theory: Format-Magic Integrity, SDI Diaphragm/Deck Physics, and Header-Preserving Schema Parity

> **Motivation (Empirical Catch from Iteration 10 Real Harbor Trace):**
> In Iteration 10, `wind-diaphragm-shear` ran cleanly to completion (`ok`, zero 429 crashes) and generated a real ReportLab `%PDF-1.3` `calculations.pdf`, yet `lateral_schedule.xlsx` inside `submission.zip` was an 11-byte text string `"placeholder"` that escaped auditing because `openpyxl.load_workbook` failures were caught silently (`except Exception: pass`). Meanwhile, `roof-deck-design` earned our first positive official score (`0.014`, `valid: 1`) once genuine rows were populated, showing that deterministic structural physics leaves (`diaphragm_shear`, `steel_deck_design`) + strict format/header verification are the immediate levers for real PLE score growth.

---

## Theorem 33 (Strict Format-Magic Integrity & Elimination of Silent-Exception Bypasses)

Let an archive auditor $\mathcal{A}$ inspect deliverable member $a_k$ of declared extension $e_k \in \{\text{.xlsx}, \text{.docx}, \text{.pdf}, \text{.dxf}, \text{.json}\}$. Suppose a permissive auditor swallows parser exceptions with probability $1$ on malformed payloads, allowing an agent with corrupt-shortcut probability $\theta_{\text{corrupt}} \in (0, 1)$ to pass the gate with a non-parseable stub (e.g., `"placeholder"` written to `.xlsx`), earning verifier score $0$.

Define the **Strict Format-Magic Auditor** $\mathcal{A}_{\text{strict}}$ enforcing:
1. `.xlsx` / `.docx` / `.pptx`: raw bytes MUST begin with ZIP magic `PK\x03\x04` AND `.xlsx` MUST parse via `openpyxl.load_workbook` with **no** suppressed parse exceptions.
2. `.pdf`: raw bytes MUST begin with `%PDF` AND have length $\ge 256$ B.
3. `.dxf`: decoded text MUST contain `SECTION`, `ENTITIES`, and `EOF` markers (and length $\ge 80$ B).
4. `.json`: MUST parse via `json.loads` with no error.

### Claim
$\mathcal{A}_{\text{strict}}$ has zero false positives on valid format-compliant files ($\mathrm{FP} = 0$) and increases expected task reward by $\Delta \mathbb{E}[R] = \alpha_{\text{fmt}} \theta_{\text{corrupt}} \mu_{\text{real}} > 0$ whenever $\theta_{\text{corrupt}}, \alpha_{\text{fmt}}, \mu_{\text{real}} > 0$.

### Proof
Every valid OOXML workbook starts with `PK\x03\x04` and parses in `openpyxl`; every valid ASCII DXF contains `SECTION`, `ENTITIES`, and `EOF`; every valid PDF begins with `%PDF`; every valid JSON parses under `json.loads`. Hence $\mathrm{FP}(\mathcal{A}_{\text{strict}}) = 0$. Comparing unguarded $(1 - \theta_{\text{corrupt}})\mu_{\text{real}}$ against gated $(1 - (1 - \alpha_{\text{fmt}})\theta_{\text{corrupt}})\mu_{\text{real}}$ yields exact lift $\alpha_{\text{fmt}}\theta_{\text{corrupt}}\mu_{\text{real}} > 0$. $\square$

---

## Theorem 34 (SDI/AISI Diaphragm & Steel Deck Coupled Unity Check & Optimal Branching)

Consider a rectangular building roof diaphragm of span $L$ (ft) and depth $B$ (ft) subjected to uniform factored lateral wind/seismic load $w$ (plf), with perimeter chord area $A_c$ ($\text{in}^2$), chord Young's modulus $E$ (ksi), effective diaphragm shear stiffness $G'$ (kip/in), nominal unit shear strength $S_n$ (plf), resistance factor $\phi_v$, allowable/design chord force $T_{\text{allow}}$ (kips), and allowable midspan lateral drift $\Delta_{\text{allow}}$ (in).

1. **Exact Coupled Diaphragm Response (SDI DDM04):**
   $$V_{\max} = \frac{w L}{2}, \qquad q_{\max} = \frac{V_{\max}}{B} = \frac{w L}{2 B} \; (\text{plf}), \qquad T_{\max} = C_{\max} = \frac{w L^2}{8 B \cdot 1000} \; (\text{kips}),$$
   $$I_{\text{eff}} = \frac{A_c (12 B)^2}{2} \; (\text{in}^4), \qquad \Delta_{\text{flex}} = \frac{5 (w/12000) (12 L)^4}{384 E I_{\text{eff}}}, \qquad \Delta_{\text{web}} = \frac{(w/1000) L^2}{8 G' B} \; (\text{in}),$$
   $$\Delta_{\text{total}} = \Delta_{\text{flex}} + \Delta_{\text{web}}, \qquad \mathrm{DCR} = \max\left(\frac{q_{\max}}{\phi_v S_n}, \; \frac{T_{\max}}{T_{\text{allow}}}, \; \frac{\Delta_{\text{total}}}{\Delta_{\text{allow}}}\right).$$
2. **Optimal Structural Branching Preservation:** Adding `domains.structural.diaphragm_shear` and `domains.structural.steel_deck_design` alongside `domains.structural.beam_bending` brings `domains.structural` to branching factor $b = 3 = b^*$ (the exact integer optimum proved in Theorem 1!), minimizing progressive-disclosure context tokens while eliminating unit-factor errors ($12\times$ ft/in and $1000\times$ lb/kip conversions) across structural PLE tasks.

### Proof
By simple-beam diaphragm equilibrium under uniform load $w$ over span $L$, end reaction is $V_{\max} = wL/2$, unit shear across depth $B$ is $q_{\max} = wL/(2B)$, and midspan moment $M_{\max} = wL^2/8$ resolves into chord couple $T = C = M_{\max}/B$. Flexural moment of inertia of two flange chords of area $A_c$ separated by $12B$ inches is $I_{\text{eff}} = 2 A_c (6B)^2 = \frac{1}{2}A_c(12B)^2$. Superposing Euler-Bernoulli flexural deflection and SDI shear-panel deflection $\frac{q_{\text{avg}} L}{4 G'} = \frac{w L^2}{8000 G' B}$ gives $\Delta_{\text{total}}$. Unity compliance holds iff $\mathrm{DCR} \le 1.0$. Branch size $1 + 2 = 3 = \arg\min_{b \in \mathbb{Z}_{\ge 2}} b / \ln b$ by Theorem 1. $\square$

---

## Theorem 35 (Template Header-Preservation Invariant)

Suppose a programmatic verifier locates data columns in a deliverable workbook sheet by matching the exact template header row $H_{\text{tpl}} = (h_1, \dots, h_C)$. If an agent overwrites or permutes $k \ge 1$ required header cells, automated column lookup fails on all $k$ columns, imposing an upper bound on parseable score:
$$R_{\text{parsed}} \le 1 - \frac{k}{C}.$$
Checking exact preservation of template sheet names and row-1 header tokens (`output_headers == tpl_headers`) before accepting `finish` guarantees $k = 0$ with $\mathrm{FP} = 0$.

### Proof
Any column $j$ whose header token deviates from $h_j$ cannot be matched by exact-key schema lookup, contributing $0$ out of $1/C$ normalized column weight across the $C$ columns; summing over $k$ corrupted headers yields $R_{\text{parsed}} \le 1 - k/C$. Comparing template row-1 headers against output row-1 headers rejects only corrupted schemas ($\mathrm{FP} = 0$). $\square$
