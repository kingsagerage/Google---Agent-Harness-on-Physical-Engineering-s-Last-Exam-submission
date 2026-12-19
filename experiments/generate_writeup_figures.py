"""Generate publication-grade, calm-palette SVG + 3000px Retina PNG figures for PLE-Coder Stage-1 Write-Up.

Uses a restrained IEEE/Nature technical-report visual system:
- Pure white canvas, crisp 1.1px neutral hairline borders, flat subtle grey surfaces
- Muted 3-color semantic palette: Primary Navy (#24476e), Muted Sage (#2f6f5e), Muted Ochre (#a86428)
- 100% artifact-verified 97-trial Harbor data (Theorems 81-103 & Corollaries 81-C-83-C, 88-B)
"""

from __future__ import annotations

import html
import shutil
import subprocess
import tempfile
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parents[1] / "writeup" / "figures"
FONT = "Inter, 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif"

COMMON_DEFS = """
  <defs>
    <marker id="arrDark" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="#475569"/>
    </marker>
    <marker id="arrSage" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="#2f6f5e"/>
    </marker>
    <marker id="arrNavy" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="#24476e"/>
    </marker>
  </defs>
"""


def write_fig1_architecture() -> Path:
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="14 8 1172 614" font-family="{FONT}">
  {COMMON_DEFS}
  <rect width="1200" height="630" fill="#ffffff"/>

  <!-- Title -->
  <text x="600" y="36" text-anchor="middle" font-size="20.5" font-weight="700" fill="#111827" letter-spacing="-0.2">PLE-Coder Architecture: Wake–Sleep Skill Tree &amp; Three-Gate Verification Harness</text>
  <text x="600" y="57" text-anchor="middle" font-size="12.2" fill="#4b5563">Two-Container Protocol v1  •  30 Leaves (b_max = 5)  •  Thm 100–103 Three-Gate &amp; 7-Axis Pareto Control  •  Offline Sleep</text>

  <!-- HARNESS CONTAINER (Left Main Box) -->
  <rect x="28" y="78" width="750" height="404" rx="8" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.3"/>
  <rect x="28" y="78" width="750" height="34" rx="8" fill="#f1f5f9"/>
  <rect x="28" y="102" width="750" height="10" fill="#f1f5f9"/>
  <rect x="28" y="78" width="750" height="3.5" rx="2" fill="#24476e"/>
  <line x1="28" y1="112" x2="778" y2="112" stroke="#cbd5e1" stroke-width="1"/>
  <text x="46" y="100" font-size="12.5" font-weight="700" fill="#1e293b" letter-spacing="0.3">HARNESS CONTAINER</text>
  <text x="762" y="100" text-anchor="end" font-size="11.2" fill="#475569">113 MiB  •  egress: model API only  •  58.4% mean (87.7% peak) cache</text>

  <!-- Step 1: Turn-0 Bootstrap -->
  <rect x="46" y="128" width="212" height="176" rx="6" fill="#f9fafb" stroke="#d1d5db" stroke-width="1.1"/>
  <circle cx="67" cy="149" r="10.5" fill="#24476e"/>
  <text x="67" y="153" text-anchor="middle" font-size="10.5" font-weight="700" fill="#ffffff">1</text>
  <text x="85" y="153" font-size="12.5" font-weight="700" fill="#111827">Turn-0 Bootstrap</text>
  <g font-size="11" fill="#374151">
    <text x="60" y="178">• Prefix-factored dirs (Thm 99)</text>
    <text x="60" y="198">• RFC-5322 .eml, drawings &amp;</text>
    <text x="69" y="213">installed_tools (Thm 97)</text>
    <text x="60" y="233">• ~200 B MCP histogram +</text>
    <text x="69" y="248">verified-only conflict digest</text>
  </g>
  <line x1="58" y1="270" x2="246" y2="270" stroke="#e5e7eb" stroke-width="1"/>
  <text x="152" y="289" text-anchor="middle" font-size="10.3" font-weight="600" fill="#24476e">&lt;2 s • Zero Turn-0 dilution</text>

  <!-- Step 2: Wake Agent Loop -->
  <rect x="282" y="128" width="232" height="176" rx="6" fill="#f9fafb" stroke="#d1d5db" stroke-width="1.1"/>
  <circle cx="303" cy="149" r="10.5" fill="#24476e"/>
  <text x="303" y="153" text-anchor="middle" font-size="10.5" font-weight="700" fill="#ffffff">2</text>
  <text x="321" y="153" font-size="12.5" font-weight="700" fill="#111827">Wake Agent Loop</text>
  <g font-size="11" fill="#374151">
    <text x="296" y="177">• Parallel tool_calls + AST py fix</text>
    <text x="296" y="195">• Thm 87 BATS reserve trigger</text>
    <text x="296" y="213">• OOB Nyquist vision (W_img=1)</text>
    <text x="296" y="231">• Block-epoch KV (E*=12) + distill</text>
    <text x="296" y="249">• SHA-256 read/cmd + bin guard</text>
  </g>
  <line x1="294" y1="270" x2="502" y2="270" stroke="#e5e7eb" stroke-width="1"/>
  <text x="398" y="289" text-anchor="middle" font-size="10.3" font-weight="600" fill="#24476e">7-axis Pareto • 62s / 201s backoff</text>

  <!-- Step 4: 9-Layer Three-Gate Closure -->
  <rect x="538" y="128" width="222" height="176" rx="6" fill="#f9fafb" stroke="#d1d5db" stroke-width="1.1"/>
  <circle cx="559" cy="149" r="10.5" fill="#24476e"/>
  <text x="559" y="153" text-anchor="middle" font-size="10.5" font-weight="700" fill="#ffffff">4</text>
  <text x="577" y="153" font-size="12.5" font-weight="700" fill="#111827">9-Layer Closure Gate</text>
  <g font-size="10.6" fill="#374151">
    <text x="552" y="175">✓ Zip-root &amp; native parsers (Thm 102)</text>
    <text x="552" y="191">✓ SHA-256 &amp; in-place min() fill</text>
    <text x="552" y="207">✓ Multi-mode DCR &amp; qty×price check</text>
    <text x="552" y="223">✓ Register breadth &amp; sup. quarantine</text>
    <text x="552" y="239">✓ Anti-satisficing strata (Thm 98)</text>
    <text x="552" y="255">✓ Post-write + MCP + zoom check</text>
  </g>
  <line x1="550" y1="270" x2="748" y2="270" stroke="#e5e7eb" stroke-width="1"/>
  <text x="649" y="289" text-anchor="middle" font-size="10.3" font-weight="600" fill="#2f6f5e">Blocks premature finish → repair</text>

  <!-- Arrows inside Harness -->
  <line x1="258" y1="216" x2="279" y2="216" stroke="#475569" stroke-width="1.5" marker-end="url(#arrDark)"/>
  <line x1="514" y1="216" x2="535" y2="216" stroke="#475569" stroke-width="1.5" marker-end="url(#arrDark)"/>
  <line x1="398" y1="304" x2="398" y2="323" stroke="#2f6f5e" stroke-width="1.5" marker-end="url(#arrSage)"/>

  <!-- Step 3: Progressive-Disclosure Hierarchical Skill Tree -->
  <rect x="46" y="326" width="714" height="140" rx="6" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.1"/>
  <circle cx="67" cy="347" r="10.5" fill="#2f6f5e"/>
  <text x="67" y="351" text-anchor="middle" font-size="10.5" font-weight="700" fill="#ffffff">3</text>
  <text x="85" y="351" font-size="12.5" font-weight="700" fill="#111827">Progressive-Disclosure Hierarchical Skill Tree</text>
  <text x="746" y="351" text-anchor="end" font-size="10.8" fill="#4b5563">v0.5.0  •  30 Verified Leaves  •  b_max = 5 (2.5× lower shadowing)</text>

  <rect x="60" y="366" width="168" height="86" rx="5" fill="#f9fafb" stroke="#e5e7eb"/>
  <text x="144" y="384" text-anchor="middle" font-size="11.2" font-weight="700" fill="#1e293b">shared (5, depth 2)</text>
  <text x="144" y="403" text-anchor="middle" font-size="10.2" fill="#4b5563">manifest • unit converter</text>
  <text x="144" y="419" text-anchor="middle" font-size="10.2" fill="#4b5563">CSV auditor • DXF parser</text>
  <text x="144" y="435" text-anchor="middle" font-size="10.2" fill="#4b5563">spec text extractor</text>

  <rect x="238" y="366" width="174" height="86" rx="5" fill="#f9fafb" stroke="#e5e7eb"/>
  <text x="325" y="384" text-anchor="middle" font-size="11.2" font-weight="700" fill="#1e293b">verify (5, depth 2)</text>
  <text x="325" y="403" text-anchor="middle" font-size="10.2" fill="#4b5563">safety gate • Pareto opt.</text>
  <text x="325" y="419" text-anchor="middle" font-size="10.2" fill="#4b5563">physics conservation check</text>
  <text x="325" y="435" text-anchor="middle" font-size="10.2" fill="#4b5563">register check • req. miner</text>

  <rect x="422" y="366" width="324" height="86" rx="5" fill="#f9fafb" stroke="#e5e7eb"/>
  <text x="584" y="384" text-anchor="middle" font-size="11.2" font-weight="700" fill="#1e293b">domains (4 disciplines × 5 leaves = 20, depth 3)</text>
  <text x="434" y="403" font-size="10.1" fill="#374151"><tspan font-weight="700" fill="#111827">Struct:</tspan> beam, diaphragm, deck, seismic, ACI318</text>
  <text x="434" y="419" font-size="10.1" fill="#374151"><tspan font-weight="700" fill="#111827">Mech:</tspan> duct, LCC, flush, cooling tower, psychro</text>
  <text x="434" y="435" font-size="10.1" fill="#374151"><tspan font-weight="700" fill="#111827">Elec / Civil:</tspan> V-drop, NEC, fault, Manning, footing</text>
  <text x="434" y="447" font-size="9.2" fill="#6b7280">+ DER, transformer, spillway, Proctor, retaining wall</text>

  <!-- WS v1 Bridge Arrow -->
  <line x1="780" y1="204" x2="831" y2="204" stroke="#24476e" stroke-width="1.8" marker-start="url(#arrNavy)" marker-end="url(#arrNavy)"/>
  <rect x="784" y="179" width="44" height="18" rx="4" fill="#ffffff" stroke="#cbd5e1"/>
  <text x="806" y="191.5" text-anchor="middle" font-size="9.8" font-weight="700" fill="#24476e">WS v1</text>

  <!-- TASK CONTAINER (Top Right) -->
  <rect x="834" y="78" width="338" height="250" rx="8" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.3"/>
  <rect x="834" y="78" width="338" height="34" rx="8" fill="#f1f5f9"/>
  <rect x="834" y="102" width="338" height="10" fill="#f1f5f9"/>
  <rect x="834" y="78" width="338" height="3.5" rx="2" fill="#2f6f5e"/>
  <line x1="834" y1="112" x2="1172" y2="112" stroke="#cbd5e1" stroke-width="1"/>
  <text x="850" y="100" font-size="12.5" font-weight="700" fill="#1e293b" letter-spacing="0.3">TASK CONTAINER</text>
  <text x="1156" y="100" text-anchor="end" font-size="11" fill="#475569">isolated • no network</text>

  <text x="850" y="136" font-size="12" font-weight="700" fill="#111827">Engineering World &amp; Bridge</text>
  <g font-size="11" fill="#374151">
    <text x="850" y="158">• Source docs: PDF, XLSX, DOCX, CAD, IFC</text>
    <text x="850" y="178">• Local MCP apps: email, RFIs, registers</text>
    <text x="850" y="198">• Auto binary→text &amp; OOB /tmp PNG render</text>
    <text x="850" y="218">• Python physics solvers &amp; IFC tessellation</text>
  </g>
  <rect x="850" y="241" width="306" height="72" rx="6" fill="#f9fafb" stroke="#d1d5db"/>
  <text x="1003" y="262" text-anchor="middle" font-size="11.4" font-weight="700" fill="#111827">Verified Deliverables</text>
  <text x="1003" y="282" text-anchor="middle" font-size="10.8" fill="#374151">submission.zip  •  .docx / .pdf memos</text>
  <text x="1003" y="299" text-anchor="middle" font-size="10.8" fill="#374151">solution.py  •  model.ifc</text>

  <!-- MULTI-FAMILY MODEL GATEWAY (Middle Right) -->
  <rect x="834" y="346" width="338" height="136" rx="8" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.3"/>
  <rect x="834" y="346" width="338" height="34" rx="8" fill="#f1f5f9"/>
  <rect x="834" y="370" width="338" height="10" fill="#f1f5f9"/>
  <rect x="834" y="346" width="338" height="3.5" rx="2" fill="#475569"/>
  <line x1="834" y1="380" x2="1172" y2="380" stroke="#cbd5e1" stroke-width="1"/>
  <text x="850" y="368" font-size="12.2" font-weight="700" fill="#1e293b" letter-spacing="0.3">MULTI-FAMILY MODEL GATEWAY</text>

  <text x="850" y="404" font-size="11.2" font-weight="700" fill="#24476e">Competition: <tspan fill="#111827">google-cloud/gemini-4-argon</tspan></text>
  <text x="850" y="424" font-size="11" fill="#374151"><tspan font-weight="700" fill="#111827">Live Harbor OK:</tspan> Gemini 3.5 &amp; 3.1 Flash-Lite,</text>
  <text x="850" y="440" font-size="11" fill="#374151">Open-Weight Gemma 4 26B-A4B (MoE)</text>
  <text x="850" y="460" font-size="10.5" fill="#4b5563">• Claude Opus 5.5 cache_control verified</text>

  <!-- Bidirectional arrow Harness <-> Model Gateway -->
  <line x1="780" y1="414" x2="831" y2="414" stroke="#475569" stroke-width="1.6" marker-start="url(#arrDark)" marker-end="url(#arrDark)"/>

  <!-- Downward arrow to Offline Sleep -->
  <line x1="600" y1="482" x2="600" y2="503" stroke="#475569" stroke-width="1.6" marker-end="url(#arrDark)"/>

  <!-- Step 5: OFFLINE SLEEP PHASE (Bottom Banner) -->
  <rect x="28" y="506" width="1144" height="104" rx="8" fill="#f8fafc" stroke="#94a3b8" stroke-width="1.2" stroke-dasharray="6,4"/>
  <rect x="28" y="506" width="1144" height="32" rx="8" fill="#f1f5f9"/>
  <rect x="28" y="528" width="1144" height="10" fill="#f1f5f9"/>
  <line x1="28" y1="538" x2="1172" y2="538" stroke="#cbd5e1" stroke-width="1"/>
  <circle cx="50" cy="522" r="9.5" fill="#2f6f5e"/>
  <text x="50" y="525.8" text-anchor="middle" font-size="10" font-weight="700" fill="#ffffff">5</text>
  <text x="68" y="526" font-size="12.5" font-weight="700" fill="#1e293b">OFFLINE SLEEP PHASE — Empirical-Bayes Structural RL (Frozen Model Weights)</text>

  <text x="48" y="562" font-size="11.5" font-weight="600" fill="#111827">Ingest 97 Harbor trials (26/29 tasks = 89.7%)  →  Shaped credit assignment  →  Empirical-Bayes priors (serve.py default)  →  Kraft–MDL guardrails</text>

  <rect x="48" y="575" width="206" height="24" rx="4" fill="#ffffff" stroke="#cbd5e1"/>
  <text x="151" y="591" text-anchor="middle" font-size="10.6" font-weight="600" fill="#2f6f5e">0.661 Verified • 15 Pos. Tasks</text>

  <rect x="266" y="575" width="170" height="24" rx="4" fill="#ffffff" stroke="#cbd5e1"/>
  <text x="351" y="591" text-anchor="middle" font-size="10.6" font-weight="600" fill="#24476e">157 / 157 Unit Tests OK</text>

  <rect x="448" y="575" width="206" height="24" rx="4" fill="#ffffff" stroke="#cbd5e1"/>
  <text x="551" y="591" text-anchor="middle" font-size="10.6" font-weight="600" fill="#374151">103 Proved Theorems (30 docs)</text>

  <rect x="662" y="575" width="236" height="24" rx="4" fill="#ffffff" stroke="#cbd5e1"/>
  <text x="780" y="591" text-anchor="middle" font-size="10.6" font-weight="600" fill="#374151">kit validate &amp; Docker kit check PASS</text>
