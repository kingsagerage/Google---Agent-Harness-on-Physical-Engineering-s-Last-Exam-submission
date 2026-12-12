"""Generate 3 publication-grade SVG + 2x high-DPI PNG figures for the PLE Stage 1 write-up."""

from __future__ import annotations

import html
import shutil
import subprocess
import tempfile
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parents[1] / "writeup" / "figures"

FONT = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial, sans-serif"

COMMON_DEFS = """
  <defs>
    <filter id="cardShadow" x="-4%" y="-6%" width="108%" height="116%">
      <feDropShadow dx="0" dy="3" stdDeviation="6" flood-color="#0f172a" flood-opacity="0.06"/>
    </filter>
    <filter id="softShadow" x="-5%" y="-8%" width="110%" height="120%">
      <feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#0f172a" flood-opacity="0.05"/>
    </filter>
    <linearGradient id="hdrIndigo" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#1e3a8a"/>
      <stop offset="100%" stop-color="#2563eb"/>
    </linearGradient>
    <linearGradient id="hdrTeal" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#115e59"/>
      <stop offset="100%" stop-color="#0d9488"/>
    </linearGradient>
    <linearGradient id="hdrViolet" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#4c1d95"/>
      <stop offset="100%" stop-color="#7c3aed"/>
    </linearGradient>
    <linearGradient id="hdrSlate" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#1e293b"/>
      <stop offset="100%" stop-color="#334155"/>
    </linearGradient>
    <marker id="arrSlate" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1.2 L 9.5 5 L 0 8.8 z" fill="#475569"/>
    </marker>
    <marker id="arrBlue" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1.2 L 9.5 5 L 0 8.8 z" fill="#2563eb"/>
    </marker>
    <marker id="arrEmerald" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1.2 L 9.5 5 L 0 8.8 z" fill="#059669"/>
    </marker>
    <marker id="arrViolet" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
      <path d="M 0 1.2 L 9.5 5 L 0 8.8 z" fill="#7c3aed"/>
    </marker>
  </defs>
"""


