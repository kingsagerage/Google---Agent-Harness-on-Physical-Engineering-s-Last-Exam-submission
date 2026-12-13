"""Generate 3 clean, muted, publication-grade SVG + 2x high-DPI PNG figures for the PLE Stage 1 write-up.

Design system: Calm academic / IEEE / Nature technical-report aesthetic
- Pure white cards with hairline borders (#d1d5db), subtle neutral headers (#f3f4f6)
- Disciplined 3-color muted palette:
    Primary Navy:   #24476e  (core architecture, primary curves, A/B upgrades)
    Muted Sage:     #2f6f5e  (verified breakthroughs, mitigated outcomes)
    Muted Ochre:    #a86428  (headroom / remaining frontier)
    Neutral Slate:  #111827 / #374151 / #6b7280 / #d1d5db / #f9fafb
"""

from __future__ import annotations

import html
import shutil
import subprocess
import tempfile
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parents[1] / "writeup" / "figures"

FONT = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"

COMMON_DEFS = """
  <defs>
    <marker id="arrDark" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 9.5 5 L 0 8.5 z" fill="#4b5563"/>
    </marker>
    <marker id="arrNavy" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 9.5 5 L 0 8.5 z" fill="#24476e"/>
    </marker>
    <marker id="arrSage" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 9.5 5 L 0 8.5 z" fill="#2f6f5e"/>
    </marker>
  </defs>
"""


