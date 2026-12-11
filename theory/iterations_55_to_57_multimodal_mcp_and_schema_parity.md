# Iterations 55–57: Progressive-Disclosure MCP Discovery, Ephemeral Multimodal Vision, and Full-Format Schema Parity (Theorems 75–77)

## Motivation (Forensic Gaps Across 40 Live PLE Harbor Trials)

Forensic inspection of our 40 live Docker Harbor trials across 15 of 29 PLE dev tasks revealed three high-leverage, 100% general architectural gaps that directly account for the majority of remaining non-frontier score loss:

1. **Alphabetical MCP Tool Starvation (`fill-compaction-acceptance`, `footing-settlement-verification`):**
   - Full-world PLE environments expose 30–80+ tools through a single MCP gateway (`http://127.0.0.1:8000/mcp/`).
   - Dumping verbose JSON `inputSchema` objects in `mcp_list_tools` overflows observation truncation limits (`12,000` chars) after the first few alphabetical tools (`calendar_v2_*`), leaving email, RFI, document-control, and correspondence tools completely invisible.
   - In live trials, this caused the agent to hallucinate non-existent tools (`Unknown tool: 'gmail_v2_search_threads'`), fail with missing required arguments (`directory: Missing required argument`), and discover MCP only at Step 30 *after* writing its final deliverable.
2. **Multimodal Drawing Blindness (`data-hall-device-takeoff`, `footing-settlement-verification`):**
   - Text-only `pypdf` extraction cannot read floor-plan device symbols, CAD drawings, or rasterized title/revision blocks (`S-101 Rev.2` revision date `-9 pts`; `data-hall-device-takeoff` Step 38 explicitly admitted *"Due to the lack of visual access to the drawings, placeholder quantities were used"*).
3. **Structured Template Schema Drift (`.json` / `.csv` parseability collapse):**
   - Turn-0 Dossier Bootstrap and pre-finish parity auditing previously covered `templates/*.xlsx` only, leaving `.json` and `.csv` deliverable templates uninspected. On `foundation-strategy`, the agent achieved `valid = 1.0` and `register_precision = 1.0` (`9` grounded rows) yet scored `0.000` purely because `parseable_rate = 0.0` on pad deliverables.

---

## Theorem 75 (Progressive-Disclosure MCP Catalog Reachability & Compression Bound)

**Setup.** Let an MCP gateway expose $M$ tools with average raw JSON-schema byte length $S_{\text{full}}$ and compact catalog summary length $S_{\text{idx}} \ll S_{\text{full}}$ (tool name + required/optional parameter names + 1-line description), under an observation cap of $C_{\text{obs}}$ bytes.

**Claim.**
1. Under flat `tools/list` dumping, the fraction of discoverable tools is bounded above by
   $$\rho_{\text{flat}} = \min\!\left(1,\;\frac{C_{\text{obs}}}{M \cdot S_{\text{full}}}\right).$$
   For typical PLE gateways ($M = 40$, $S_{\text{full}} = 1{,}200\text{ B}$, $C_{\text{obs}} = 12{,}000\text{ B}$), $\rho_{\text{flat}} = 0.25$: **75% of tools are silently truncated**, imposing alphabetical starvation on all communication/provenance tools (`email_*`, `mail_*`, `rfi_*`, `message_*`).
2. Under **Two-Stage Progressive MCP Disclosure**—(a) auto-injecting a compact catalog index at Turn 0 ($S_{\text{idx}} \approx 90\text{ B}$/tool) and (b) loading exact JSON `inputSchema` on demand via `mcp_describe_tool` (or automatically on argument validation error)—discoverability reaches
   $$\rho_{\text{prog}} = \min\!\left(1,\;\frac{C_{\text{obs}}}{M \cdot S_{\text{idx}}}\right) = 1.0 \quad \forall M \le \frac{C_{\text{obs}}}{S_{\text{idx}}} \approx 133,$$
   achieving a catalog compression ratio $R_{\text{MCP}} = S_{\text{full}} / S_{\text{idx}} \ge 12\times$ and reducing total schema prompt overhead across $k \ll M$ invoked tools from $O(M S_{\text{full}})$ to $O(M S_{\text{idx}} + k S_{\text{full}})$.

**Proof.** Immediate from pigeonhole truncation over ordered tool lists of byte length $M S_{\text{full}}$ vs. $M S_{\text{idx}}$ and linearity of token accumulation across $k$ on-demand schema fetches. $\blacksquare$

---

## Theorem 76 (Ephemeral $W_{\text{img}} = 1$ Multimodal Vision Complexity & ROI Crop DPI Gain)

**Setup.** Suppose a task requires inspecting $V$ visual engineering artifacts (PDF drawing pages, DXF plans, PNG/JPG images) carrying total rubric/check weight $w_V \in [0, 1]$ over a $T$-step trajectory, where each visual frame incurs $T_{\text{img}}$ input tokens at fixed output resolution $P \times P$ pixels.