def write_fig1_architecture() -> Path:
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="14 10 1172 618" font-family="{FONT}">
  {COMMON_DEFS}
  <rect width="1200" height="640" fill="#f8fafc"/>

  <!-- Title Bar -->
  <text x="600" y="38" text-anchor="middle" font-size="22" font-weight="800" fill="#0f172a" letter-spacing="-0.3">PLE-Coder Architecture: Wake–Sleep Skill Tree &amp; Verification Harness</text>
  <text x="600" y="60" text-anchor="middle" font-size="13" fill="#475569">Two-Container Protocol v1  •  30 Verified Python Leaves (b_max = 5)  •  Out-of-Band Nyquist Vision  •  Empirical-Bayes Offline Sleep</text>

  <!-- HARNESS CONTAINER -->
  <g filter="url(#cardShadow)">
    <rect x="28" y="82" width="750" height="402" rx="14" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.2"/>
    <path d="M 28 96 Q 28 82 42 82 L 764 82 Q 778 82 778 96 L 778 120 L 28 120 Z" fill="url(#hdrIndigo)"/>
  </g>
  <text x="46" y="106" font-size="13.5" font-weight="700" fill="#ffffff" letter-spacing="0.4">HARNESS CONTAINER</text>
  <rect x="215" y="91" width="90" height="20" rx="10" fill="#ffffff" fill-opacity="0.18"/>
  <text x="260" y="105" text-anchor="middle" font-size="10.8" font-weight="600" fill="#ffffff">113 MiB</text>
  <rect x="313" y="91" width="142" height="20" rx="10" fill="#ffffff" fill-opacity="0.18"/>
  <text x="384" y="105" text-anchor="middle" font-size="10.8" font-weight="600" fill="#ffffff">egress: model API only</text>
  <rect x="463" y="91" width="132" height="20" rx="10" fill="#ffffff" fill-opacity="0.18"/>
  <text x="529" y="105" text-anchor="middle" font-size="10.8" font-weight="600" fill="#ffffff">45–80.1% cache hit</text>

  <!-- Step 1: Turn-0 Bootstrap -->
  <g filter="url(#softShadow)">
    <rect x="46" y="138" width="212" height="172" rx="10" fill="#f8fafc" stroke="#bfdbfe" stroke-width="1.5"/>
  </g>
  <circle cx="68" cy="160" r="11" fill="#2563eb"/>
  <text x="68" y="164" text-anchor="middle" font-size="11.5" font-weight="800" fill="#ffffff">1</text>
  <text x="86" y="164" font-size="12.5" font-weight="700" fill="#1e3a8a">Turn-0 Bootstrap</text>
  <text x="60" y="188" font-size="11.2" fill="#334155">• Reads task.md &amp; file tree</text>
  <text x="60" y="207" font-size="11.2" fill="#334155">• Extracts .xlsx / .csv / .json</text>
  <text x="69" y="222" font-size="11.2" fill="#334155">schemas &amp; row keys</text>
  <text x="60" y="241" font-size="11.2" fill="#334155">• Builds ~200 B MCP</text>
  <text x="69" y="256" font-size="11.2" fill="#334155">namespace histogram</text>
  <rect x="60" y="274" width="184" height="24" rx="6" fill="#dbeafe"/>
  <text x="152" y="290" text-anchor="middle" font-size="10.6" font-weight="700" fill="#1d4ed8">&lt;1 s • Saves 4+ turns • Zero bloat</text>

  <!-- Step 2: Wake Agent Loop -->
  <g filter="url(#softShadow)">
    <rect x="282" y="138" width="232" height="172" rx="10" fill="#fffbeb" stroke="#fde68a" stroke-width="1.5"/>
  </g>
  <circle cx="304" cy="160" r="11" fill="#d97706"/>
  <text x="304" y="164" text-anchor="middle" font-size="11.5" font-weight="800" fill="#ffffff">2</text>
  <text x="322" y="164" font-size="12.5" font-weight="700" fill="#92400e">Wake Agent Loop</text>
  <text x="296" y="188" font-size="11.2" fill="#334155">• Native tool_calls + JSON fallback</text>
  <text x="296" y="207" font-size="11.2" fill="#334155">• OOB Nyquist tiled vision (W=1)</text>
  <text x="296" y="226" font-size="11.2" fill="#334155">• Numeric O(W) sliding compactor</text>
  <text x="296" y="245" font-size="11.2" fill="#334155">• 62 s TPM pacer + 136 s backoff</text>
  <text x="296" y="264" font-size="11.2" fill="#334155">• Duplicate-tile &amp; empty-cmd guard</text>
  <rect x="296" y="276" width="204" height="22" rx="6" fill="#fef3c7"/>
  <text x="398" y="291" text-anchor="middle" font-size="10.5" font-weight="700" fill="#b45309">Up to 160 steps • Cross-family safe</text>

  <!-- Step 4: 7-Layer Pre-Finish Gate -->
  <g filter="url(#softShadow)">
    <rect x="538" y="138" width="222" height="172" rx="10" fill="#fff1f2" stroke="#fecdd3" stroke-width="1.5"/>
  </g>
  <circle cx="560" cy="160" r="11" fill="#be123c"/>
  <text x="560" y="164" text-anchor="middle" font-size="11.5" font-weight="800" fill="#ffffff">4</text>
  <text x="578" y="164" font-size="12.5" font-weight="700" fill="#881337">7-Layer Pre-Finish Gate</text>
  <text x="552" y="186" font-size="10.8" fill="#334155">✓ ZIP/PDF/XLSX/DXF/IFC magic</text>
  <text x="552" y="202" font-size="10.8" fill="#334155">✓ SHA-256 template mutation</text>
  <text x="552" y="218" font-size="10.8" fill="#334155">✓ In-place row fill (min-check)</text>
  <text x="552" y="234" font-size="10.8" fill="#334155">✓ Zero unevaluated =FORMULAs</text>
  <text x="552" y="250" font-size="10.8" fill="#334155">✓ Column-scoped file citations</text>
  <text x="552" y="266" font-size="10.8" fill="#334155">✓ Post-write + MCP + zoom check</text>
  <rect x="552" y="276" width="194" height="22" rx="6" fill="#ffe4e6"/>
  <text x="649" y="291" text-anchor="middle" font-size="10.5" font-weight="700" fill="#be123c">Blocks premature finish → repair</text>

  <!-- Step 3: Progressive-Disclosure Skill Tree -->
  <g filter="url(#softShadow)">
    <rect x="46" y="330" width="714" height="136" rx="10" fill="#ecfdf5" stroke="#a7f3d0" stroke-width="1.5"/>
  </g>
  <circle cx="68" cy="352" r="11" fill="#059669"/>
  <text x="68" y="356" text-anchor="middle" font-size="11.5" font-weight="800" fill="#ffffff">3</text>
  <text x="86" y="356" font-size="12.8" font-weight="700" fill="#065f46">Progressive-Disclosure Hierarchical Skill Tree</text>
  <rect x="408" y="341" width="166" height="20" rx="10" fill="#d1fae5"/>
  <text x="491" y="355" text-anchor="middle" font-size="10.6" font-weight="700" fill="#047857">v0.5.0 • 30 Verified Leaves</text>
  <rect x="582" y="341" width="84" height="20" rx="10" fill="#d1fae5"/>
  <text x="624" y="355" text-anchor="middle" font-size="10.6" font-weight="700" fill="#047857">b_max = 5</text>

  <!-- 3 Tree Subcards -->
  <rect x="60" y="372" width="162" height="82" rx="8" fill="#ffffff" stroke="#6ee7b7"/>
  <text x="141" y="390" text-anchor="middle" font-size="11.5" font-weight="700" fill="#047857">shared (5, depth 2)</text>
  <text x="141" y="407" text-anchor="middle" font-size="10.3" fill="#334155">manifest • unit converter</text>
  <text x="141" y="422" text-anchor="middle" font-size="10.3" fill="#334155">CSV auditor • DXF parser</text>
  <text x="141" y="437" text-anchor="middle" font-size="10.3" fill="#334155">spec text extractor</text>

  <rect x="234" y="372" width="182" height="82" rx="8" fill="#ffffff" stroke="#6ee7b7"/>
  <text x="325" y="390" text-anchor="middle" font-size="11.5" font-weight="700" fill="#047857">verify (5, depth 2)</text>
  <text x="325" y="407" text-anchor="middle" font-size="10.3" fill="#334155">safety gate • Pareto opt.</text>
  <text x="325" y="422" text-anchor="middle" font-size="10.3" fill="#334155">physics conservation check</text>
  <text x="325" y="437" text-anchor="middle" font-size="10.3" fill="#334155">register check • req. miner</text>

  <rect x="428" y="372" width="318" height="82" rx="8" fill="#ffffff" stroke="#6ee7b7"/>
  <text x="587" y="390" text-anchor="middle" font-size="11.5" font-weight="700" fill="#047857">domains (4 disciplines × 5 leaves = 20, depth 3)</text>
  <text x="442" y="407" font-size="10.2" fill="#334155"><tspan font-weight="700" fill="#0f172a">Struct:</tspan> beam, diaphragm, deck, seismic, ACI318</text>
  <text x="442" y="421" font-size="10.2" fill="#334155"><tspan font-weight="700" fill="#0f172a">Mech:</tspan> duct, LCC, flush, cooling tower, psychro</text>
  <text x="442" y="435" font-size="10.2" fill="#334155"><tspan font-weight="700" fill="#0f172a">Elec / Civil:</tspan> V-drop, NEC, fault, Manning, footing</text>
  <text x="442" y="448" font-size="9.7" fill="#64748b">+ DER, transformer, spillway, Proctor, retaining wall</text>

  <!-- TASK CONTAINER -->
  <g filter="url(#cardShadow)">
    <rect x="832" y="82" width="340" height="244" rx="14" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.2"/>
    <path d="M 832 96 Q 832 82 846 82 L 1158 82 Q 1172 82 1172 96 L 1172 120 L 832 120 Z" fill="url(#hdrTeal)"/>
  </g>
  <text x="850" y="106" font-size="13.5" font-weight="700" fill="#ffffff" letter-spacing="0.4">TASK CONTAINER</text>
  <rect x="992" y="91" width="164" height="20" rx="10" fill="#ffffff" fill-opacity="0.18"/>
  <text x="1074" y="105" text-anchor="middle" font-size="10.5" font-weight="600" fill="#ffffff">isolated • no network</text>

  <text x="852" y="144" font-size="12" font-weight="700" fill="#115e59">Engineering World &amp; Bridge</text>
  <text x="852" y="166" font-size="11.2" fill="#334155">• Source docs: PDF, XLSX, DOCX, CAD, IFC</text>
  <text x="852" y="186" font-size="11.2" fill="#334155">• Local MCP apps: email, RFIs, registers</text>
  <text x="852" y="206" font-size="11.2" fill="#334155">• Auto binary→text &amp; OOB /tmp PNG render</text>
  <text x="852" y="226" font-size="11.2" fill="#334155">• Python physics solvers &amp; IFC tessellation</text>
  <rect x="850" y="244" width="304" height="64" rx="9" fill="#f0fdfa" stroke="#99f6e4"/>
  <text x="1002" y="266" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f766e">Verified Deliverables</text>
  <text x="1002" y="284" text-anchor="middle" font-size="10.8" fill="#334155">submission.zip • .docx / .pdf memos</text>
  <text x="1002" y="299" text-anchor="middle" font-size="10.8" fill="#334155">solution.py • model.ifc</text>

  <!-- MODEL API GATEWAY -->
  <g filter="url(#cardShadow)">
    <rect x="832" y="346" width="340" height="138" rx="14" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.2"/>
    <path d="M 832 360 Q 832 346 846 346 L 1158 346 Q 1172 346 1172 360 L 1172 382 L 832 382 Z" fill="url(#hdrViolet)"/>
  </g>
  <text x="850" y="369" font-size="13" font-weight="700" fill="#ffffff" letter-spacing="0.4">MULTI-FAMILY MODEL GATEWAY</text>
  <text x="852" y="406" font-size="11.3" fill="#0f172a"><tspan font-weight="700" fill="#5b21b6">Competition:</tspan> google-cloud/gemini-4-argon</text>
  <text x="852" y="426" font-size="11.1" fill="#334155"><tspan font-weight="700" fill="#0f172a">Live Harbor OK:</tspan> Gemini 3.5 &amp; 3.1 Flash-Lite,</text>
  <text x="852" y="443" font-size="11.1" fill="#334155">Open-Weight Gemma 4 26B-A4B (MoE)</text>
  <text x="852" y="464" font-size="10.6" font-weight="600" fill="#6d28d9">• Claude Opus 5.5 cache_control verified</text>

  <!-- OFFLINE SLEEP PHASE -->
  <g filter="url(#cardShadow)">
    <rect x="28" y="508" width="1144" height="110" rx="14" fill="#ffffff" stroke="#94a3b8" stroke-width="1.4" stroke-dasharray="7,4"/>
    <path d="M 28 522 Q 28 508 42 508 L 1158 508 Q 1172 508 1172 522 L 1172 542 L 28 542 Z" fill="url(#hdrSlate)"/>
  </g>
  <circle cx="50" cy="525" r="10" fill="#10b981"/>
  <text x="50" y="529" text-anchor="middle" font-size="11" font-weight="800" fill="#ffffff">5</text>
  <text x="68" y="530" font-size="13" font-weight="700" fill="#ffffff" letter-spacing="0.3">OFFLINE SLEEP PHASE — Empirical-Bayes Structural RL (Frozen Model Weights)</text>

  <text x="48" y="566" font-size="11.8" fill="#1e293b">
    <tspan font-weight="700" fill="#0f172a">Ingest 61 Harbor trials (18 dev tasks)</tspan>  →  <tspan font-weight="700" fill="#0f172a">Shaped reward credit assignment</tspan>  →  <tspan font-weight="700" fill="#0f172a">Empirical-Bayes branch priors</tspan>  →  <tspan font-weight="700" fill="#0f172a">Kraft–MDL guardrail gate (≤80 tok/node)</tspan>
  </text>
  <rect x="48" y="582" width="174" height="24" rx="12" fill="#dcfce7"/>
  <text x="135" y="598" text-anchor="middle" font-size="11" font-weight="700" fill="#166534">3 Guardrails Distilled</text>
  <rect x="234" y="582" width="166" height="24" rx="12" fill="#dbeafe"/>
  <text x="317" y="598" text-anchor="middle" font-size="11" font-weight="700" fill="#1e40af">106 / 106 Unit Tests OK</text>
  <rect x="412" y="582" width="188" height="24" rx="12" fill="#ede9fe"/>
  <text x="506" y="598" text-anchor="middle" font-size="11" font-weight="700" fill="#5b21b6">84 Proved Theorems (22 docs)</text>
  <rect x="612" y="582" width="236" height="24" rx="12" fill="#fef3c7"/>
  <text x="730" y="598" text-anchor="middle" font-size="11" font-weight="700" fill="#92400e">kit validate &amp; Docker kit check PASS</text>

  <!-- CONNECTORS -->
  <line x1="258" y1="224" x2="280" y2="224" stroke="#475569" stroke-width="2" marker-end="url(#arrSlate)"/>
  <line x1="514" y1="224" x2="536" y2="224" stroke="#475569" stroke-width="2" marker-end="url(#arrSlate)"/>
  <line x1="398" y1="310" x2="398" y2="328" stroke="#059669" stroke-width="2.2" marker-end="url(#arrEmerald)"/>
  <line x1="778" y1="204" x2="830" y2="204" stroke="#2563eb" stroke-width="2.6" marker-end="url(#arrBlue)" marker-start="url(#arrBlue)"/>
  <rect x="782" y="182" width="44" height="16" rx="8" fill="#dbeafe"/>
  <text x="804" y="193" text-anchor="middle" font-size="9.5" font-weight="800" fill="#1d4ed8">WS v1</text>
  <line x1="778" y1="415" x2="830" y2="415" stroke="#7c3aed" stroke-width="2.2" marker-end="url(#arrViolet)" marker-start="url(#arrViolet)"/>
  <line x1="600" y1="484" x2="600" y2="506" stroke="#475569" stroke-width="2.2" marker-end="url(#arrSlate)"/>