def write_fig1_architecture() -> Path:
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="14 10 1172 614" font-family="{FONT}">
  {COMMON_DEFS}
  <rect width="1200" height="640" fill="#ffffff"/>

  <!-- Title Bar -->
  <text x="600" y="38" text-anchor="middle" font-size="20.5" font-weight="700" fill="#111827" letter-spacing="-0.2">PLE-Coder Architecture: Wake–Sleep Skill Tree &amp; Verification Harness</text>
  <text x="600" y="59" text-anchor="middle" font-size="12.5" fill="#4b5563">Two-Container Protocol v1  •  30 Verified Python Leaves (b_max = 5)  •  Out-of-Band Nyquist Vision  •  Empirical-Bayes Offline Sleep</text>

  <!-- HARNESS CONTAINER -->
  <rect x="28" y="80" width="750" height="402" rx="8" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.3"/>
  <path d="M 28 88 Q 28 80 36 80 L 770 80 Q 778 80 778 88 L 778 114 L 28 114 Z" fill="#f1f5f9"/>
  <line x1="28" y1="114" x2="778" y2="114" stroke="#cbd5e1" stroke-width="1"/>
  <rect x="28" y="80" width="750" height="3.5" rx="1.5" fill="#24476e"/>
  <text x="46" y="102" font-size="12.5" font-weight="700" fill="#1e293b" letter-spacing="0.4">HARNESS CONTAINER</text>
  <text x="762" y="102" text-anchor="end" font-size="10.8" font-weight="500" fill="#475569">113 MiB  •  egress: model API only  •  45–80.1% prompt cache hit</text>

  <!-- Step 1: Turn-0 Bootstrap -->
  <rect x="46" y="132" width="212" height="174" rx="6" fill="#f9fafb" stroke="#d1d5db" stroke-width="1.1"/>
  <circle cx="67" cy="153" r="10" fill="#24476e"/>
  <text x="67" y="157" text-anchor="middle" font-size="10.5" font-weight="700" fill="#ffffff">1</text>
  <text x="84" y="157" font-size="12.2" font-weight="700" fill="#111827">Turn-0 Bootstrap</text>
  <text x="60" y="182" font-size="11" fill="#374151">• Reads task.md &amp; file tree</text>
  <text x="60" y="201" font-size="11" fill="#374151">• Extracts .xlsx / .csv / .json</text>
  <text x="69" y="216" font-size="11" fill="#374151">schemas &amp; row keys</text>
  <text x="60" y="235" font-size="11" fill="#374151">• ~200 B MCP histogram +</text>
  <text x="69" y="250" font-size="11" fill="#374151">O(M) provenance graph</text>
  <line x1="60" y1="270" x2="244" y2="270" stroke="#e5e7eb" stroke-width="1"/>
  <text x="152" y="290" text-anchor="middle" font-size="10.2" font-weight="600" fill="#24476e">&lt;2 s • Anti-dilution bounded</text>

  <!-- Step 2: Wake Agent Loop -->
  <rect x="282" y="132" width="232" height="174" rx="6" fill="#f9fafb" stroke="#d1d5db" stroke-width="1.1"/>
  <circle cx="303" cy="153" r="10" fill="#24476e"/>
  <text x="303" y="157" text-anchor="middle" font-size="10.5" font-weight="700" fill="#ffffff">2</text>
  <text x="320" y="157" font-size="12.2" font-weight="700" fill="#111827">Wake Agent Loop</text>
  <text x="296" y="182" font-size="11" fill="#374151">• Native tool_calls + JSON fallback</text>
  <text x="296" y="200" font-size="11" fill="#374151">• OOB Nyquist tiled vision (W=1)</text>
  <text x="296" y="218" font-size="11" fill="#374151">• Numeric O(W) sliding compactor</text>
  <text x="296" y="236" font-size="11" fill="#374151">• 62 s TPM pacer + 136 s backoff</text>
  <text x="296" y="254" font-size="11" fill="#374151">• provenance_search &amp; loop guard</text>
  <line x1="296" y1="270" x2="500" y2="270" stroke="#e5e7eb" stroke-width="1"/>
  <text x="398" y="290" text-anchor="middle" font-size="10.2" font-weight="600" fill="#24476e">Up to 160 steps • Cross-family safe</text>

  <!-- Step 4: 7-Layer Pre-Finish Gate -->
  <rect x="538" y="132" width="222" height="174" rx="6" fill="#f9fafb" stroke="#d1d5db" stroke-width="1.1"/>
  <circle cx="559" cy="153" r="10" fill="#24476e"/>
  <text x="559" y="157" text-anchor="middle" font-size="10.5" font-weight="700" fill="#ffffff">4</text>
  <text x="576" y="157" font-size="12.2" font-weight="700" fill="#111827">7-Layer Pre-Finish Gate</text>
  <text x="552" y="180" font-size="10.8" fill="#374151">✓ ZIP/PDF/XLSX/DXF/IFC magic</text>
  <text x="552" y="196" font-size="10.8" fill="#374151">✓ SHA-256 template mutation</text>
  <text x="552" y="212" font-size="10.8" fill="#374151">✓ In-place row fill (min-check)</text>
  <text x="552" y="228" font-size="10.8" fill="#374151">✓ Zero unevaluated =FORMULAs</text>
  <text x="552" y="244" font-size="10.8" fill="#374151">✓ Column-scoped file citations</text>
  <text x="552" y="260" font-size="10.8" fill="#374151">✓ Post-write + MCP + zoom check</text>
  <line x1="552" y1="270" x2="746" y2="270" stroke="#e5e7eb" stroke-width="1"/>
  <text x="649" y="290" text-anchor="middle" font-size="10.2" font-weight="600" fill="#2f6f5e">Blocks premature finish → repair</text>

  <!-- Step 3: Progressive-Disclosure Skill Tree -->
  <rect x="46" y="328" width="714" height="136" rx="6" fill="#f9fafb" stroke="#d1d5db" stroke-width="1.1"/>
  <circle cx="67" cy="349" r="10" fill="#2f6f5e"/>
  <text x="67" y="353" text-anchor="middle" font-size="10.5" font-weight="700" fill="#ffffff">3</text>
  <text x="84" y="353" font-size="12.2" font-weight="700" fill="#111827">Progressive-Disclosure Hierarchical Skill Tree</text>
  <text x="744" y="353" text-anchor="end" font-size="10.5" font-weight="600" fill="#4b5563">v0.5.0  •  30 Verified Leaves  •  b_max = 5</text>

  <!-- Three branch sub-cards -->
  <rect x="60" y="368" width="162" height="82" rx="5" fill="#ffffff" stroke="#d1d5db"/>
  <text x="141" y="385" text-anchor="middle" font-size="11" font-weight="700" fill="#1f2937">shared (5, depth 2)</text>
  <text x="141" y="402" text-anchor="middle" font-size="10.1" fill="#4b5563">manifest • unit converter</text>
  <text x="141" y="417" text-anchor="middle" font-size="10.1" fill="#4b5563">CSV auditor • DXF parser</text>
  <text x="141" y="432" text-anchor="middle" font-size="10.1" fill="#4b5563">spec text extractor</text>

  <rect x="234" y="368" width="174" height="82" rx="5" fill="#ffffff" stroke="#d1d5db"/>
  <text x="321" y="385" text-anchor="middle" font-size="11" font-weight="700" fill="#1f2937">verify (5, depth 2)</text>
  <text x="321" y="402" text-anchor="middle" font-size="10.1" fill="#4b5563">safety gate • Pareto opt.</text>
  <text x="321" y="417" text-anchor="middle" font-size="10.1" fill="#4b5563">physics conservation check</text>
  <text x="321" y="432" text-anchor="middle" font-size="10.1" fill="#4b5563">register check • req. miner</text>

  <rect x="420" y="368" width="326" height="82" rx="5" fill="#ffffff" stroke="#d1d5db"/>
  <text x="583" y="385" text-anchor="middle" font-size="11" font-weight="700" fill="#1f2937">domains (4 disciplines × 5 leaves = 20, depth 3)</text>
  <text x="432" y="402" font-size="10" fill="#374151"><tspan font-weight="700" fill="#111827">Struct:</tspan> beam, diaphragm, deck, seismic, ACI318</text>
  <text x="432" y="417" font-size="10" fill="#374151"><tspan font-weight="700" fill="#111827">Mech:</tspan> duct, LCC, flush, cooling tower, psychro</text>
  <text x="432" y="432" font-size="10" fill="#374151"><tspan font-weight="700" fill="#111827">Elec / Civil:</tspan> V-drop, NEC, fault, Manning, footing</text>
  <text x="432" y="445" font-size="9.5" fill="#6b7280">+ DER, transformer, spillway, Proctor, retaining wall</text>

  <!-- TASK CONTAINER -->
  <rect x="832" y="80" width="340" height="248" rx="8" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.3"/>
  <path d="M 832 88 Q 832 80 840 80 L 1164 80 Q 1172 80 1172 88 L 1172 114 L 832 114 Z" fill="#f1f5f9"/>
  <line x1="832" y1="114" x2="1172" y2="114" stroke="#cbd5e1" stroke-width="1"/>
  <rect x="832" y="80" width="340" height="3.5" rx="1.5" fill="#2f6f5e"/>
  <text x="850" y="102" font-size="12.5" font-weight="700" fill="#1e293b" letter-spacing="0.4">TASK CONTAINER</text>
  <text x="1156" y="102" text-anchor="end" font-size="10.6" font-weight="500" fill="#475569">isolated • no network</text>

  <text x="850" y="138" font-size="12" font-weight="700" fill="#111827">Engineering World &amp; Bridge</text>
  <text x="850" y="160" font-size="11.2" fill="#374151">• Source docs: PDF, XLSX, DOCX, CAD, IFC</text>
  <text x="850" y="180" font-size="11.2" fill="#374151">• Local MCP apps: email, RFIs, registers</text>
  <text x="850" y="200" font-size="11.2" fill="#374151">• Auto binary→text &amp; OOB /tmp PNG render</text>
  <text x="850" y="220" font-size="11.2" fill="#374151">• Python physics solvers &amp; IFC tessellation</text>

  <rect x="850" y="242" width="304" height="68" rx="6" fill="#f9fafb" stroke="#d1d5db"/>
  <text x="1002" y="263" text-anchor="middle" font-size="11.2" font-weight="700" fill="#1f2937">Verified Deliverables</text>
  <text x="1002" y="282" text-anchor="middle" font-size="10.8" fill="#4b5563">submission.zip  •  .docx / .pdf memos</text>
  <text x="1002" y="298" text-anchor="middle" font-size="10.8" fill="#4b5563">solution.py  •  model.ifc</text>

  <!-- MODEL GATEWAY -->
  <rect x="832" y="346" width="340" height="136" rx="8" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.3"/>
  <path d="M 832 354 Q 832 346 840 346 L 1164 346 Q 1172 346 1172 354 L 1172 380 L 832 380 Z" fill="#f1f5f9"/>
  <line x1="832" y1="380" x2="1172" y2="380" stroke="#cbd5e1" stroke-width="1"/>
  <rect x="832" y="346" width="340" height="3.5" rx="1.5" fill="#475569"/>
  <text x="850" y="368" font-size="12.5" font-weight="700" fill="#1e293b" letter-spacing="0.4">MULTI-FAMILY MODEL GATEWAY</text>

  <text x="850" y="404" font-size="11.2" fill="#111827"><tspan font-weight="700" fill="#24476e">Competition:</tspan> google-cloud/gemini-4-argon</text>
  <text x="850" y="424" font-size="11" fill="#374151"><tspan font-weight="700" fill="#111827">Live Harbor OK:</tspan> Gemini 3.5 &amp; 3.1 Flash-Lite,</text>
  <text x="850" y="441" font-size="11" fill="#374151">Open-Weight Gemma 4 26B-A4B (MoE)</text>
  <text x="850" y="462" font-size="10.5" fill="#4b5563">• Claude Opus 5.5 cache_control verified</text>

  <!-- OFFLINE SLEEP PHASE -->
  <rect x="28" y="506" width="1144" height="106" rx="8" fill="#f9fafb" stroke="#94a3b8" stroke-width="1.2" stroke-dasharray="6,4"/>
  <path d="M 28 514 Q 28 506 36 506 L 1164 506 Q 1172 506 1172 514 L 1172 538 L 28 538 Z" fill="#f1f5f9"/>
  <line x1="28" y1="538" x2="1172" y2="538" stroke="#cbd5e1" stroke-width="1"/>
  <circle cx="50" cy="522" r="9.5" fill="#2f6f5e"/>
  <text x="50" y="526" text-anchor="middle" font-size="10.5" font-weight="700" fill="#ffffff">5</text>
  <text x="68" y="526" font-size="12.4" font-weight="700" fill="#1e293b" letter-spacing="0.3">OFFLINE SLEEP PHASE — Empirical-Bayes Structural RL (Frozen Model Weights)</text>

  <text x="48" y="562" font-size="11.6" fill="#374151">
    <tspan font-weight="700" fill="#111827">Ingest 72 Harbor trials (21 dev tasks)</tspan>  →  <tspan font-weight="700" fill="#111827">Shaped reward credit assignment</tspan>  →  <tspan font-weight="700" fill="#111827">Empirical-Bayes branch priors</tspan>  →  <tspan font-weight="700" fill="#111827">Kraft–MDL guardrail gate (≤80 tok/node)</tspan>
  </text>
  <rect x="48" y="576" width="182" height="24" rx="4" fill="#ffffff" stroke="#d1d5db"/>
  <text x="139" y="592" text-anchor="middle" font-size="10.6" font-weight="600" fill="#2f6f5e">3 Guardrails • 1.000 Peak</text>
  <rect x="242" y="576" width="168" height="24" rx="4" fill="#ffffff" stroke="#d1d5db"/>
  <text x="326" y="592" text-anchor="middle" font-size="10.6" font-weight="600" fill="#24476e">112 / 112 Unit Tests OK</text>
  <rect x="422" y="576" width="194" height="24" rx="4" fill="#ffffff" stroke="#d1d5db"/>
  <text x="519" y="592" text-anchor="middle" font-size="10.6" font-weight="600" fill="#374151">86 Proved Theorems (24 docs)</text>
  <rect x="628" y="576" width="236" height="24" rx="4" fill="#ffffff" stroke="#d1d5db"/>
  <text x="746" y="592" text-anchor="middle" font-size="10.6" font-weight="600" fill="#374151">kit validate &amp; Docker kit check PASS</text>

  <!-- CONNECTORS -->
  <line x1="258" y1="219" x2="280" y2="219" stroke="#4b5563" stroke-width="1.6" marker-end="url(#arrDark)"/>
  <line x1="514" y1="219" x2="536" y2="219" stroke="#4b5563" stroke-width="1.6" marker-end="url(#arrDark)"/>
  <line x1="398" y1="306" x2="398" y2="326" stroke="#2f6f5e" stroke-width="1.8" marker-end="url(#arrSage)"/>
  <line x1="778" y1="204" x2="830" y2="204" stroke="#24476e" stroke-width="2" marker-end="url(#arrNavy)" marker-start="url(#arrNavy)"/>
  <rect x="783" y="182" width="42" height="16" rx="3" fill="#f1f5f9" stroke="#cbd5e1"/>
  <text x="804" y="193" text-anchor="middle" font-size="9.2" font-weight="700" fill="#24476e">WS v1</text>
  <line x1="778" y1="414" x2="830" y2="414" stroke="#4b5563" stroke-width="1.8" marker-end="url(#arrDark)" marker-start="url(#arrDark)"/>
  <line x1="600" y1="482" x2="600" y2="504" stroke="#4b5563" stroke-width="1.8" marker-end="url(#arrDark)"/>
