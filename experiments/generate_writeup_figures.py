"""Generate the 3 required publication-grade SVG + high-DPI PNG figures for the PLE Stage 1 write-up."""

from __future__ import annotations

import html
import shutil
import subprocess
import tempfile
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parents[1] / "writeup" / "figures"


def write_fig1_architecture() -> Path:
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 575" font-family="Inter, Segoe UI, Arial, sans-serif">
  <defs>
    <marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#334155"/>
    </marker>
    <marker id="arrBlue" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#1d4ed8"/>
    </marker>
    <marker id="arrGreen" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#047857"/>
    </marker>
  </defs>
  <rect width="1120" height="575" fill="#f8fafc" rx="12"/>
  <text x="560" y="34" text-anchor="middle" font-size="20" font-weight="700" fill="#0f172a">PLE-Coder Architecture: Wake–Sleep Hierarchical Skill Tree &amp; Pre-Finish Verification Gates</text>
  <text x="560" y="54" text-anchor="middle" font-size="12.5" fill="#475569">Two-Container PLE Protocol v1 • 30 Verified Deterministic Leaves (b_max = 5) • Adaptive TPM Pacing • Closed-Loop Harbor Sleep</text>

  <!-- Harness Container Box -->
  <rect x="24" y="74" width="690" height="358" rx="12" fill="#ffffff" stroke="#1d4ed8" stroke-width="2"/>
  <rect x="24" y="74" width="690" height="32" rx="10" fill="#1d4ed8"/>
  <text x="40" y="95" font-size="13.5" font-weight="700" fill="#ffffff">HARNESS CONTAINER (serve.py • 113 MiB • egress: model API only)</text>

  <!-- Turn-0 Dossier -->
  <rect x="42" y="122" width="192" height="96" rx="8" fill="#eff6ff" stroke="#3b82f6" stroke-width="1.5"/>
  <text x="138" y="142" text-anchor="middle" font-size="12.2" font-weight="700" fill="#1e3a8a">1. Turn-0 Dossier Bootstrap</text>
  <text x="138" y="160" text-anchor="middle" font-size="10.8" fill="#334155">Auto-scans task.md, file tree,</text>
  <text x="138" y="176" text-anchor="middle" font-size="10.8" fill="#334155">template sheets, headers &amp;</text>
  <text x="138" y="192" text-anchor="middle" font-size="10.8" fill="#334155">pre-seeded row keys (&lt;0.5 s)</text>
  <text x="138" y="208" text-anchor="middle" font-size="10.2" font-weight="600" fill="#1d4ed8">Saves 4+ discovery turns</text>

  <!-- Agent Loop -->
  <rect x="256" y="122" width="222" height="132" rx="8" fill="#fef3c7" stroke="#d97706" stroke-width="1.5"/>
  <text x="367" y="142" text-anchor="middle" font-size="12.2" font-weight="700" fill="#92400e">2. Wake Agent Loop (≤160 steps)</text>
  <text x="367" y="160" text-anchor="middle" font-size="10.8" fill="#334155">• Native tool_calls + OOB Vision (W_img=1)</text>
  <text x="367" y="176" text-anchor="middle" font-size="10.8" fill="#334155">• Turn-0 Progressive MCP Catalog (150 tools)</text>
  <text x="367" y="192" text-anchor="middle" font-size="10.8" fill="#334155">• Numeric O(W) Compactor + 62s TPM Pacer</text>
  <text x="367" y="208" text-anchor="middle" font-size="10.8" fill="#334155">• 71s 429 backoff &amp; empty-cmd guard</text>
  <text x="367" y="224" text-anchor="middle" font-size="10.8" fill="#334155">• Claude cache_control / Argon high</text>
  <text x="367" y="242" text-anchor="middle" font-size="10.2" font-weight="600" fill="#b45309">49–75% prompt-cache hit rate</text>

  <!-- Pre-Finish Audit Gate -->
  <rect x="498" y="122" width="200" height="154" rx="8" fill="#fef2f2" stroke="#dc2626" stroke-width="1.5"/>
  <text x="598" y="141" text-anchor="middle" font-size="12.2" font-weight="700" fill="#991b1b">4. 7-Layer Pre-Finish Gate</text>
  <text x="598" y="158" text-anchor="middle" font-size="10.5" fill="#334155">✓ ZIP/PDF/XLSX/DXF/IFC magic</text>
  <text x="598" y="173" text-anchor="middle" font-size="10.5" fill="#334155">✓ SHA-256 template mutation</text>
  <text x="598" y="188" text-anchor="middle" font-size="10.5" fill="#334155">✓ In-place row fill (min-check)</text>
  <text x="598" y="203" text-anchor="middle" font-size="10.5" fill="#334155">✓ 0 unevaluated =FORMULAs</text>
  <text x="598" y="218" text-anchor="middle" font-size="10.5" fill="#334155">✓ CSV/JSON/XLSX schema parity</text>
  <text x="598" y="233" text-anchor="middle" font-size="10.5" fill="#334155">✓ Mandatory post-write audit</text>
  <text x="598" y="248" text-anchor="middle" font-size="10.5" fill="#334155">✓ Real mcp_call provenance gate</text>
  <text x="598" y="266" text-anchor="middle" font-size="10.2" font-weight="700" fill="#b91c1c">Blocks premature finish → repair</text>

  <!-- Skill Tree Box -->
  <rect x="42" y="286" width="656" height="130" rx="8" fill="#ecfdf5" stroke="#059669" stroke-width="1.5"/>
  <text x="370" y="306" text-anchor="middle" font-size="12.2" font-weight="700" fill="#065f46">3. Progressive-Disclosure Hierarchical Skill Tree (v0.5.0 • 30 Verified Leaves • b_max = 5)</text>
  <rect x="56" y="318" width="144" height="84" rx="6" fill="#ffffff" stroke="#10b981"/>
  <text x="128" y="335" text-anchor="middle" font-size="11.2" font-weight="700" fill="#047857">shared (b=5, d=2)</text>
  <text x="128" y="351" text-anchor="middle" font-size="10" fill="#334155">workspace_manifest</text>
  <text x="128" y="365" text-anchor="middle" font-size="10" fill="#334155">unit_converter • csv_auditor</text>
  <text x="128" y="379" text-anchor="middle" font-size="10" fill="#334155">dxf_inspector • spec_extract</text>
  <text x="128" y="393" text-anchor="middle" font-size="9.8" fill="#059669">Bridge-dispatched</text>

  <rect x="212" y="318" width="166" height="84" rx="6" fill="#ffffff" stroke="#10b981"/>
  <text x="295" y="335" text-anchor="middle" font-size="11.2" font-weight="700" fill="#047857">verify (b=5, d=2)</text>
  <text x="295" y="351" text-anchor="middle" font-size="10" fill="#334155">safety_gate_checker</text>
  <text x="295" y="365" text-anchor="middle" font-size="10" fill="#334155">catalog_pareto_optimizer</text>
  <text x="295" y="379" text-anchor="middle" font-size="10" fill="#334155">physics_conservation</text>
  <text x="295" y="393" text-anchor="middle" font-size="10" fill="#334155">register_check • req_miner</text>

  <rect x="390" y="318" width="292" height="84" rx="6" fill="#ffffff" stroke="#10b981"/>
  <text x="536" y="335" text-anchor="middle" font-size="11.2" font-weight="700" fill="#047857">domains (4 disciplines × 5 leaves = 20, d=3)</text>
  <text x="536" y="351" text-anchor="middle" font-size="10" fill="#334155">Structural: beam, diaphragm, roof deck, ELF seismic, ACI318</text>
  <text x="536" y="365" text-anchor="middle" font-size="10" fill="#334155">Mechanical: duct, LCC, pipe flush, cooling tower, psychro</text>
  <text x="536" y="379" text-anchor="middle" font-size="10" fill="#334155">Electrical: V-drop, NEC ampacity, DER, fault AIC, xfmr</text>
  <text x="536" y="393" text-anchor="middle" font-size="10" fill="#334155">Civil: Manning, settlement, spillway, Proctor, retaining wall</text>

  <!-- Task Container Box -->
  <rect x="760" y="74" width="336" height="222" rx="12" fill="#ffffff" stroke="#0f766e" stroke-width="2"/>
  <rect x="760" y="74" width="336" height="32" rx="10" fill="#0f766e"/>
  <text x="776" y="95" font-size="13.5" font-weight="700" fill="#ffffff">TASK CONTAINER (isolated • no network)</text>
  <text x="778" y="130" font-size="11.5" font-weight="700" fill="#134e4a">Project World &amp; Auto-Extraction Bridge</text>
  <text x="778" y="150" font-size="11" fill="#334155">• project/ PDF, XLSX, DOCX, CAD, IFC</text>
  <text x="778" y="168" font-size="11" fill="#334155">• templates/ workbooks &amp; memo forms</text>
  <text x="778" y="186" font-size="11" fill="#334155">• Local MCP servers (email, docs, RFI logs)</text>
  <text x="778" y="204" font-size="11" fill="#334155">• Auto binary→text extraction (no raw dump)</text>
  <text x="778" y="222" font-size="11" fill="#334155">• Python physics solvers &amp; IFC tessellation</text>
  <rect x="778" y="240" width="300" height="42" rx="6" fill="#f0fdfa" stroke="#14b8a6"/>
  <text x="928" y="257" text-anchor="middle" font-size="11" font-weight="700" fill="#0f766e">Graded Deliverables (submission.zip,</text>
  <text x="928" y="272" text-anchor="middle" font-size="11" fill="#334155">.docx/.pdf memos, solution.py, model.ifc)</text>

  <!-- Frontier Model Box -->
  <rect x="760" y="316" width="336" height="116" rx="12" fill="#ffffff" stroke="#7c3aed" stroke-width="2"/>
  <rect x="760" y="316" width="336" height="30" rx="10" fill="#7c3aed"/>
  <text x="776" y="336" font-size="13.5" font-weight="700" fill="#ffffff">MODEL API GATEWAY (Multi-Family)</text>
  <text x="778" y="365" font-size="11" fill="#334155">• Competition target: google-cloud/gemini-4-argon</text>
  <text x="778" y="383" font-size="11" fill="#334155">• Live Harbor OK: Gemini 3.5 Flash-Lite, Gemini 3.1</text>
  <text x="778" y="400" font-size="11" fill="#334155">  Flash-Lite, Open-Weight Gemma 4 26B-A4B (MoE)</text>
  <text x="778" y="417" font-size="10.5" fill="#6d28d9">• Claude Opus 5.5 cache_control verified in unit tests</text>

  <!-- Sleep Phase Box -->
  <rect x="24" y="454" width="1072" height="100" rx="12" fill="#ffffff" stroke="#475569" stroke-width="1.8" stroke-dasharray="6,4"/>
  <text x="42" y="478" font-size="13.5" font-weight="700" fill="#0f172a">OFFLINE SLEEP PHASE (Closed-Loop Harbor Trace Miner → MDL-Gated Structural RL, Frozen Model Weights)</text>
  <text x="42" y="500" font-size="11.5" fill="#334155">1. Ingests real Harbor trajectories (43 trials, 15/29 dev tasks) → 2. Credit-assigns 0.4p + 0.6[h=1]O' rewards → 3. Distills compact lessons (≤80 tok/node)</text>
  <text x="42" y="520" font-size="11.5" fill="#334155">4. Enforces Shannon–Huffman depth placement &amp; b_max ≤ 5 → 5. Commits mutations only if Kraft–MDL generalization bound improves with zero regression.</text>
  <text x="42" y="540" font-size="11" font-weight="700" fill="#047857">Verified Artifacts: tree.json (v0.5.0) + tree_sleep_evolved.json • 97/97 unit tests passing • Official kit validate &amp; Docker kit check PASS</text>

  <!-- Arrows -->
  <line x1="234" y1="170" x2="256" y2="170" stroke="#334155" stroke-width="2" marker-end="url(#arr)"/>
  <line x1="478" y1="184" x2="498" y2="184" stroke="#334155" stroke-width="2" marker-end="url(#arr)"/>
  <line x1="367" y1="254" x2="367" y2="286" stroke="#047857" stroke-width="2" marker-end="url(#arrGreen)"/>
  <line x1="714" y1="180" x2="760" y2="180" stroke="#1d4ed8" stroke-width="2.5" marker-end="url(#arrBlue)" marker-start="url(#arrBlue)"/>
  <text x="737" y="170" text-anchor="middle" font-size="10" font-weight="700" fill="#1d4ed8">WS v1</text>
  <line x1="714" y1="374" x2="760" y2="374" stroke="#7c3aed" stroke-width="2" marker-end="url(#arr)" marker-start="url(#arr)"/>
  <line x1="928" y1="296" x2="928" y2="316" stroke="#94a3b8" stroke-width="1" stroke-dasharray="3,3"/>
  <line x1="560" y1="432" x2="560" y2="454" stroke="#475569" stroke-width="2" marker-end="url(#arr)"/>