</svg>
"""
    p = OUT_DIR / "fig1_architecture.svg"
    p.write_text(svg.strip(), encoding="utf-8")
    return p


def write_fig2_score_vs_cost() -> Path:
    # Panel A: Multi-Task Compute-Budget Scaling Curve (footing-settlement + fill-compaction + 3-model overlay)
    # Panel B: Clean Paired Before -> After Controlled Live Harbor A/B Dumbbell / Gain Chart!
    #   1. device-takeoff Cited Coverage (3.5-lite, Thm 79): 0.00 -> 1.00 (0/23 -> 23/23, +100%!)
    #   2. roof-deck-design Economic O' (3.5-lite, Thm 71-73): 0.00 -> 0.886 (+0.89!)
    #   3. footing-settlement Score (3.5-lite, >60 st): 0.00 -> 0.661 (41/62 pts)
    #   4. footing-settlement MCP Fix (3.5-lite, 200B vs 15KB): 0.113 -> 0.226 (2.0x, -50% tok)
    #   5. fill-compaction MCP Lift (3.1-lite, Thm 75): 0.019 -> 0.102 (5.4x, 2.7x faster)
    #   6. device-takeoff OOB Vision (3.1-lite, Thm 76): 0.070 -> 0.104 (+49%, 2.5x faster)
    ab_rows = [
        ("Takeoff Cited Rate", "3.5-lite • Thm 79", 0.000, 1.000, "0/23 → 23/23 (100%)", "#059669"),
        ("Roof-Deck Econ. O'", "3.5-lite • Thm 71–73", 0.000, 0.886, "0.00 → 0.886 (+0.89)", "#0d9488"),
        ("Footing Rubric Score", "3.5-lite • Budget", 0.000, 0.661, "0.00 → 0.661 (41/62)", "#2563eb"),
        ("Footing MCP Recovery", "3.5-lite • 200B vs 15KB", 0.113, 0.226, "2.0× score, -50% tok", "#4f46e5"),
        ("Fill-Compaction MCP", "3.1-lite • Thm 75", 0.019, 0.102, "5.4× score, 2.7× faster", "#7c3aed"),
        ("Takeoff OOB Vision", "3.1-lite • Thm 76", 0.070, 0.104, "+49% score, 2.5× faster", "#d97706"),
    ]
    # Panel B x-axis: 0.00 -> x=790, 1.00 -> x=1060 (width = 270px)
    bx0, bw = 790, 260
    ab_svg = []
    by = 152
    for title, sub, v0, v1, badge, col in ab_rows:
        x0 = bx0 + v0 * bw
        x1 = bx0 + v1 * bw
        tx = max(x1 + 12, bx0 + 10)
        pill_w = len(badge) * 5.8 + 10
        # Subtle row track + crisp white backdrop behind inline right-side metric labels
        ab_svg.append(
            f'<line x1="{bx0}" y1="{by}" x2="{bx0 + bw}" y2="{by}" stroke="#e2e8f0" stroke-width="4" stroke-linecap="round"/>'
            f'<line x1="{x0:.1f}" y1="{by}" x2="{x1:.1f}" y2="{by}" stroke="{col}" stroke-width="5" stroke-linecap="round"/>'
            f'<circle cx="{x0:.1f}" cy="{by}" r="5.5" fill="#ffffff" stroke="#64748b" stroke-width="2.2"/>'
            f'<circle cx="{x1:.1f}" cy="{by}" r="6.5" fill="{col}" stroke="#ffffff" stroke-width="2"/>'
            f'<text x="776" y="{by - 2}" text-anchor="end" font-size="11.5" font-weight="700" fill="#0f172a">{html.escape(title)}</text>'
            f'<text x="776" y="{by + 12}" text-anchor="end" font-size="9.5" fill="#64748b">{html.escape(sub)}</text>'
            f'<rect x="{tx - 4:.1f}" y="{by - 9}" width="{pill_w:.1f}" height="18" rx="4" fill="#ffffff"/>'
            f'<text x="{tx:.1f}" y="{by + 4}" font-size="10.2" font-weight="700" fill="{col}">{html.escape(badge)}</text>'
            if v1 < 0.72 else
            f'<line x1="{bx0}" y1="{by}" x2="{bx0 + bw}" y2="{by}" stroke="#e2e8f0" stroke-width="4" stroke-linecap="round"/>'
            f'<line x1="{x0:.1f}" y1="{by}" x2="{x1:.1f}" y2="{by}" stroke="{col}" stroke-width="5" stroke-linecap="round"/>'
            f'<circle cx="{x0:.1f}" cy="{by}" r="5.5" fill="#ffffff" stroke="#64748b" stroke-width="2.2"/>'
            f'<circle cx="{x1:.1f}" cy="{by}" r="6.5" fill="{col}" stroke="#ffffff" stroke-width="2"/>'
            f'<text x="776" y="{by - 2}" text-anchor="end" font-size="11.5" font-weight="700" fill="#0f172a">{html.escape(title)}</text>'
            f'<text x="776" y="{by + 12}" text-anchor="end" font-size="9.5" fill="#64748b">{html.escape(sub)}</text>'
            f'<text x="{x1 - 12:.1f}" y="{by - 10}" text-anchor="end" font-size="10.2" font-weight="700" fill="{col}">{html.escape(badge)}</text>'
        )
        by += 50

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="14 8 1172 522" font-family="{FONT}">
  {COMMON_DEFS}
  <defs>
    <linearGradient id="areaBlue" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#2563eb" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#2563eb" stop-opacity="0.01"/>
    </linearGradient>
    <linearGradient id="areaTeal" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#059669" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#059669" stop-opacity="0.01"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="540" fill="#f8fafc"/>

  <!-- Title -->
  <text x="600" y="36" text-anchor="middle" font-size="21" font-weight="800" fill="#0f172a" letter-spacing="-0.3">Empirical Scaling, Theorem 83 Cliff Fit &amp; Live Harbor A/B Gains (61 Real Trials)</text>
  <text x="600" y="57" text-anchor="middle" font-size="12.5" fill="#475569">Left: True-scale step-budget phase transition (p = 0.018, R² = 0.80 vs 0.54 lin)  •  Right: Controlled before → after lifts across 6 mechanisms</text>

  <!-- LEFT CARD -->
  <g filter="url(#cardShadow)">
    <rect x="26" y="76" width="560" height="442" rx="14" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.2"/>
  </g>
  <text x="48" y="104" font-size="14.5" font-weight="700" fill="#0f172a">A. Compute-Budget Phase Transition (Theorem 83)</text>
  <text x="48" y="122" font-size="11.2" fill="#64748b">Linear turn budget B ∈ [10, 160] • Fitted Gaussian CDF μ̂ = 71 st (R² = 0.80)</text>

  <!-- Chart A coordinates: x(B) = 96 + (B/170)*448; y(s) = 408 - s * 325 -->
  <!-- Gridlines -->
  <g stroke="#f1f5f9" stroke-width="1.2">
    <line x1="92" y1="343" x2="552" y2="343"/>
    <line x1="92" y1="278" x2="552" y2="278"/>
    <line x1="92" y1="213" x2="552" y2="213"/>
    <line x1="92" y1="148" x2="552" y2="148"/>
  </g>
  <line x1="92" y1="408" x2="552" y2="408" stroke="#94a3b8" stroke-width="1.5"/>
  <line x1="92" y1="408" x2="92" y2="148" stroke="#94a3b8" stroke-width="1.5"/>

  <!-- Y-axis ticks -->
  <g font-size="10.8" fill="#64748b" text-anchor="end">
    <text x="82" y="412">0.00</text>
    <text x="82" y="347">0.20</text>
    <text x="82" y="282">0.40</text>
    <text x="82" y="217">0.60</text>
    <text x="82" y="152">0.80</text>
  </g>
  <text x="42" y="278" text-anchor="middle" font-size="11.8" font-weight="700" fill="#334155" transform="rotate(-90 42 278)">Official PLE Score</text>

  <!-- Headroom Band (>0.661 -> y=193.2) -->
  <rect x="93" y="148" width="459" height="45.2" fill="#fef3c7" fill-opacity="0.65"/>
  <text x="322" y="166" text-anchor="middle" font-size="10.8" font-weight="700" fill="#92400e">Remaining Headroom (&gt;0.661): Cross-Channel Provenance (Thm 84)</text>
  <text x="322" y="182" text-anchor="middle" font-size="9.8" fill="#b45309">Physics 24/24 (100%) vs. Provenance 0/14 (0%) • Exact Fisher p = 1.03×10⁻¹⁰</text>

  <!-- Synthesis Cliff Vertical Guide at mu_crit = 71 st -> x = 283.1 -->
  <line x1="283" y1="194" x2="283" y2="408" stroke="#e11d48" stroke-width="1.5" stroke-dasharray="5,4"/>
  <rect x="114" y="206" width="156" height="34" rx="6" fill="#fff1f2" stroke="#fecdd3"/>
  <text x="192" y="220" text-anchor="middle" font-size="10" font-weight="700" fill="#be123c">Thm 83 Cliff: μ̂ = 71 st</text>
  <text x="192" y="233" text-anchor="middle" font-size="9.3" fill="#be123c">Fisher p = 0.018 • R² = 0.80</text>

  <!-- True linear x positions: 10->122, 30->175, 60->254, 80->307, 90->333, 110->386, 160->518 -->
  <!-- Shaded areas -->
  <polygon points="122,408 175,408 254,408 307,256.0 386,229.8 518,193.2 518,408" fill="url(#areaBlue)"/>
  <polygon points="122,408 175,401.8 333,374.9 518,350.8 518,408" fill="url(#areaTeal)"/>

  <!-- Theorem 83 Fitted Shifted Gaussian CDF S(B) = 0.473 * Phi((B - 71)/4): dashed indigo curve -->
  <polyline points="122,408 254,407.5 268,402.0 278,365.0 283,331.1 290,285.0 300,258.5 307,254.6 386,254.3 518,254.3" fill="none" stroke="#6366f1" stroke-width="2.1" stroke-dasharray="6,4"/>

  <!-- Series 1: footing-settlement (3.5-lite): (10,0),(30,0),(60,0),(80,0.468),(110,0.548),(160,0.661 peak / 0.435 Run 2) -->
  <line x1="518" y1="193.2" x2="518" y2="266.6" stroke="#2563eb" stroke-width="2.2" stroke-dasharray="3,3"/>
  <polyline points="122,408 175,408 254,408 307,256.0 386,229.8 518,193.2" fill="none" stroke="#2563eb" stroke-width="3.0" stroke-linejoin="round"/>
  <circle cx="122" cy="408" r="4.8" fill="#2563eb"/>
  <circle cx="175" cy="408" r="4.8" fill="#2563eb"/>
  <circle cx="254" cy="408" r="4.8" fill="#2563eb"/>
  <circle cx="307" cy="256.0" r="5.8" fill="#2563eb" stroke="#ffffff" stroke-width="1.8"/>
  <circle cx="386" cy="229.8" r="5.8" fill="#2563eb" stroke="#ffffff" stroke-width="1.8"/>
  <circle cx="518" cy="193.2" r="6.5" fill="#2563eb" stroke="#ffffff" stroke-width="2.2"/>
  <circle cx="518" cy="266.6" r="5.2" fill="#ffffff" stroke="#2563eb" stroke-width="2.4"/>

  <!-- Series 1 Labels (cleanly placed in open space) -->
  <rect x="296" y="228" width="52" height="18" rx="4" fill="#eff6ff" stroke="#bfdbfe"/>
  <text x="322" y="240" text-anchor="middle" font-size="9.5" font-weight="700" fill="#1d4ed8">0.468</text>
  <rect x="366" y="201" width="52" height="18" rx="4" fill="#eff6ff" stroke="#bfdbfe"/>
  <text x="392" y="213" text-anchor="middle" font-size="9.5" font-weight="700" fill="#1d4ed8">0.548</text>
  <rect x="424" y="198" width="84" height="19" rx="5" fill="#eff6ff" stroke="#bfdbfe"/>
  <text x="466" y="211" text-anchor="middle" font-size="9.8" font-weight="700" fill="#1d4ed8">0.661 peak</text>
  <text x="518" y="284" text-anchor="middle" font-size="9.4" font-weight="600" fill="#1d4ed8">0.435 (R2)</text>

  <!-- Series 2: fill-compaction: (10,0),(30,0.019->401.8),(90,0.102->374.9),(160,0.176->350.8) -->
  <polyline points="122,408 175,401.8 333,374.9 518,350.8" fill="none" stroke="#059669" stroke-width="2.8" stroke-linejoin="round"/>
  <rect x="118" y="404" width="8" height="8" rx="1.5" fill="#059669"/>
  <rect x="171" y="397.8" width="8" height="8" rx="1.5" fill="#059669"/>
  <rect x="329" y="370.9" width="8" height="8" rx="1.5" fill="#059669"/>
  <rect x="513.5" y="346.3" width="9" height="9" rx="2" fill="#059669" stroke="#ffffff" stroke-width="1.5"/>
  <text x="190" y="394" font-size="9.3" font-weight="700" fill="#047857">0.019</text>
  <rect x="426" y="372" width="86" height="20" rx="5" fill="#ecfdf5" stroke="#a7f3d0"/>
  <text x="469" y="386" text-anchor="middle" font-size="9.8" font-weight="700" fill="#047857">0.176 (9.3×)</text>

  <!-- Cross-model overlay points on footing-settlement -->
  <!-- Gemma 4 (25 steps -> x=162, score 0.000, ok) -->
  <polygon points="162,401 168.5,412 155.5,412" fill="#7c3aed" stroke="#ffffff" stroke-width="1.2"/>
  <line x1="152" y1="378" x2="160" y2="401" stroke="#7c3aed" stroke-width="1.2"/>
  <rect x="108" y="359" width="88" height="19" rx="5" fill="#f5f3ff" stroke="#ddd6fe"/>
  <text x="152" y="372" text-anchor="middle" font-size="9.3" font-weight="700" fill="#6d28d9">Gemma 4 (ok)</text>

  <!-- Gemini 3.1 (90 steps -> x=333, score 0.210 -> y=339.8) -->
  <polygon points="333,332.3 340.5,339.8 333,347.3 325.5,339.8" fill="#ea580c" stroke="#ffffff" stroke-width="1.4"/>
  <rect x="348" y="328" width="98" height="19" rx="5" fill="#fff7ed" stroke="#fed7aa"/>
  <text x="397" y="341" text-anchor="middle" font-size="9.5" font-weight="700" fill="#c2410c">0.210 (3.1-lite)</text>

  <!-- X-axis labels (true linear scale) -->
  <g font-size="10" fill="#334155" text-anchor="middle">
    <text x="122" y="427" font-weight="700">10</text>
    <text x="175" y="427" font-weight="700">30</text>
    <text x="254" y="427" font-weight="700">60</text>
    <text x="307" y="427" font-weight="700" fill="#1d4ed8">80</text>
    <text x="386" y="427" font-weight="700" fill="#1d4ed8">110</text>
    <text x="518" y="427" font-weight="700">160 st</text>
    <text x="322" y="443" font-size="9.6" fill="#64748b">Controlled Turn Budget (PLE_CODER_MAX_STEPS)</text>
  </g>

  <!-- Clean 2x2 Legend Left -->
  <line x1="52" y1="472" x2="72" y2="472" stroke="#2563eb" stroke-width="3.0"/>
  <text x="78" y="476" font-size="9.9" fill="#334155">footing-settlement (3.5-lite)</text>
  <line x1="258" y1="472" x2="278" y2="472" stroke="#6366f1" stroke-width="2.2" stroke-dasharray="5,3"/>
  <text x="284" y="476" font-size="9.9" fill="#334155">Theorem 83 fitted CDF (R²=0.80)</text>
  <line x1="52" y1="498" x2="72" y2="498" stroke="#059669" stroke-width="2.8"/>
  <text x="78" y="502" font-size="9.9" fill="#334155">fill-compaction (3.1 → 3.5)</text>
  <polygon points="264,492 270,498 264,504 258,498" fill="#ea580c"/>
  <text x="275" y="502" font-size="9.9" fill="#334155">3.1-lite (90 st)</text>
  <polygon points="376,492 382,503 370,503" fill="#7c3aed"/>
  <text x="388" y="502" font-size="9.9" fill="#334155">Gemma 4 (paced ok)</text>

  <!-- RIGHT CARD: Controlled Before -> After Dumbbell Chart -->
  <g filter="url(#cardShadow)">
    <rect x="606" y="76" width="568" height="442" rx="14" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.2"/>
  </g>
  <text x="628" y="104" font-size="14.5" font-weight="700" fill="#0f172a">B. Controlled Live Harbor A/B Gains (Before → After)</text>
  <text x="628" y="122" font-size="11.2" fill="#64748b">Same model, same container, isolated harness mechanism • Normalized [0, 1]</text>

  <!-- Vertical gridlines for Panel B: 0.00 (790), 0.25 (855), 0.50 (920), 0.75 (985), 1.00 (1050) -->
  <g stroke="#f1f5f9" stroke-width="1.2">
    <line x1="790" y1="138" x2="790" y2="424"/>
    <line x1="855" y1="138" x2="855" y2="424"/>
    <line x1="920" y1="138" x2="920" y2="424"/>
    <line x1="985" y1="138" x2="985" y2="424"/>
    <line x1="1050" y1="138" x2="1050" y2="424"/>
  </g>
  <g font-size="10" fill="#64748b" text-anchor="middle">
    <text x="790" y="440">0.00</text>
    <text x="855" y="440">0.25</text>
    <text x="920" y="440">0.50</text>
    <text x="985" y="440">0.75</text>
    <text x="1050" y="440">1.00</text>
  </g>

  {''.join(ab_svg)}

  <!-- Legend + Zero-Shot Callout Strip in Panel B -->
  <circle cx="640" cy="466" r="5" fill="#ffffff" stroke="#64748b" stroke-width="2"/>
  <text x="651" y="470" font-size="10.2" fill="#475569">Baseline (before fix)</text>
  <circle cx="784" cy="466" r="5.5" fill="#059669"/>
  <text x="796" y="470" font-size="10.2" fill="#475569">Upgraded PLE-Coder (after fix)</text>

  <rect x="628" y="482" width="524" height="24" rx="7" fill="#f5f3ff" stroke="#ddd6fe"/>
  <text x="890" y="498" text-anchor="middle" font-size="10.2" font-weight="700" fill="#5b21b6">Zero-Shot Unseen Transfer: lv-cable (1.00 prec, -$9.8k) • spillway (0.135) • fire-test (0.038, Mech)</text>
</svg>
"""
    p = OUT_DIR / "fig2_score_vs_cost.svg"
    p.write_text(svg.strip(), encoding="utf-8")
    return p


