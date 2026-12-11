# Iteration 58: Nyquist Symbol Legibility & Multi-Scale Quadrant Visual Tiling (Theorem 78)

## Motivation (Live Forensic Observation from `thm76-vision-oob`)

In our live Docker Harbor A/B validation of Theorem 76 (`thm76-vision-oob` on `data-hall-device-takeoff`), out-of-band `bridge.read_file` multimodal vision lifted `gemini-3.1-flash-lite` by **`+49%` (`0.070 → 0.104`)** while cutting runtime **`2.46×` (`300 s → 122 s`)** and input tokens **`23%` (`517k → 395k`, `69.5%` cache)**. However, inspecting the final trace exposed a deeper physical-vision bottleneck:

> *"After a thorough review of the provided drawings (E-201 through E-204, E-211, E-231–233), no electrical devices were identified on the plans. Consequently, all quantities are zero..."*

Full-size engineering drawings (ARCH D / E1 sheets rendered at `150–200 DPI`, e.g., $4800 \times 3200\text{ px}$) contain dense electrical/architectural symbols and title-block revision text whose native size is only $d_0 \approx 16\text{–}24\text{ px}$. Downscaling the entire sheet to the vision encoder cap $P = 1536\text{ px}$ shrinks those symbols to $d_{\text{full}} \approx 5\text{–}7\text{ px}$, falling below the VLM legibility threshold $d_{\min} \approx 12\text{–}16\text{ px}$ and inducing catastrophic false-negative zero-count conclusions.

---

## Theorem 78 (Nyquist Symbol Legibility, Minimum Tiling Grid & Overlap Boundary Integrity)

**Setup.** Let an engineering drawing have native resolution $W_0 \times H_0$ ($D_0 = \max(W_0, H_0)$) containing critical symbols or title-block glyphs of native linear size $d_0$ pixels, viewed through a multimodal encoder with per-frame resolution cap $P$ (`max_dim`) and legibility threshold $d_{\min}$ pixels.

**Claim.**
1. **Full-Page Downscale Collapse:** At full-page view, the downscale ratio is $r = \max(1, D_0 / P)$ and the rendered symbol size is $d_{\text{full}} = d_0 / r$. Whenever
   $$r > \frac{d_0}{d_{\min}},$$
   rendered features fall below Nyquist/VLM legibility ($d_{\text{full}} < d_{\min}$), causing systematic false-negative visual blindness.
2. **Minimum Legible Tiling Grid $g^*$:** Partitioning the drawing into a $g \times g$ grid of tiles (each resized to cap $P$) restores linear feature size to
   $$d_{\text{tile}}(g) = \min\!\left(d_0,\; \frac{g\,d_0}{r}\right),$$
   achieving full legibility $d_{\text{tile}}(g) \ge d_{\min}$ at minimum integer grid order
   $$g^* = \max\!\left(1,\;\left\lceil r \cdot \frac{d_{\min}}{d_0} \right\rceil\right).$$
   Under Theorem 76 ephemeral $W_{\text{img}} = 1$ compaction, inspecting all $g^{*2}$ tiles incurs strictly $O(g^{*2} T_{\text{img}})$ total vision tokens (independent of horizon $T$).
3. **Overlap Margin Eliminates Boundary-Split Symbol Loss:** On a non-overlapping $g \times g$ grid, a symbol of normalized diameter $s = d_0 / D_0$ placed uniformly on $[0, 1]^2$ is sliced by an internal tile seam with probability
   $$p_{\text{split}}(0) = 1 - (1 - (g - 1)s)^2 \approx 2(g - 1)s.$$
   Adding a symmetric overlap margin $\delta \ge s / 2$ per internal edge (e.g., $\delta = 0.05$ on a `2×2` grid: `[0, 0, 0.55, 0.55]`, `[0.45, 0, 1, 0.55]`, `[0, 0.45, 0.55, 1]`, `[0.45, 0.45, 1, 1]`) guarantees that **every symbol of normalized size $s \le 2\delta$ lies strictly intact inside at least one tile ($p_{\text{split}}(\delta) = 0$)**.

**Proof.**
1. Resizing preserves aspect ratio by factor $1 / r = \min(1, P / D_0)$, so $d_{\text{full}} = d_0 / r < d_{\min} \iff r > d_0 / d_{\min}$.
2. Each tile spans native extent $D_0 / g$; resizing to cap $P$ yields scale factor $\min(1, g P / D_0) = \min(1, g / r)$, so $d_{\text{tile}}(g) = d_0 \min(1, g/r) \ge d_{\min} \iff g \ge r (d_{\min}/d_0)$ (for $d_0 \ge d_{\min}$).
3. A symbol centered at $x \in [0, 1]$ with half-width $s/2$ crosses the midpoint $0.5$ iff $x \in (0.5 - s/2, 0.5 + s/2)$. With overlap $\delta \ge s/2$, the left tile covers $[0, 0.5 + \delta] \supset [0, 0.5 + s/2]$ and the right tile covers $[0.5 - \delta, 1] \supset [0.5 - s/2, 1]$; thus every point $x \le 0.5$ has its full interval $[x - s/2, x + s/2] \subset [0, 0.5 + \delta]$, and symmetrically for $x > 0.5$. The same holds along $y$, giving $p_{\text{split}}(\delta) = 0$. $\blacksquare$

## Architectural Implementation
1. **Automatic Scale Telemetry in `_render_visual_via_bridge`:** Return `orig_width`, `orig_height`, `downscale_factor`, and whenever `downscale_factor >= 1.5` on an uncropped full-page view, attach `recommended_grid` ($g^*$) and ready-to-use `quadrant_crops` (5% overlap) + `title_block_crop` (`[0.65, 0.70, 1.0, 1.0]`).
2. **One-Argument `tile` Shorthand in `inspect_visual`:** Accept `tile="2x2:1"`..`"2x2:4"` (or `"3x3:1"`..`"3x3:9"` or `"title_block"`) so any LLM can zoom into overlapping tiles without manual float-box arithmetic.
3. **Soft Pre-Finish Zero-Count Visual Verification Gate:** If the agent viewed high-resolution drawing(s) (`downscale_factor >= 1.5`) *only* at full-page scale (`cropped_visual_views == 0`) and attempts `finish` claiming zero detected items/devices, block `finish` once and instruct quadrant tiling before concluding zero quantities.