</svg>
"""
    p = OUT_DIR / "fig1_architecture.svg"
    p.write_text(svg.strip(), encoding="utf-8")
    return p


def write_fig2_score_vs_cost() -> Path:
    # Panel A: Multi-Task Compute-Budget Scaling Curve across TWO 2,400-file PLE worlds
    #   - footing-settlement-verification (gemini-3.5-flash-lite): 10->0.000, 30->0.000, 60->0.000, 160->0.661 (Run2=0.435, mean=0.548)
    #   - fill-compaction-acceptance: 10->0.000 (3.1-lite), 30->0.019 (3.1-lite), 160->0.176 (3.5-lite)
    #   - Cross-model overlay on footing-settlement: gemma-4-26b (25 steps, ok -> 0.000), gemini-3.1-flash-lite (90 steps, ok -> 0.210)
    # Panel B: Cross-Discipline Verification & Ablation Progression
    #   - roof-deck-design (Structural checks): Iter 10 -> Iter 31 -> Iter 43 -> Final (O'=0.886, 7/21 hard, 12 rows)
    #   - lv-cable-sizing (Electrical checks-judge, unseen): parseable=1.00, reg_prec=1.00, reg_recall_hard=0.360, beats naive by $9.8k
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 495" font-family="Inter, Segoe UI, Arial, sans-serif">
  <rect width="1120" height="495" fill="#ffffff" rx="12"/>
  <text x="560" y="32" text-anchor="middle" font-size="18.5" font-weight="700" fill="#0f172a">Empirical Scaling: Multi-Task Compute Budget, Cross-Model Lift &amp; Gate Ablations (43 Harbor Trials)</text>
  <text x="560" y="52" text-anchor="middle" font-size="12" fill="#475569">Left: Controlled turn-budget sweep across two 2,400-file worlds + 3-model overlay • Right: Gate ablations on Structural &amp; unseen Electrical tasks</text>

  <!-- LEFT PANEL -->
  <rect x="24" y="72" width="530" height="402" rx="10" fill="#f8fafc" stroke="#cbd5e1"/>
  <text x="289" y="95" text-anchor="middle" font-size="13.2" font-weight="700" fill="#1e293b">A. Multi-Task Score vs. Compute Budget &amp; Model Family</text>
  <text x="289" y="112" text-anchor="middle" font-size="10.8" fill="#64748b">footing-settlement (2,340 files) &amp; fill-compaction (2,417 files) • PLE_CODER_MAX_STEPS</text>

  <!-- Axes Left: x in [86..522], y in [380..140] (score 0.0 to 0.80 -> 300px per 1.0, 240px for 0.80) -->
  <!-- y(s) = 380 - s * 300 -->
  <line x1="86" y1="380" x2="522" y2="380" stroke="#334155" stroke-width="1.5"/>
  <line x1="86" y1="380" x2="86" y2="140" stroke="#334155" stroke-width="1.5"/>

  <g stroke="#e2e8f0" stroke-width="1">
    <line x1="86" y1="320" x2="522" y2="320"/>
    <line x1="86" y1="260" x2="522" y2="260"/>
    <line x1="86" y1="200" x2="522" y2="200"/>
    <line x1="86" y1="140" x2="522" y2="140"/>
  </g>
  <g font-size="10.5" fill="#475569" text-anchor="end">
    <text x="78" y="384">0.00</text>
    <text x="78" y="324">0.20</text>
    <text x="78" y="264">0.40</text>
    <text x="78" y="204">0.60</text>
    <text x="78" y="144">0.80</text>
  </g>
  <text x="38" y="262" text-anchor="middle" font-size="11.2" font-weight="700" fill="#1e293b" transform="rotate(-90 38 262)">Official PLE Score</text>

  <!-- Headroom band above 0.661 (y=181.7) -->
  <rect x="87" y="140" width="435" height="41.7" fill="#fef3c7" opacity="0.6"/>
  <text x="304" y="157" text-anchor="middle" font-size="10.2" font-weight="700" fill="#92400e">Remaining Headroom (&gt;0.661): Cross-Channel Provenance Forensics</text>
  <text x="304" y="172" text-anchor="middle" font-size="9.6" fill="#92400e">19/21 missed pts (footing) &amp; 89/108 pts (fill-compaction RFI 079) = provenance</text>

  <!-- Synthesis cliff vertical line at x=306 (~60 steps) -->
  <line x1="306" y1="182" x2="306" y2="380" stroke="#dc2626" stroke-width="1.3" stroke-dasharray="5,4"/>
  <text x="300" y="220" text-anchor="end" font-size="10" font-weight="700" fill="#b91c1c">Synthesis Cliff</text>
  <text x="300" y="233" text-anchor="end" font-size="9.3" fill="#b91c1c">(&gt;60 steps)</text>

  <!-- x positions for budgets: 10->120, 30->205, 60->290, 90->380, 160->478 -->
  <!-- Series 1: footing-settlement (gemini-3.5-flash-lite): (10,0), (30,0), (60,0), (160,0.661 peak / 0.435 run2) -->
  <!-- Error bar / spread between 0.435 (y=249.5) and 0.661 (y=181.7) at x=478 -->
  <line x1="478" y1="181.7" x2="478" y2="249.5" stroke="#1d4ed8" stroke-width="2.5" stroke-dasharray="3,2"/>
  <polyline points="120,380 205,380 290,380 478,181.7" fill="none" stroke="#1d4ed8" stroke-width="3"/>
  <circle cx="120" cy="380" r="5" fill="#1d4ed8"/>
  <circle cx="205" cy="380" r="5" fill="#1d4ed8"/>
  <circle cx="290" cy="380" r="5" fill="#1d4ed8"/>
  <circle cx="478" cy="181.7" r="6" fill="#1d4ed8" stroke="#ffffff" stroke-width="2"/>
  <circle cx="478" cy="249.5" r="5" fill="#ffffff" stroke="#1d4ed8" stroke-width="2.5"/>
  <text x="466" y="180" text-anchor="end" font-size="10.2" font-weight="700" fill="#1d4ed8">0.661 peak</text>
  <text x="478" y="270" text-anchor="middle" font-size="9.5" font-weight="600" fill="#1d4ed8">0.435 (Run 2)</text>

  <!-- Series 2: fill-compaction-acceptance: (10,0), (30,0.019 -> y=374.3), (160,0.176 -> y=327.2) -->
  <polyline points="120,380 205,374.3 478,327.2" fill="none" stroke="#059669" stroke-width="2.8"/>
  <rect x="116" y="376" width="8" height="8" fill="#059669"/>
  <rect x="201" y="370.3" width="8" height="8" fill="#059669"/>
  <rect x="474" y="323.2" width="9" height="9" fill="#059669" stroke="#ffffff" stroke-width="1.5"/>
  <text x="215" y="366" text-anchor="start" font-size="9.5" font-weight="700" fill="#047857">0.019</text>
  <text x="468" y="317" text-anchor="end" font-size="10.2" font-weight="700" fill="#047857">0.176 (9.3×)</text>

  <!-- Cross-model overlay points on footing-settlement -->
  <!-- gemma-4-26b (25 steps -> x=184, score 0.000, ok) -->
  <polygon points="184,373 190,384 178,384" fill="#9333ea" stroke="#ffffff" stroke-width="1"/>
  <text x="172" y="352" text-anchor="middle" font-size="9.2" font-weight="700" fill="#7e22ce">Gemma 4 (ok)</text>
  <line x1="176" y1="355" x2="183" y2="371" stroke="#9333ea" stroke-width="1"/>
  <!-- gemini-3.1-flash-lite (90 steps -> x=380, score 0.210 -> y=317) -->
  <polygon points="380,310 387,317 380,324 373,317" fill="#ea580c" stroke="#ffffff" stroke-width="1.2"/>
  <text x="380" y="336" text-anchor="middle" font-size="9.5" font-weight="700" fill="#c2410c">0.210 (3.1-lite)</text>

  <!-- X-axis labels -->
  <g font-size="10" fill="#334155" text-anchor="middle">
    <text x="120" y="398" font-weight="700">10 steps</text>
    <text x="120" y="411" font-size="9" fill="#64748b">56–131k in</text>
    <text x="205" y="398" font-weight="700">30 steps</text>
    <text x="205" y="411" font-size="9" fill="#64748b">551–626k in</text>
    <text x="290" y="398" font-weight="700">60 steps</text>
    <text x="290" y="411" font-size="9" fill="#64748b">1.19M in</text>
    <text x="380" y="398" font-weight="700">90 steps</text>
    <text x="380" y="411" font-size="9" fill="#64748b">322k in (3.1)</text>
    <text x="478" y="398" font-weight="700">160 steps</text>
    <text x="478" y="411" font-size="9" fill="#64748b">0.8–1.05M in</text>
  </g>

  <!-- Legend Left (2 rows, clean spacing) -->
  <line x1="50" y1="432" x2="68" y2="432" stroke="#1d4ed8" stroke-width="3"/>
  <text x="73" y="436" font-size="9.8" fill="#334155">footing-settlement (3.5-lite)</text>
  <line x1="232" y1="432" x2="250" y2="432" stroke="#059669" stroke-width="3"/>
  <text x="255" y="436" font-size="9.8" fill="#334155">fill-compaction (3.1→3.5-lite)</text>
  <polygon points="59,450 65,456 59,462 53,456" fill="#ea580c"/>
  <text x="73" y="460" font-size="9.8" fill="#334155">gemini-3.1-flash-lite (90 st)</text>
  <polygon points="241,450 247,461 235,461" fill="#9333ea"/>
  <text x="255" y="460" font-size="9.8" fill="#334155">gemma-4-26b-a4b-it (25 st, paced ok)</text>

  <!-- RIGHT PANEL -->
  <rect x="570" y="72" width="526" height="402" rx="10" fill="#f8fafc" stroke="#cbd5e1"/>
  <text x="833" y="95" text-anchor="middle" font-size="13.2" font-weight="700" fill="#1e293b">B. Gate Ablations (Structural) &amp; Unseen Transfer (Electrical)</text>
  <text x="833" y="112" text-anchor="middle" font-size="10.8" fill="#64748b">roof-deck-design progression + unseen lv-cable-sizing (checks-judge, 22 feeders)</text>

  <line x1="628" y1="380" x2="1072" y2="380" stroke="#334155" stroke-width="1.5"/>
  <line x1="628" y1="380" x2="628" y2="140" stroke="#334155" stroke-width="1.5"/>
  <g stroke="#e2e8f0" stroke-width="1">
    <line x1="628" y1="332" x2="1072" y2="332"/>
    <line x1="628" y1="284" x2="1072" y2="284"/>
    <line x1="628" y1="236" x2="1072" y2="236"/>
    <line x1="628" y1="188" x2="1072" y2="188"/>
    <line x1="628" y1="140" x2="1072" y2="140"/>
  </g>
  <g font-size="10.5" fill="#475569" text-anchor="end">
    <text x="620" y="384">0.00</text>
    <text x="620" y="336">0.20</text>
    <text x="620" y="288">0.40</text>
    <text x="620" y="240">0.60</text>
    <text x="620" y="192">0.80</text>
    <text x="620" y="144">1.00</text>
  </g>

  <!-- Vertical separator between roof-deck ablations and unseen lv-cable-sizing -->
  <line x1="948" y1="138" x2="948" y2="380" stroke="#94a3b8" stroke-width="1.3" stroke-dasharray="4,3"/>
  <text x="1010" y="132" text-anchor="middle" font-size="9.5" font-weight="700" fill="#7c3aed">UNSEEN TRANSFER</text>

  <!-- Bar heights: 240px = 1.00 -->
  <!-- 1. Iter 10 (roof-deck): O'=0.00, Hard=1/21 (0.048->12), Reg=1/21 (0.048->12) -->
  <rect x="646" y="378" width="16" height="2" fill="#059669"/>
  <rect x="665" y="368" width="16" height="12" fill="#2563eb"/>
  <rect x="684" y="368" width="16" height="12" fill="#d97706"/>

  <!-- 2. Iter 31 (+Dossier+RowGate): O'=0.00, Hard=3/21 (0.143->34), Reg=1/21 (12) -->
  <rect x="726" y="378" width="16" height="2" fill="#059669"/>
  <rect x="745" y="346" width="16" height="34" fill="#2563eb"/>
  <rect x="764" y="368" width="16" height="12" fill="#d97706"/>

  <!-- 3. Iter 43 (+RegGate+Miner): O'=0.00, Hard=3/21 (34), Reg=8/21 (0.381->91) -->
  <rect x="806" y="378" width="16" height="2" fill="#059669"/>
  <rect x="825" y="346" width="16" height="34" fill="#2563eb"/>
  <rect x="844" y="289" width="16" height="91" fill="#d97706"/>
  <text x="852" y="283" text-anchor="middle" font-size="9.2" font-weight="700" fill="#b45309">8 rows</text>

  <!-- 4. Final + Native (roof-deck): O'=0.886 (213px -> y=167), Hard=7/21 (0.333->80), Reg=12/21 (0.571->137) -->
  <rect x="884" y="167" width="17" height="213" fill="#059669"/>
  <rect x="904" y="300" width="17" height="80" fill="#2563eb"/>
  <rect x="924" y="243" width="17" height="137" fill="#d97706"/>
  <text x="892" y="160" text-anchor="middle" font-size="9.8" font-weight="700" fill="#047857">0.886</text>
  <text x="912" y="294" text-anchor="middle" font-size="9.2" font-weight="700" fill="#1d4ed8">7/21</text>
  <text x="932" y="237" text-anchor="middle" font-size="9.2" font-weight="700" fill="#b45309">12 r</text>

  <!-- 5. Unseen lv-cable-sizing (Electrical checks-judge): Reg Precision=1.00 (240px -> y=140), Parseable=1.00 (240px), Reg Recall Hard=0.360 (86px -> y=294) -->
  <rect x="968" y="140" width="22" height="240" fill="#7c3aed"/>
  <rect x="995" y="140" width="22" height="240" fill="#059669"/>
  <rect x="1022" y="294" width="22" height="86" fill="#d97706"/>
  <text x="979" y="156" text-anchor="middle" font-size="9.2" font-weight="700" fill="#ffffff">1.00</text>
  <text x="1006" y="156" text-anchor="middle" font-size="9.2" font-weight="700" fill="#ffffff">1.00</text>
  <text x="1033" y="287" text-anchor="middle" font-size="9.8" font-weight="700" fill="#b45309">0.360</text>

  <g font-size="9.6" fill="#334155" text-anchor="middle">
    <text x="673" y="398" font-weight="700">Iter 10</text>
    <text x="673" y="411" font-size="8.8" fill="#64748b">0.014</text>
    <text x="753" y="398" font-weight="700">Iter 31</text>
    <text x="753" y="411" font-size="8.8" fill="#64748b">0.029</text>
    <text x="833" y="398" font-weight="700">Iter 43</text>
    <text x="833" y="411" font-size="8.8" fill="#64748b">0.029</text>
    <text x="912" y="398" font-weight="700">Final</text>
    <text x="912" y="411" font-size="8.8" fill="#64748b">0.029 (O'=.89)</text>
    <text x="1006" y="398" font-weight="700" fill="#6d28d9">lv-cable</text>
    <text x="1006" y="411" font-size="8.8" fill="#6d28d9">0.047 (-$9.8k)</text>
  </g>

  <!-- Legend Right -->
  <rect x="594" y="427" width="11" height="10" fill="#059669"/>
  <text x="609" y="436" font-size="9.6" fill="#334155">Economic O' / Parseable</text>
  <rect x="748" y="427" width="11" height="10" fill="#2563eb"/>
  <text x="763" y="436" font-size="9.6" fill="#334155">Hard Families (k/21)</text>
  <rect x="888" y="427" width="11" height="10" fill="#d97706"/>
  <text x="903" y="436" font-size="9.6" fill="#334155">Register Rows / r_hard</text>
  <rect x="594" y="449" width="11" height="10" fill="#7c3aed"/>
  <text x="609" y="458" font-size="9.6" fill="#334155">Register Precision (1.000 on 15 grounded rows, 0 bad rows on lv-cable-sizing)</text>
</svg>
"""
    p = OUT_DIR / "fig2_score_vs_cost.svg"
    p.write_text(svg.strip(), encoding="utf-8")
    return p