def write_fig3_failure_breakdown() -> Path:
    # Executive 2-part chart: Top proportion ribbon + Ranked bar chart across ALL 61 real Harbor trials
    categories = [
        ("Cross-Channel Provenance & [h=1] Cliff", "21", "34.4%", 21, "Frontier Headroom (Thm 81 & 84)", "#d97706", "#fef3c7"),
        ("Local Free-Tier API Quota / 16k TPM", "15", "24.6%", 15, "62s Pacer, 136s Backoff & Cloud", "#2563eb", "#dbeafe"),
        ("Stub / Ungrounded / Uncited Registers", "10", "16.4%", 10, "Fixed: 0/23 → 23/23 Cited (Thm 79)", "#059669", "#dcfce7"),
        ("Binary / 20KB Vision / Loop / Schema / IFC", "8", "13.1%", 8, "OOB Nyquist Vision & Loop Guard", "#059669", "#dcfce7"),
        ("Turn-Budget Truncation (≤60 steps)", "7", "11.5%", 7, "Cliff p=0.018 (μ̂=71 st, Thm 83)", "#059669", "#dcfce7"),
    ]

    bar_x = 398
    max_bar_w = 430
    rows_svg = []
    y = 204
    for label, cnt_s, pct_s, cnt, status, col, pill_bg in categories:
        w = int((cnt / 22.0) * max_bar_w)
        rows_svg.append(
            f'<text x="382" y="{y + 20}" text-anchor="end" font-size="12.5" font-weight="700" fill="#1e293b">{html.escape(label)}</text>'
            f'<rect x="{bar_x}" y="{y + 2}" width="{max_bar_w}" height="28" rx="7" fill="#f1f5f9"/>'
            f'<rect x="{bar_x}" y="{y + 2}" width="{w}" height="28" rx="7" fill="{col}"/>'
            f'<text x="{bar_x + w - 10}" y="{y + 21}" text-anchor="end" font-size="11.5" font-weight="800" fill="#ffffff">{cnt_s} ({pct_s})</text>'
            f'<rect x="{bar_x + max_bar_w + 14}" y="{y + 4}" width="268" height="24" rx="12" fill="{pill_bg}"/>'
            f'<text x="{bar_x + max_bar_w + 148}" y="{y + 20}" text-anchor="middle" font-size="11" font-weight="700" fill="{col}">{html.escape(status)}</text>'
        )
        y += 54

    # Top proportion ribbon widths (total width = 1096, from x=52 to x=1148):
    # 25/61 = 41.0% (448px), 15/61 = 24.6% (268px), 21/61 = 34.4% (372px)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="14 8 1172 522" font-family="{FONT}">
  {COMMON_DEFS}
  <rect width="1200" height="540" fill="#f8fafc"/>

  <!-- Title -->
  <text x="600" y="38" text-anchor="middle" font-size="21" font-weight="800" fill="#0f172a" letter-spacing="-0.3">Dev-Set Failure Breakdown Across All 61 Live Official PLE Harbor Trials</text>
  <text x="600" y="60" text-anchor="middle" font-size="12.5" fill="#475569">18 of 29 Dev Tasks (62.1%)  •  Positive Scores in All 4 Disciplines (7 Tasks)  •  Artifact Gate Fisher p &lt; 10⁻⁶</text>

  <!-- Main Card -->
  <g filter="url(#cardShadow)">
    <rect x="28" y="80" width="1144" height="436" rx="14" fill="#ffffff" stroke="#e2e8f0" stroke-width="1.2"/>
  </g>

  <!-- Executive Stacked Proportion Ribbon -->
  <text x="52" y="110" font-size="12" font-weight="700" fill="#475569" letter-spacing="0.4">RESOLUTION STATUS ACROSS 61 TRIALS</text>
  <rect x="52" y="122" width="448" height="34" rx="8" fill="#059669"/>
  <text x="276" y="144" text-anchor="middle" font-size="12" font-weight="700" fill="#ffffff">Mitigated by Harness Gates: 25 trials (41.0%)</text>
  <rect x="504" y="122" width="268" height="34" rx="8" fill="#2563eb"/>
  <text x="638" y="144" text-anchor="middle" font-size="11.8" font-weight="700" fill="#ffffff">Local Quota: 15 (24.6%)</text>
  <rect x="776" y="122" width="372" height="34" rx="8" fill="#d97706"/>
  <text x="962" y="144" text-anchor="middle" font-size="12" font-weight="700" fill="#ffffff">Frontier Headroom: 21 trials (34.4%)</text>

  <!-- Section Divider + Column Headers -->
  <line x1="52" y1="176" x2="1148" y2="176" stroke="#f1f5f9" stroke-width="1.5"/>
  <text x="382" y="195" text-anchor="end" font-size="10.8" font-weight="700" fill="#64748b" letter-spacing="0.4">FAILURE CLASS</text>
  <text x="400" y="195" font-size="10.8" font-weight="700" fill="#64748b" letter-spacing="0.4">TRIAL COUNT &amp; SHARE</text>
  <text x="976" y="195" text-anchor="middle" font-size="10.8" font-weight="700" fill="#64748b" letter-spacing="0.4">INTERVENTION &amp; STATUS</text>

  {''.join(rows_svg)}

  <!-- Footer Coverage Strip -->
  <rect x="52" y="476" width="1096" height="26" rx="8" fill="#f8fafc" stroke="#e2e8f0"/>
  <text x="600" y="493" text-anchor="middle" font-size="11.2" font-weight="600" fill="#334155">
    Evaluated Disciplines: <tspan font-weight="700" fill="#0f172a">6 Civil</tspan> (28 trials)  •  <tspan font-weight="700" fill="#0f172a">4 Structural</tspan> (16 trials)  •  <tspan font-weight="700" fill="#0f172a">4 Electrical</tspan> (11 trials)  •  <tspan font-weight="700" fill="#0f172a">4 Mechanical</tspan> (6 trials)  =  <tspan font-weight="700" fill="#059669">61 Real Trials</tspan>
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
        f'<!DOCTYPE html><html><body style="margin:0;padding:0;background:#f8fafc;overflow:hidden;">'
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
        (write_fig1_architecture, 1500, 791),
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