</svg>
"""
    p = OUT_DIR / "fig1_architecture.svg"
    p.write_text(svg.strip(), encoding="utf-8")
    return p


def write_fig2_score_vs_cost() -> Path:
    # Panel A: Linear B in [10, 160] -> x = 122 + (B - 10) * (396 / 150) = 122 + (B - 10) * 2.64
    # y(S) = 408 - S * 260
    # Verified footing baseline: (10,0.000)->(122,408), (30,0.000)->(175,408), (60,0.000)->(254,408),
    # (70,0.065)->(280,391.1), (80,0.468)->(307,286.3), (110,0.548)->(386,265.5), (160,0.661)->(518,236.1)
    # Theorem 87 BATS Cliff Cure at B=60: (60, 0.210) -> (254, 353.4) (7/7 quoted, 59.0% cache!)
    # fill-compaction: (10,0.000)->(122,408), (30,0.019)->(175,403.1), (90,0.102)->(333,381.5), (160,0.176)->(518,362.2)

    # Panel B: 8 artifact-verified Before -> After A/B lifts (clean unified navy + sage highlight on top 4)
    ab_rows = [
        ("Checks Package Validity", "3.1/3.5 • Thm 101–103", 0.667, 1.000, "66.7% → 100% (4/4 valid, 4.32× score)", "#2f6f5e"),
        ("Footing B=60 Pareto Cure", "3.5-lite • Thm 87+92–100", 0.000, 0.468, "0→0.210→0.468 (3/3 ok, 78.1% cache)", "#2f6f5e"),
        ("Dual-Horizon Anti-Satisfice", "3.1-lite • Thm 98–100", 0.082, 0.189, "2.31× mean (footing 0.258, fill 0.120)", "#2f6f5e"),
        ("KV Cache Hit (6-Pair A/B)", "3.1/3.5 • Thm 92–103", 0.492, 0.704, "49.2% → 70.4% (+21.2 pp, 87.7% peak)", "#2f6f5e"),
        ("Takeoff Cited Rate", "3.5-lite • Thm 79", 0.000, 1.000, "0/23 → 23/23 (100%)", "#24476e"),
        ("Roof-Deck Tree Ablation", "3.5-lite • Thm 89–90", 0.000, 0.886, "O': 0.00 → 0.886 (lv-cable 2.8×)", "#24476e"),
        ("Footing Budget Cliff", "3.5-lite • Thm 83", 0.000, 0.661, "0.00 → 0.661 (p = 0.012, verified)", "#24476e"),
        ("Fill-Compaction MCP", "3.1-lite • Thm 75", 0.019, 0.102, "5.4× score, 2.7× faster", "#24476e"),
    ]
    bx0, bw = 790, 352
    ab_svg = []
    by = 152
    for title, sub, v0, v1, badge, col in ab_rows:
        x0 = bx0 + v0 * bw
        x1 = bx0 + v1 * bw
        ab_svg.append(
            f'<line x1="{bx0}" y1="{by}" x2="{bx0 + bw}" y2="{by}" stroke="#e5e7eb" stroke-width="3.0" stroke-linecap="round"/>'
            f'<line x1="{x0:.1f}" y1="{by}" x2="{x1:.1f}" y2="{by}" stroke="{col}" stroke-width="3.8" stroke-linecap="round"/>'
            f'<circle cx="{x0:.1f}" cy="{by}" r="4.4" fill="#ffffff" stroke="#6b7280" stroke-width="1.7"/>'
            f'<circle cx="{x1:.1f}" cy="{by}" r="5.2" fill="{col}" stroke="#ffffff" stroke-width="1.5"/>'
            f'<text x="776" y="{by - 1.5}" text-anchor="end" font-size="10.8" font-weight="600" fill="#111827">{html.escape(title)}</text>'
            f'<text x="776" y="{by + 10.5}" text-anchor="end" font-size="8.9" fill="#6b7280">{html.escape(sub)}</text>'
            f'<text x="{bx0 + bw}" y="{by - 8.5}" text-anchor="end" font-size="9.2" font-weight="600" fill="{col}">{html.escape(badge)}</text>'
        )
        by += 38.5

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="14 8 1172 522" font-family="{FONT}">
  {COMMON_DEFS}
  <defs>
    <linearGradient id="areaNavy" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#24476e" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#24476e" stop-opacity="0.01"/>
    </linearGradient>
    <linearGradient id="areaSage" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#2f6f5e" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#2f6f5e" stop-opacity="0.01"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="540" fill="#ffffff"/>

  <!-- Title -->
  <text x="600" y="36" text-anchor="middle" font-size="20" font-weight="700" fill="#111827" letter-spacing="-0.2">Theorems 83, 87 &amp; 92–103: Three-Gate Closure, Pareto Control &amp; A/B Gains (97 Trials)</text>
  <text x="600" y="57" text-anchor="middle" font-size="12.2" fill="#4b5563">Left: Wald IG cliff (R² = 0.815) + B=60 cure 0→0.210→0.468  •  Right: 8 verified A/B lifts (4.32× checks, 2.31× rubric, 87.7% cache)</text>

  <!-- LEFT CARD -->
  <rect x="26" y="76" width="560" height="442" rx="8" fill="#ffffff" stroke="#d1d5db" stroke-width="1.1"/>
  <text x="48" y="103" font-size="13.8" font-weight="700" fill="#111827">A. Compute Cliff (Thm 83) &amp; Two-Stage Cure (Thm 87 + 92)</text>
  <text x="48" y="121" font-size="11" fill="#6b7280">Linear budget B ∈ [10, 160] • Wald IG / CDF μ̂ = 72.5–73.5 st (R² = 0.815 vs 0.54 lin)</text>

  <!-- Gridlines -->
  <g stroke="#f3f4f6" stroke-width="1.1">
    <line x1="92" y1="356" x2="552" y2="356"/>
    <line x1="92" y1="304" x2="552" y2="304"/>
    <line x1="92" y1="252" x2="552" y2="252"/>
    <line x1="92" y1="200" x2="552" y2="200"/>
    <line x1="92" y1="148" x2="552" y2="148"/>
  </g>
  <line x1="92" y1="408" x2="552" y2="408" stroke="#6b7280" stroke-width="1.3"/>
  <line x1="92" y1="408" x2="92" y2="148" stroke="#6b7280" stroke-width="1.3"/>

  <!-- Y-axis ticks -->
  <g font-size="10.2" fill="#4b5563" text-anchor="end">
    <text x="82" y="412">0.00</text>
    <text x="82" y="360">0.20</text>
    <text x="82" y="308">0.40</text>
    <text x="82" y="256">0.60</text>
    <text x="82" y="204">0.80</text>
    <text x="82" y="152">1.00</text>
  </g>
  <text x="42" y="278" text-anchor="middle" font-size="11.4" font-weight="600" fill="#374151" transform="rotate(-90 42 278)">Artifact-Verified PLE Score</text>

  <!-- Subtle Neutral Ceiling Band (>0.661) -->
  <rect x="93" y="148" width="459" height="88.1" fill="#f9fafb"/>
  <line x1="93" y1="236.1" x2="552" y2="236.1" stroke="#9ca3af" stroke-width="1.1" stroke-dasharray="4,4"/>
  <text x="322" y="177" text-anchor="middle" font-size="10.3" font-weight="600" fill="#374151">Cross-Channel Provenance Ceiling (&gt;0.661 verified)</text>
  <text x="322" y="192" text-anchor="middle" font-size="9.3" fill="#6b7280">24/24 Physics vs 0/14 Provenance (p = 1.03×10⁻¹⁰) • Argon Frontier Target</text>

  <!-- Synthesis Cliff Vertical Guide at mu_crit = 73.5 st -> x = 290 -->
  <line x1="290" y1="236" x2="290" y2="408" stroke="#a86428" stroke-width="1.3" stroke-dasharray="4,4"/>
  <rect x="304" y="206" width="168" height="31" rx="4" fill="#ffffff" stroke="#d1d5db"/>
  <text x="388" y="219" text-anchor="middle" font-size="9.3" font-weight="700" fill="#1f2937">Thm 83 Cliff: μ̂ = 73.5 st</text>
  <text x="388" y="231" text-anchor="middle" font-size="8.6" fill="#6b7280">Fisher p = 0.012 • ΔAIC = -6.13</text>
  <line x1="290" y1="236" x2="304" y2="225" stroke="#a86428" stroke-width="0.9"/>

  <!-- Shaded curves -->
  <polygon points="122,408 175,408 254,408 280,391.1 307,286.3 386,265.5 518,236.1 518,408" fill="url(#areaNavy)"/>
  <polygon points="122,408 175,403.1 333,381.5 518,362.2 518,408" fill="url(#areaSage)"/>

  <!-- Theorem 83 / Corollary 83-C Fitted Wald IG / Gaussian CDF -->
  <polyline points="122,408 254,408 273,405.5 280,392.9 290,346.5 299,296.0 307,286.8 386,285.0 518,285.0" fill="none" stroke="#64748b" stroke-width="1.8" stroke-dasharray="5,4"/>

  <!-- Series 1: footing budget-blind baseline (3.5-lite) -->
  <polyline points="122,408 175,408 254,408 280,391.1 307,286.3 386,265.5 518,236.1" fill="none" stroke="#24476e" stroke-width="2.6" stroke-linejoin="round"/>
  <circle cx="122" cy="408" r="4.2" fill="#24476e"/>
  <circle cx="175" cy="408" r="4.2" fill="#24476e"/>
  <circle cx="254" cy="408" r="4.5" fill="#24476e"/>
  <circle cx="280" cy="391.1" r="4.8" fill="#a86428" stroke="#ffffff" stroke-width="1.5"/>
  <circle cx="307" cy="286.3" r="5" fill="#24476e" stroke="#ffffff" stroke-width="1.6"/>
  <circle cx="386" cy="265.5" r="5" fill="#24476e" stroke="#ffffff" stroke-width="1.6"/>
  <circle cx="518" cy="236.1" r="5.6" fill="#24476e" stroke="#ffffff" stroke-width="1.8"/>

  <!-- Two-Stage Causal Cure at B=60: 0.000 -> 0.210 (Thm 87 BATS) -> 0.468 (Thm 92-94 Block-Epoch E*=12) -->
  <line x1="254" y1="402" x2="254" y2="360" stroke="#2f6f5e" stroke-width="2.0" marker-end="url(#arrSage)"/>
  <circle cx="254" cy="353.4" r="5.0" fill="#ffffff" stroke="#2f6f5e" stroke-width="2.2"/>
  <line x1="254" y1="347" x2="254" y2="295" stroke="#2f6f5e" stroke-width="2.4" marker-end="url(#arrSage)"/>
  <circle cx="254" cy="286.3" r="6.4" fill="#2f6f5e" stroke="#ffffff" stroke-width="2"/>

  <rect x="98" y="254" width="144" height="35" rx="4" fill="#ffffff" stroke="#2f6f5e" stroke-width="1.2"/>
  <text x="170" y="268" text-anchor="middle" font-size="9.2" font-weight="700" fill="#2f6f5e">Thm 92–94 (B=60): 0.468</text>
  <text x="170" y="281" text-anchor="middle" font-size="8.3" fill="#4b5563">2.23× BATS • -27% lat • 64% cache</text>
  <line x1="242" y1="276" x2="248" y2="283" stroke="#2f6f5e" stroke-width="1"/>

  <rect x="98" y="324" width="136" height="29" rx="4" fill="#ffffff" stroke="#94a3b8" stroke-width="1.0"/>
  <text x="166" y="336" text-anchor="middle" font-size="8.8" font-weight="600" fill="#2f6f5e">Thm 87 BATS: 0.210</text>
  <text x="166" y="347" text-anchor="middle" font-size="8.0" fill="#4b5563">544 s • 59% cache</text>
  <line x1="234" y1="344" x2="249" y2="352" stroke="#2f6f5e" stroke-width="0.9"/>

  <!-- Clean Direct Labels -->
  <text x="307" y="274" text-anchor="middle" font-size="9.3" font-weight="600" fill="#24476e">0.468</text>
  <text x="386" y="253" text-anchor="middle" font-size="9.3" font-weight="600" fill="#24476e">0.548</text>
  <text x="512" y="254" text-anchor="middle" font-size="9.2" font-weight="600" fill="#24476e">0.661 verified</text>
  <text x="309" y="399" font-size="8.9" font-weight="600" fill="#a86428">0.065 (B=70)</text>
  <line x1="285" y1="392" x2="306" y2="395" stroke="#a86428" stroke-width="0.9"/>

  <!-- Series 2: fill-compaction -->
  <polyline points="122,408 175,403.1 333,381.5 518,362.2" fill="none" stroke="#4f8377" stroke-width="2.2" stroke-linejoin="round"/>
  <rect x="118.5" y="404.5" width="7" height="7" rx="1" fill="#4f8377"/>
  <rect x="171.5" y="399.6" width="7" height="7" rx="1" fill="#4f8377"/>
  <rect x="329.5" y="378" width="7" height="7" rx="1" fill="#4f8377"/>
  <rect x="514" y="358.2" width="8" height="8" rx="1.5" fill="#4f8377" stroke="#ffffff" stroke-width="1.2"/>
  <text x="470" y="388" text-anchor="middle" font-size="9.4" font-weight="600" fill="#2f6f5e">0.176 (9.3×)</text>

  <!-- Cross-model overlay points -->
  <polygon points="162,401 168,411.5 156,411.5" fill="#6b7280" stroke="#ffffff" stroke-width="1.1"/>
  <line x1="152" y1="378" x2="160" y2="401" stroke="#9ca3af" stroke-width="1"/>
  <text x="150" y="372" text-anchor="middle" font-size="9.1" font-weight="600" fill="#4b5563">Gemma 4 (ok)</text>

  <polygon points="333,334.5 339.5,340.9 333,347.3 326.5,340.9" fill="#a86428" stroke="#ffffff" stroke-width="1.2"/>
  <text x="347" y="344" font-size="9.2" font-weight="600" fill="#7c4a1d">0.258 (3.1-lite rec.)</text>

  <!-- X-axis labels -->
  <g font-size="9.8" fill="#374151" text-anchor="middle">
    <text x="122" y="427" font-weight="600">10</text>
    <text x="175" y="427" font-weight="600">30</text>
    <text x="252" y="427" font-weight="700" fill="#2f6f5e">60</text>
    <text x="280" y="427" font-weight="700" fill="#a86428">70</text>
    <text x="309" y="427" font-weight="600" fill="#24476e">80</text>
    <text x="386" y="427" font-weight="600" fill="#24476e">110</text>
    <text x="518" y="427" font-weight="600">160 st</text>
  </g>
  <text x="322" y="448" text-anchor="middle" font-size="10.8" font-weight="600" fill="#374151">Controlled Turn Budget (PLE_CODER_MAX_STEPS)</text>

  <!-- Compact Legend Panel A -->
  <line x1="50" y1="472" x2="68" y2="472" stroke="#24476e" stroke-width="2.5"/>
  <text x="74" y="476" font-size="9.4" fill="#374151">footing blind (3.5-lite)</text>
  <circle cx="222" cy="472" r="4.8" fill="#2f6f5e"/>
  <text x="232" y="476" font-size="9.4" font-weight="600" fill="#2f6f5e">Thm 87+92 cure (B=60)</text>
  <line x1="398" y1="472" x2="416" y2="472" stroke="#64748b" stroke-width="1.8" stroke-dasharray="4,3"/>
  <text x="422" y="476" font-size="9.4" fill="#374151">Wald IG / CDF (R²=0.815)</text>
  <line x1="50" y1="498" x2="68" y2="498" stroke="#4f8377" stroke-width="2.2"/>
  <text x="74" y="502" font-size="9.4" fill="#374151">fill-compaction (3.1 → 3.5)</text>
  <polygon points="222,492.5 227.5,498 222,503.5 216.5,498" fill="#a86428"/>
  <text x="232" y="502" font-size="9.4" fill="#374151">3.1-lite (90 st)</text>
  <polygon points="326,492.5 331.5,502.5 320.5,502.5" fill="#6b7280"/>
  <text x="338" y="502" font-size="9.4" fill="#374151">Gemma 4 (ok)</text>
  <circle cx="430" cy="498" r="4.2" fill="#a86428"/>
  <text x="439" y="502" font-size="9.4" fill="#7c4a1d">B=70 out-of-sample</text>

  <!-- RIGHT CARD: Controlled Before -> After Dumbbell Chart -->
  <rect x="606" y="76" width="568" height="442" rx="8" fill="#ffffff" stroke="#d1d5db" stroke-width="1.1"/>
  <text x="628" y="103" font-size="13.8" font-weight="700" fill="#111827">B. Controlled Live Harbor A/B Gains (Before → After)</text>
  <text x="628" y="121" font-size="11" fill="#6b7280">Same model, same container, isolated harness mechanism • Artifact-verified [0, 1]</text>

  <!-- Vertical gridlines for Panel B -->
  <g stroke="#f3f4f6" stroke-width="1.1">
    <line x1="790" y1="138" x2="790" y2="428"/>
    <line x1="878" y1="138" x2="878" y2="428"/>
    <line x1="966" y1="138" x2="966" y2="428"/>
    <line x1="1054" y1="138" x2="1054" y2="428"/>
    <line x1="1142" y1="138" x2="1142" y2="428"/>
  </g>
  <g font-size="10" fill="#6b7280" text-anchor="middle">
    <text x="790" y="444">0.00</text>
    <text x="878" y="444">0.25</text>
    <text x="966" y="444">0.50</text>
    <text x="1054" y="444">0.75</text>
    <text x="1142" y="444">1.00</text>
  </g>

  {''.join(ab_svg)}

  <!-- Legend + Zero-Shot Callout Strip -->
  <circle cx="640" cy="466" r="4.6" fill="#ffffff" stroke="#6b7280" stroke-width="1.8"/>
  <text x="651" y="470" font-size="10" fill="#4b5563">Baseline (before fix)</text>
  <circle cx="780" cy="466" r="5" fill="#24476e"/>
  <text x="791" y="470" font-size="10" fill="#4b5563">Upgraded PLE-Coder</text>
  <circle cx="924" cy="466" r="5" fill="#2f6f5e"/>
  <text x="935" y="470" font-size="10" fill="#2f6f5e">Thm 87+92–103 Three-Gate</text>

  <rect x="628" y="482" width="524" height="24" rx="4" fill="#f9fafb" stroke="#d1d5db"/>
  <text x="890" y="498" text-anchor="middle" font-size="9.0" font-weight="600" fill="#374151">15 Pos. Tasks: solar-witness (0.194) • spillway (0.135) • landscape (0.078) • shoring (0.066) • cooling (0.058) • estimate (0.043)</text>
</svg>
"""
    p = OUT_DIR / "fig2_score_vs_cost.svg"
    p.write_text(svg.strip(), encoding="utf-8")
    return p