</svg>
"""
    p = OUT_DIR / "fig1_architecture.svg"
    p.write_text(svg.strip(), encoding="utf-8")
    return p


def write_fig2_score_vs_cost() -> Path:
    # Unified calm editorial dumbbell chart in Panel B (no 7-color rainbow!)
    ab_rows = [
        ("Footing Prov. Graph", "3.5-lite • Thm 84–85", 0.661, 1.000, "0.661 → 1.000 (62/62, 17/17)", "#2f6f5e"),
        ("Takeoff Cited Rate", "3.5-lite • Thm 79", 0.000, 1.000, "0/23 → 23/23 (100%)", "#24476e"),
        ("Roof-Deck Econ. O'", "3.5-lite • Thm 71–73", 0.000, 0.886, "0.00 → 0.886 (+0.89)", "#24476e"),
        ("Footing Budget Cliff", "3.5-lite • Thm 83", 0.000, 0.661, "0.00 → 0.661 (p = 0.012)", "#24476e"),
        ("Footing MCP Recovery", "3.5-lite • Thm 82", 0.113, 0.226, "2.0× score, -50% tokens", "#24476e"),
        ("Fill-Compaction MCP", "3.1-lite • Thm 75", 0.019, 0.102, "5.4× score, 2.7× faster", "#24476e"),
        ("Takeoff OOB Vision", "3.1-lite • Thm 76", 0.070, 0.104, "+49% score, 2.5× faster", "#24476e"),
    ]
    bx0, bw = 790, 352
    ab_svg = []
    by = 156
    for title, sub, v0, v1, badge, col in ab_rows:
        x0 = bx0 + v0 * bw
        x1 = bx0 + v1 * bw
        ab_svg.append(
            f'<line x1="{bx0}" y1="{by}" x2="{bx0 + bw}" y2="{by}" stroke="#e5e7eb" stroke-width="3.2" stroke-linecap="round"/>'
            f'<line x1="{x0:.1f}" y1="{by}" x2="{x1:.1f}" y2="{by}" stroke="{col}" stroke-width="4.0" stroke-linecap="round"/>'
            f'<circle cx="{x0:.1f}" cy="{by}" r="4.6" fill="#ffffff" stroke="#6b7280" stroke-width="1.8"/>'
            f'<circle cx="{x1:.1f}" cy="{by}" r="5.4" fill="{col}" stroke="#ffffff" stroke-width="1.6"/>'
            f'<text x="776" y="{by - 2}" text-anchor="end" font-size="11.2" font-weight="600" fill="#111827">{html.escape(title)}</text>'
            f'<text x="776" y="{by + 11}" text-anchor="end" font-size="9.2" fill="#6b7280">{html.escape(sub)}</text>'
            f'<text x="{bx0 + bw}" y="{by - 9}" text-anchor="end" font-size="9.6" font-weight="600" fill="{col}">{html.escape(badge)}</text>'
        )
        by += 43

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
  <text x="600" y="36" text-anchor="middle" font-size="20" font-weight="700" fill="#111827" letter-spacing="-0.2">Theorem 83 Cliff, Theorem 85 Provenance Breakthrough &amp; Live A/B Gains (72 Trials)</text>
  <text x="600" y="57" text-anchor="middle" font-size="12.2" fill="#4b5563">Left: Out-of-sample B = 70 cliff validation (R² = 0.815) and 0.661 → 1.000 Thm 85 jump  •  Right: 7 controlled Harbor A/B lifts</text>

  <!-- LEFT CARD -->
  <rect x="26" y="76" width="560" height="442" rx="8" fill="#ffffff" stroke="#d1d5db" stroke-width="1.1"/>
  <text x="48" y="103" font-size="13.8" font-weight="700" fill="#111827">A. Compute Cliff (Thm 83) &amp; Provenance Jump (Thm 85)</text>
  <text x="48" y="121" font-size="11" fill="#6b7280">Linear turn budget B ∈ [10, 160] • Fitted Gaussian CDF μ̂ = 73.5 st (R² = 0.815 vs 0.54 lin)</text>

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
  <text x="42" y="278" text-anchor="middle" font-size="11.4" font-weight="600" fill="#374151" transform="rotate(-90 42 278)">Official PLE Score</text>

  <!-- Subtle Neutral Ceiling Band (>0.661) -->
  <rect x="93" y="148" width="459" height="88.1" fill="#f9fafb"/>
  <line x1="93" y1="236.1" x2="552" y2="236.1" stroke="#9ca3af" stroke-width="1.1" stroke-dasharray="4,4"/>
  <text x="275" y="167" text-anchor="middle" font-size="10.2" font-weight="600" fill="#374151">Cross-Channel Provenance Ceiling (&gt;0.661)</text>
  <text x="275" y="181" text-anchor="middle" font-size="9.2" fill="#6b7280">Baseline: 24/24 Physics vs 0/14 Provenance (p = 1.03×10⁻¹⁰)</text>

  <!-- Synthesis Cliff Vertical Guide at mu_crit = 73.5 st -> x = 290 -->
  <line x1="290" y1="236" x2="290" y2="408" stroke="#a86428" stroke-width="1.3" stroke-dasharray="4,4"/>
  <rect x="108" y="248" width="170" height="34" rx="4" fill="#ffffff" stroke="#d1d5db"/>
  <text x="193" y="262" text-anchor="middle" font-size="9.8" font-weight="700" fill="#1f2937">Thm 83 Cliff: μ̂ = 73.5 st</text>
  <text x="193" y="275" text-anchor="middle" font-size="9.1" fill="#6b7280">Fisher p = 0.012 • R² = 0.815</text>

  <!-- Shaded curves -->
  <polygon points="122,408 175,408 254,408 280,391.1 307,286.3 386,265.5 518,236.1 518,408" fill="url(#areaNavy)"/>
  <polygon points="122,408 175,403.1 333,381.5 518,362.2 518,408" fill="url(#areaSage)"/>

  <!-- Theorem 83 Fitted CDF -->
  <polyline points="122,408 254,408 273,405.5 280,392.9 290,346.5 299,296.0 307,286.8 386,285.0 518,285.0" fill="none" stroke="#64748b" stroke-width="1.8" stroke-dasharray="5,4"/>

  <!-- Series 1: footing baseline (3.5-lite) -->
  <polyline points="122,408 175,408 254,408 280,391.1 307,286.3 386,265.5 518,236.1" fill="none" stroke="#24476e" stroke-width="2.6" stroke-linejoin="round"/>
  <circle cx="122" cy="408" r="4.2" fill="#24476e"/>
  <circle cx="175" cy="408" r="4.2" fill="#24476e"/>
  <circle cx="254" cy="408" r="4.2" fill="#24476e"/>
  <circle cx="280" cy="391.1" r="4.8" fill="#a86428" stroke="#ffffff" stroke-width="1.5"/>
  <circle cx="307" cy="286.3" r="5" fill="#24476e" stroke="#ffffff" stroke-width="1.6"/>
  <circle cx="386" cy="265.5" r="5" fill="#24476e" stroke="#ffffff" stroke-width="1.6"/>
  <circle cx="518" cy="236.1" r="5.5" fill="#24476e" stroke="#ffffff" stroke-width="1.8"/>

  <!-- Theorem 85 Causal Breakthrough: 0.661 -> 1.000 -->
  <line x1="518" y1="229" x2="518" y2="158" stroke="#2f6f5e" stroke-width="2.6" marker-end="url(#arrSage)"/>
  <circle cx="518" cy="148.0" r="6.8" fill="#2f6f5e" stroke="#ffffff" stroke-width="2"/>
  <rect x="364" y="191" width="144" height="32" rx="4" fill="#ffffff" stroke="#2f6f5e" stroke-width="1.1"/>
  <text x="436" y="205" text-anchor="middle" font-size="10" font-weight="700" fill="#2f6f5e">1.000 Perfect (62/62)</text>
  <text x="436" y="217" text-anchor="middle" font-size="8.9" fill="#4b5563">Thm 85 Prov. Graph • 218 s</text>

  <!-- Clean Direct Labels -->
  <text x="274" y="381" text-anchor="end" font-size="9.1" font-weight="600" fill="#a86428">0.065 (B=70)</text>
  <text x="316" y="274" text-anchor="middle" font-size="9.3" font-weight="600" fill="#24476e">0.468</text>
  <text x="386" y="253" text-anchor="middle" font-size="9.3" font-weight="600" fill="#24476e">0.548</text>
  <text x="518" y="254" text-anchor="middle" font-size="9.2" font-weight="600" fill="#24476e">0.661 base</text>

  <!-- Series 2: fill-compaction -->
  <polyline points="122,408 175,403.1 333,381.5 518,362.2" fill="none" stroke="#4f8377" stroke-width="2.3" stroke-linejoin="round"/>
  <rect x="118.5" y="404.5" width="7" height="7" rx="1" fill="#4f8377"/>
  <rect x="171.5" y="399.6" width="7" height="7" rx="1" fill="#4f8377"/>
  <rect x="329.5" y="378" width="7" height="7" rx="1" fill="#4f8377"/>
  <rect x="514" y="358.2" width="8" height="8" rx="1.5" fill="#4f8377" stroke="#ffffff" stroke-width="1.2"/>
  <text x="470" y="389" text-anchor="middle" font-size="9.5" font-weight="600" fill="#2f6f5e">0.176 (9.3×)</text>

  <!-- Cross-model overlay points -->
  <polygon points="162,401 168,411.5 156,411.5" fill="#6b7280" stroke="#ffffff" stroke-width="1.1"/>
  <line x1="152" y1="378" x2="160" y2="401" stroke="#9ca3af" stroke-width="1"/>
  <text x="150" y="372" text-anchor="middle" font-size="9.2" font-weight="600" fill="#4b5563">Gemma 4 (ok)</text>

  <polygon points="333,347 339.5,353.4 333,359.8 326.5,353.4" fill="#a86428" stroke="#ffffff" stroke-width="1.2"/>
  <text x="347" y="357" font-size="9.3" font-weight="600" fill="#7c4a1d">0.210 (3.1-lite)</text>

  <!-- X-axis labels -->
  <g font-size="9.8" fill="#374151" text-anchor="middle">
    <text x="122" y="427" font-weight="600">10</text>
    <text x="175" y="427" font-weight="600">30</text>
    <text x="252" y="427" font-weight="600">60</text>
    <text x="280" y="427" font-weight="700" fill="#a86428">70</text>
    <text x="309" y="427" font-weight="600" fill="#24476e">80</text>
    <text x="386" y="427" font-weight="600" fill="#24476e">110</text>
    <text x="518" y="427" font-weight="600">160 st</text>
    <text x="322" y="443" font-size="9.5" fill="#6b7280">Controlled Turn Budget (PLE_CODER_MAX_STEPS)</text>
  </g>

  <!-- Clean Legend Left -->
  <line x1="50" y1="472" x2="68" y2="472" stroke="#24476e" stroke-width="2.6"/>
  <text x="74" y="476" font-size="9.5" fill="#374151">footing baseline (3.5-lite)</text>
  <circle cx="222" cy="472" r="4.8" fill="#2f6f5e"/>
  <text x="232" y="476" font-size="9.5" font-weight="600" fill="#2f6f5e">+Thm 85 Prov. Graph (1.000)</text>
  <line x1="398" y1="472" x2="416" y2="472" stroke="#64748b" stroke-width="1.8" stroke-dasharray="5,3"/>
  <text x="422" y="476" font-size="9.5" fill="#374151">Thm 83 CDF (R²=0.815)</text>
  <line x1="50" y1="498" x2="68" y2="498" stroke="#4f8377" stroke-width="2.3"/>
  <text x="74" y="502" font-size="9.5" fill="#374151">fill-compaction (3.1 → 3.5)</text>
  <polygon points="222,492.5 227.5,498 222,503.5 216.5,498" fill="#a86428"/>
  <text x="232" y="502" font-size="9.5" fill="#374151">3.1-lite (90 st)</text>
  <polygon points="326,492.5 331.5,502.5 320.5,502.5" fill="#6b7280"/>
  <text x="338" y="502" font-size="9.5" fill="#374151">Gemma 4 (ok)</text>
  <circle cx="430" cy="498" r="4.2" fill="#a86428"/>
  <text x="439" y="502" font-size="9.5" fill="#7c4a1d">B=70 out-of-sample</text>

  <!-- RIGHT CARD: Controlled Before -> After Dumbbell Chart -->
  <rect x="606" y="76" width="568" height="442" rx="8" fill="#ffffff" stroke="#d1d5db" stroke-width="1.1"/>
  <text x="628" y="103" font-size="13.8" font-weight="700" fill="#111827">B. Controlled Live Harbor A/B Gains (Before → After)</text>
  <text x="628" y="121" font-size="11" fill="#6b7280">Same model, same container, isolated harness mechanism • Normalized [0, 1]</text>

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
  <text x="935" y="470" font-size="10" fill="#2f6f5e">Perfect PE score (Thm 85)</text>

  <rect x="628" y="482" width="524" height="24" rx="4" fill="#f9fafb" stroke="#d1d5db"/>
  <text x="890" y="498" text-anchor="middle" font-size="9.4" font-weight="600" fill="#374151">Zero-Shot Transfer: lv-cable (1.00 prec) • spillway (0.135) • landscape (0.078) • shoring (0.066) • fire-test (0.038)</text>
</svg>
"""
    p = OUT_DIR / "fig2_score_vs_cost.svg"
    p.write_text(svg.strip(), encoding="utf-8")
    return p