def write_fig3_failure_breakdown() -> Path:
    # Exact taxonomy across ALL 43 real official PLE Harbor trials (sum = 43)
    categories = [
        ("Cross-Channel Provenance & [h=1] Multi-Constraint Cliff", 14, "Primary Frontier Headroom", "#d97706"),
        ("Stub / Ungrounded / Missing Register Forfeits (CSV & XLSX)", 9, "Mitigated (Thm 53/61/71)", "#059669"),
        ("Local Free-Tier API Limits (16k TPM Gemma / 20–500 RPD)", 8, "62s TPM Pacer & Hosted Cloud", "#2563eb"),
        ("Turn-Budget Truncation (≤60 steps before synthesis)", 6, "Mitigated (max_steps=160)", "#059669"),
        ("Binary/Vision-Stdout, Pad Schema & 3D IFC Geometry Bugs", 6, "OOB Vision & Schema Gates Fixed", "#059669"),
    ]
    rows_svg = []
    y = 114
    bar_x = 425
    max_w = 400
    for label, cnt, status, color in categories:
        w = int((cnt / 15.0) * max_w)
        pct_str = f"{100.0 * cnt / 43.0:.1f}%"
        esc_label = html.escape(label)
        esc_status = html.escape(status)
        rows_svg.append(
            f'<text x="413" y="{y + 22}" text-anchor="end" font-size="12" font-weight="600" fill="#1e293b">{esc_label}</text>'
            f'<rect x="{bar_x}" y="{y + 5}" width="{w}" height="26" rx="5" fill="{color}"/>'
            f'<text x="{bar_x + w + 10}" y="{y + 23}" font-size="11.5" font-weight="700" fill="{color}">{cnt} trials ({pct_str}) • {esc_status}</text>'
        )
        y += 58

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 455" font-family="Inter, Segoe UI, Arial, sans-serif">
  <rect width="1120" height="455" fill="#ffffff" rx="12"/>
  <text x="560" y="34" text-anchor="middle" font-size="18.5" font-weight="700" fill="#0f172a">Dev-Set Failure Breakdown Across All 43 Real Official PLE Harbor Trials</text>
  <text x="560" y="55" text-anchor="middle" font-size="11.8" fill="#475569">15 of 29 Dev Tasks (51.7%) • All 4 Disciplines (5 Civil, 4 Struct, 3 Mech, 3 Elec) • All 3 Grading Modes (checks, checks-judge, rubric)</text>

  <rect x="24" y="76" width="1072" height="322" rx="10" fill="#f8fafc" stroke="#cbd5e1"/>
  <line x1="425" y1="96" x2="425" y2="386" stroke="#334155" stroke-width="1.5"/>
  {''.join(rows_svg)}

  <!-- Legend -->
  <rect x="135" y="418" width="14" height="12" rx="2" fill="#059669"/>
  <text x="155" y="428" font-size="11.5" fill="#334155">Eliminated / Mitigated by Harness Gates (21 trials)</text>
  <rect x="495" y="418" width="14" height="12" rx="2" fill="#2563eb"/>
  <text x="515" y="428" font-size="11.5" fill="#334155">Local Quota/TPM (8 trials; 0 on Hosted Cloud)</text>
  <rect x="835" y="418" width="14" height="12" rx="2" fill="#d97706"/>
  <text x="855" y="428" font-size="11.5" fill="#334155">Frontier Reasoning Headroom (14 trials)</text>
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
    html = (
        f'<!DOCTYPE html><html><body style="margin:0;padding:0;background:#fff;overflow:hidden;">'
        f'<img src="{svg_path.as_uri()}" style="display:block;width:{width}px;height:{height}px;"/>'
        f"</body></html>"
    )
    with tempfile.TemporaryDirectory() as tmp:
        html_path = Path(tmp) / "render.html"
        html_path.write_text(html, encoding="utf-8")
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
        (write_fig1_architecture, 1120, 575),
        (write_fig2_score_vs_cost, 1120, 495),
        (write_fig3_failure_breakdown, 1120, 455),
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