def write_fig3_failure_breakdown() -> Path:
    # Calm academic horizontal bar chart across ALL 97 measured real Harbor trials
    categories = [
        ("Cross-Channel Provenance & [h=1] Cliff", "41", "42.3%", 41, "Row-Aware Graph + Thm 90 + Argon", "#b57438"),
        ("Local Free-Tier API Quota / 16k TPM", "18", "18.6%", 18, "62s Pacer, 201s Backoff & Cloud", "#64748b"),
        ("Package Parse, Register & Shell Traps", "14", "14.4%", 14, "Cured: 4/4 Valid + 4.32× (Thm 101–103)", "#3a7563"),
        ("Turn-Budget, KV & Satisficing Traps", "12", "12.4%", 12, "Cured: Dual-Horizon (Thm 87+92–100)", "#24476e"),
        ("Binary / Vision / MCP / Stub Registers", "12", "12.4%", 12, "Fixed: AST + 23/23 Cited (Thm 75–96)", "#3a7563"),
    ]
    rows_svg = []
    y = 212
    bar_x = 400
    max_bar_w = 430
    for label, cnt, pct, n, status, col in categories:
        w = max(24, int(round((n / 42.0) * max_bar_w)))
        if w >= 92:
            val_txt = f'<text x="{bar_x + w - 10}" y="{y + 20}" text-anchor="end" font-size="11.4" font-weight="700" fill="#ffffff">{cnt} ({pct})</text>'
        else:
            val_txt = f'<text x="{bar_x + w + 10}" y="{y + 20}" font-size="11.4" font-weight="700" fill="{col}">{cnt} ({pct})</text>'
        rows_svg.append(
            f'<text x="382" y="{y + 20}" text-anchor="end" font-size="12.2" font-weight="600" fill="#1f2937">{html.escape(label)}</text>'
            f'<rect x="{bar_x}" y="{y + 2}" width="{max_bar_w}" height="28" rx="4" fill="#f3f4f6"/>'
            f'<rect x="{bar_x}" y="{y + 2}" width="{w}" height="28" rx="4" fill="{col}"/>'
            f'{val_txt}'
            f'<rect x="{bar_x + max_bar_w + 16}" y="{y + 4}" width="266" height="24" rx="4" fill="#f9fafb" stroke="#e5e7eb"/>'
            f'<text x="{bar_x + max_bar_w + 149}" y="{y + 19.5}" text-anchor="middle" font-size="10.8" font-weight="600" fill="#374151">{html.escape(status)}</text>'
        )
        y += 51

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="14 8 1172 522" font-family="{FONT}">
  {COMMON_DEFS}
  <rect width="1200" height="540" fill="#ffffff"/>

  <!-- Title -->
  <text x="600" y="38" text-anchor="middle" font-size="20" font-weight="700" fill="#111827" letter-spacing="-0.2">Dev-Set Outcome &amp; Failure Breakdown Across All 97 Measured PLE Harbor Trials</text>
  <text x="600" y="60" text-anchor="middle" font-size="12.2" fill="#4b5563">26 of 29 Dev Tasks (89.7%)  •  15 Positive Tasks Across All 4 Disciplines  •  0.661 Civil / 0.194 Elec Peaks  •  87.7% Peak Cache</text>

  <!-- Main Card -->
  <rect x="28" y="80" width="1144" height="436" rx="8" fill="#ffffff" stroke="#d1d5db" stroke-width="1.1"/>

  <!-- Calm Stacked Proportion Bar (38/97=39.2%, 18/97=18.6%, 41/97=42.3%) -->
  <text x="52" y="109" font-size="11.2" font-weight="700" fill="#4b5563" letter-spacing="0.4">RESOLUTION STATUS ACROSS 97 MEASURED TRIALS</text>
  <rect x="52" y="121" width="428" height="32" rx="4" fill="#3a7563"/>
  <text x="266" y="142" text-anchor="middle" font-size="11.4" font-weight="600" fill="#ffffff">Mitigated by Harness: 38 trials (39.2%)</text>
  <rect x="483" y="121" width="202" height="32" rx="4" fill="#64748b"/>
  <text x="584" y="142" text-anchor="middle" font-size="11.4" font-weight="600" fill="#ffffff">Local Quota: 18 (18.6%)</text>
  <rect x="688" y="121" width="460" height="32" rx="4" fill="#b57438"/>
  <text x="918" y="142" text-anchor="middle" font-size="11.4" font-weight="600" fill="#ffffff">Remaining Headroom: 41 trials (42.3%)</text>

  <!-- Section Divider + Column Headers -->
  <line x1="52" y1="173" x2="1148" y2="173" stroke="#e5e7eb" stroke-width="1"/>
  <text x="382" y="195" text-anchor="end" font-size="10.5" font-weight="700" fill="#6b7280" letter-spacing="0.4">OUTCOME / FAILURE CLASS</text>
  <text x="400" y="195" font-size="10.5" font-weight="700" fill="#6b7280" letter-spacing="0.4">TRIAL COUNT &amp; SHARE</text>
  <text x="977" y="195" text-anchor="middle" font-size="10.5" font-weight="700" fill="#6b7280" letter-spacing="0.4">INTERVENTION &amp; STATUS</text>

  {''.join(rows_svg)}

  <!-- Footer Coverage Strip -->
  <rect x="52" y="476" width="1096" height="26" rx="4" fill="#f9fafb" stroke="#e5e7eb"/>
  <text x="600" y="493" text-anchor="middle" font-size="11.2" fill="#374151">
    Evaluated Disciplines: <tspan font-weight="700" fill="#111827">9 Civil</tspan> (51 trials)  •  <tspan font-weight="700" fill="#111827">4 Structural</tspan> (20 trials)  •  <tspan font-weight="700" fill="#111827">6 Electrical</tspan> (14 trials)  •  <tspan font-weight="700" fill="#111827">7 Mechanical</tspan> (12 trials)  =  <tspan font-weight="700" fill="#24476e">97 Real Trials</tspan>
  </text>