**Claim.**
1. **Asymptotic Token Savings:** Persistent multimodal history (retaining base64 `image_url` blocks across subsequent turns) incurs cumulative input token cost
   $$C_{\text{persist}} = \sum_{j=1}^{V} (T - t_j)\,T_{\text{img}} = \Theta(V\,T\,T_{\text{img}}),$$
   which violates tight-TPM quotas (`16k` TPM on Gemma 4) and scales linearly with horizon $T$. **Ephemeral $W_{\text{img}} = 1$ vision attachment**—retaining the raw `image_url` block only for the immediately following LLM turn and compacting prior image frames into structured text receipts (`[Visual frame inspected: path, page, crop, WxH]`)—reduces total visual input tokens to
   $$C_{\text{ephem}} = V \cdot T_{\text{img}} = O(V\,T_{\text{img}}),$$
   an exact **$\bar{\tau} = \frac{1}{V}\sum_{j=1}^V (T - t_j) = \Theta(T)$ reduction** ($\approx 20\times\text{–}60\times$ lower cost for $T = 60\text{–}160$).
2. **Region-of-Interest (ROI) Linear DPI Amplification:** Cropping a normalized bounding box $[x_0, y_0, x_1, y_1] \subset [0, 1]^4$ of relative area $\alpha = (x_1 - x_0)(y_1 - y_0) \in (0, 1]$ before resizing to the same pixel budget $P \times P$ multiplies effective linear pixel density (DPI) on fine title-block text, revision dates, and device tags by
   $$G_{\text{DPI}}(\alpha) = \frac{1}{\sqrt{\alpha}}$$
   at **zero additional vision token cost** (e.g., $\alpha = 0.09 \implies G_{\text{DPI}} = 3.33\times$).
3. **Expected Score Lift:** Lifting visual criterion accuracy from blind guessing $p_{\text{blind}}$ to multimodal inspection $p_{\text{vis}} > p_{\text{blind}}$ yields net expected score gain $\Delta \mathbb{E}[S] = w_V (p_{\text{vis}} - p_{\text{blind}}) > 0$.

**Proof.** Part 1 follows by summing indicator persistence over turns $t \in [t_j, T]$ vs. $t = t_j$ only. Part 2 follows from conservation of pixel count $P^2$ over physical drawing area $\alpha A_0$, giving linear pixel density $\sqrt{P^2 / (\alpha A_0)} = \alpha^{-1/2} \sqrt{P^2 / A_0}$. Part 3 follows by linearity of expectation. $\blacksquare$

---

## Theorem 77 (Full-Format Template Schema-Parity Parseability Bound)

**Setup.** Under PLE's multiplicative scoring rule $S = P \cdot (0.4\,p + 0.6\,\mathbb{I}[h=1]\,O')$, let a task require $K$ schema keys/columns across structured deliverable templates (`.xlsx`, `.csv`, `.json`). Suppose an unguided model has independent per-key naming/structure drift probability $\epsilon_s \in (0, 1)$, and Turn-0 full-format schema injection plus pre-finish key/header parity auditing achieves repair efficacy $\beta_s \in (0, 1)$.

**Claim.**
1. Without schema parity auditing, end-to-end parseability decays exponentially:
   $$P_{\text{raw}} = (1 - \epsilon_s)^K.$$
2. With Turn-0 `.xlsx`/`.csv`/`.json` schema extraction and pre-finish key/column parity enforcement, parseability rises to
   $$P_{\text{gated}} = \big(1 - (1 - \beta_s)\epsilon_s\big)^K,$$
   yielding a strict multiplicative recovery ratio
   $$\frac{P_{\text{gated}}}{P_{\text{raw}}} = \left(1 + \frac{\beta_s\,\epsilon_s}{1 - \epsilon_s}\right)^K \ge \exp\!\left(K \cdot \frac{\beta_s\,\epsilon_s}{1 - \epsilon_s + \beta_s\,\epsilon_s}\right),$$
   which eliminates catastrophic $P = 0 \implies S = 0$ collapse even when $K \ge 15$ (e.g., $K = 20, \epsilon_s = 0.08, \beta_s = 0.85 \implies P_{\text{raw}} = 0.189 \to P_{\text{gated}} = 0.785$, a **$4.16\times$ parseability lift**).

**Proof.** Direct comparison of independent Bernoulli survival probabilities $(1 - \epsilon_s)^K$ and $(1 - (1-\beta_s)\epsilon_s)^K$, using $1 + x \ge \exp(x / (1 + x))$ for $x = \frac{\beta_s \epsilon_s}{1 - \epsilon_s} > 0$. $\blacksquare$