def write_fig3_failure_breakdown() -> Path:
    # Calm academic horizontal bar chart across ALL 72 measured real Harbor trials
    categories = [
        ("Cross-Channel Provenance & [h=1] Cliff", "27", "37.5%", 27, "Footing Solved 1.000 (Thm 85–86)", "#b57438"),
        ("Local Free-Tier API Quota / 16k TPM", "16", "22.2%", 16, "62s Pacer, 136s Backoff & Cloud", "#64748b"),
        ("Stub / Ungrounded / Uncited Registers", "10", "13.9%", 10, "Fixed: 0/23 → 23/23 Cited (Thm 79)", "#3a7563"),
        ("Binary / 20KB Vision / MCP Noise / IFC", "10", "13.9%", 10, "OOB Vision & Thm 86 MCP Filter", "#3a7563"),
        ("Turn-Budget Truncation (≤70 steps)", "8", "11.1%", 8, "Cliff p = 0.012 (μ̂ = 73.5, Thm 83)", "#3a7563"),
        ("Zero-Failure Perfect PE Audit (1.000)", "1", "1.4%", 1, "62/62 pts, 17/17 (Thm 85 Graph)", "#24476e"),
    ]

    bar_x = 398
    max_bar_w = 430
    rows_svg = []
    y = 202
    for label, cnt_s, pct_s, cnt, status, col in categories:
        w = max(24, int((cnt / 28.0) * max_bar_w))
        inside = w >= 92
        val_txt = (
            f'<text x="{bar_x + w - 10}" y="{y + 18.5}" text-anchor="end" font-size="11" font-weight="700" fill="#ffffff">{cnt_s} ({pct_s})</text>'
            if inside else
            f'<text x="{bar_x + w + 8}" y="{y + 18.5}" font-size="11" font-weight="700" fill="{col}">{cnt_s} ({pct_s})</text>'
        )
        rows_svg.append(
            f'<text x="382" y="{y + 18.5}" text-anchor="end" font-size="12" font-weight="600" fill="#1f2937">{html.escape(label)}</text>'
            f'<rect x="{bar_x}" y="{y + 2}" width="{max_bar_w}" height="24" rx="4" fill="#f3f4f6"/>'
            f'<rect x="{bar_x}" y="{y + 2}" width="{w}" height="24" rx="4" fill="{col}"/>'
            f'{val_txt}'
            f'<rect x="{bar_x + max_bar_w + 16}" y="{y + 3}" width="266" height="22" rx="4" fill="#f9fafb" stroke="#e5e7eb"/>'
            f'<text x="{bar_x + max_bar_w + 149}" y="{y + 17.5}" text-anchor="middle" font-size="10.6" font-weight="600" fill="#374151">{html.escape(status)}</text>'
        )
        y += 45

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="14 8 1172 522" font-family="{FONT}">
  {COMMON_DEFS}
  <rect width="1200" height="540" fill="#ffffff"/>

  <!-- Title -->
  <text x="600" y="38" text-anchor="middle" font-size="20" font-weight="700" fill="#111827" letter-spacing="-0.2">Dev-Set Outcome &amp; Failure Breakdown Across All 72 Measured PLE Harbor Trials</text>
  <text x="600" y="60" text-anchor="middle" font-size="12.2" fill="#4b5563">21 of 29 Dev Tasks (72.4%)  •  9 Positive Tasks Across All 4 Disciplines  •  1.000 Peak (62/62)  •  Artifact Gate p &lt; 10⁻⁶</text>

  <!-- Main Card -->
  <rect x="28" y="80" width="1144" height="436" rx="8" fill="#ffffff" stroke="#d1d5db" stroke-width="1.1"/>

  <!-- Calm Stacked Proportion Bar -->
  <text x="52" y="109" font-size="11.2" font-weight="700" fill="#4b5563" letter-spacing="0.4">RESOLUTION STATUS ACROSS 72 MEASURED TRIALS</text>
  <rect x="52" y="121" width="440" height="32" rx="4" fill="#3a7563"/>
  <text x="272" y="142" text-anchor="middle" font-size="11.4" font-weight="600" fill="#ffffff">Mitigated &amp; Solved by Harness: 29 trials (40.3%)</text>
  <rect x="495" y="121" width="242" height="32" rx="4" fill="#64748b"/>
  <text x="616" y="142" text-anchor="middle" font-size="11.4" font-weight="600" fill="#ffffff">Local Quota: 16 (22.2%)</text>
  <rect x="740" y="121" width="408" height="32" rx="4" fill="#b57438"/>
  <text x="944" y="142" text-anchor="middle" font-size="11.4" font-weight="600" fill="#ffffff">Remaining Headroom: 27 trials (37.5%)</text>

  <!-- Section Divider + Column Headers -->
  <line x1="52" y1="173" x2="1148" y2="173" stroke="#e5e7eb" stroke-width="1"/>
  <text x="382" y="192" text-anchor="end" font-size="10.5" font-weight="700" fill="#6b7280" letter-spacing="0.4">OUTCOME / FAILURE CLASS</text>
  <text x="400" y="192" font-size="10.5" font-weight="700" fill="#6b7280" letter-spacing="0.4">TRIAL COUNT &amp; SHARE</text>
  <text x="977" y="192" text-anchor="middle" font-size="10.5" font-weight="700" fill="#6b7280" letter-spacing="0.4">INTERVENTION &amp; STATUS</text>

  {''.join(rows_svg)}

  <!-- Footer Coverage Strip -->
  <rect x="52" y="476" width="1096" height="26" rx="4" fill="#f9fafb" stroke="#e5e7eb"/>
  <text x="600" y="493" text-anchor="middle" font-size="11.2" fill="#374151">
    Evaluated Disciplines: <tspan font-weight="700" fill="#111827">8 Civil</tspan> (38 trials)  •  <tspan font-weight="700" fill="#111827">4 Structural</tspan> (16 trials)  •  <tspan font-weight="700" fill="#111827">4 Electrical</tspan> (11 trials)  •  <tspan font-weight="700" fill="#111827">5 Mechanical</tspan> (7 trials)  =  <tspan font-weight="700" fill="#24476e">72 Real Trials</tspan>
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