</svg>
"""
    p = OUT_DIR / "fig3_failure_breakdown.svg"
    p.write_text(svg.strip(), encoding="utf-8")
    return p


def render_svg_to_png(svg_path: Path, width: int, height: int) -> Path | None:
    """Render SVG to crisp 2x high-DPI PNG using headless Microsoft Edge when available."""
    edge = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
    if not edge.exists():
        found = shutil.which("msedge") or shutil.which("chromium") or shutil.which("google-chrome")
        if not found:
            return None
        edge = Path(found)
    png_path = svg_path.with_suffix(".png")
    html_doc = (
        f'<!DOCTYPE html><html><body style="margin:0;padding:0;background:#ffffff;overflow:hidden;">'
        f'<img src="{svg_path.as_uri()}" style="display:block;width:{width}px;height:{height}px;"/>'
        f"</body></html>"
    )
    with tempfile.TemporaryDirectory() as tmp:
        html_path = Path(tmp) / "render.html"
        html_path.write_text(html_doc, encoding="utf-8")
        cmd = [
            str(edge),
            "--headless=new",
            "--disable-gpu",
            "--force-device-scale-factor=2",
            "--hide-scrollbars",
            f"--window-size={width},{height}",
            f"--screenshot={png_path}",
            html_path.as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if res.returncode == 0 and png_path.exists() and png_path.stat().st_size > 1000:
            return png_path
    return None


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    specs = [
        (write_fig1_architecture, 1500, 786),
        (write_fig2_score_vs_cost, 1500, 668),
        (write_fig3_failure_breakdown, 1500, 668),
    ]
    for fn, w, h in specs:
        svg_path = fn()
        print(f"Generated {svg_path} ({svg_path.stat().st_size:,} bytes)")
        png_path = render_svg_to_png(svg_path, w, h)
        if png_path:
            print(f"Rendered  {png_path} ({png_path.stat().st_size:,} bytes)")
        else:
            print(f"Skipped PNG render for {svg_path.name} (no headless browser)")


if __name__ == "__main__":
    main()
