"""Out-of-Distribution (OOD) Generalization Tests across 4 Unseen Engineering Domains (Theorems 113-115)."""

from __future__ import annotations

import asyncio
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

import openpyxl

from ple_coder.harness.agent import _audit_archive_and_templates_via_bridge
from ple_coder.harness.authority_and_catalog import detect_prose_quarantined_files
from ple_coder.harness.generalized_schema import (
    audit_docx_template_preservation,
    audit_dxf_schedule_placeholders,
    detect_cross_doc_unit_contradictions,
    extract_docx_structured_text,
    extract_prompt_required_memo_recipients,
    extract_prompt_required_xlsx_sheets,
)
from ple_coder.harness.provenance_graph import scan_workspace_provenance_via_bridge
from ple_coder.protocol import LocalWorkspaceBridge


def _make_minimal_docx_bytes(paragraphs: list[str], table_rows: list[list[str]] | None = None) -> bytes:
    """Create a valid minimal OOXML .docx containing body paragraphs and an optional <w:tbl>."""
    p_xml = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs)
    tbl_xml = ""
    if table_rows:
        rows_s = []
        for row in table_rows:
            cells_s = "".join(f"<w:tc><w:p><w:r><w:t>{c}</w:t></w:r></w:p></w:tc>" for c in row)
            rows_s.append(f"<w:tr>{cells_s}</w:tr>")
        tbl_xml = f"<w:tbl>{''.join(rows_s)}</w:tbl>"
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{p_xml}{tbl_xml}</w:body></w:document>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("word/document.xml", doc_xml)
    return buf.getvalue()


def _make_xlsx_bytes(sheets: dict[str, list[list[object]]]) -> bytes:
    wb = openpyxl.Workbook()
    first = True
    for sname, rows in sheets.items():
        ws = wb.active if first else wb.create_sheet(sname)
        ws.title = sname
        first = False
        for r in rows:
            ws.append(r)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


class TestOODGeneralizationTheorems113To115(unittest.TestCase):
    def test_theorem_113_ood_cross_domain_and_cross_unit_contradictions(self) -> None:
        # 4 completely unseen OOD engineering domains (none in static 8-param whitelist!):
        # 1) Substation Transformer MVA, 2) Geothermal EGS Reservoir Temp (C vs F cross-unit!),
        # 3) Hospital Cleanroom Acoustic dBA, 4) Bridge Concrete Compressive Strength (psi vs MPa cross-unit!)
        docs = [
            (
                "substation/one_line_notes.md",
                "Substation Transformer Rating: 25 MVA continuous.\n"
                "Bridge Concrete Strength = 5000 psi at 28 days.\n",
            ),
            (
                "substation/utility_letter.md",
                "Utility Interconnect Memo: Substation Transformer Rating: 32 MVA required.\n"
                "Bridge Concrete Strength = 28 MPa minimum.\n",  # 28 MPa = 4061 psi != 5000 psi!
            ),
            (
                "geothermal/reservoir_model.md",
                "Injection Reservoir Temperature: 215 °C bottomhole.\n"
                "Cleanroom Acoustic Pressure: 45 dBA nighttime.\n",
            ),
            (
                "geothermal/wellhead_spec.md",
                "Wellhead Basis: Injection Reservoir Temperature: 356 °F bottomhole.\n"  # 356 F = 180 C != 215 C!
                "Cleanroom Acoustic Pressure: 58 dBA nighttime.\n",
            ),
        ]
        contradictions = detect_cross_doc_unit_contradictions(docs, max_results=8)
        by_param = {c["param"]: c for c in contradictions}
        self.assertTrue(any("transformer_rating" in k and "apparent_va" in k for k in by_param), by_param)
        self.assertTrue(any("concrete_strength" in k and "pressure_pa" in k for k in by_param), by_param)
        self.assertTrue(any("reservoir_temperature" in k and "temp_c" in k for k in by_param), by_param)
        self.assertTrue(any("acoustic_pressure" in k and "sound_db" in k for k in by_param), by_param)

        # Cross-unit EQUIVALENT values (5000 psi == 34.47 MPa) must NOT trigger a false-positive contradiction!
        equiv_docs = [
            ("a.md", "Concrete Compressive Strength: 5000 psi."),
            ("b.md", "Concrete Compressive Strength: 34.5 MPa."),
        ]
        self.assertEqual(detect_cross_doc_unit_contradictions(equiv_docs), [])

        # Also verify end-to-end inside scan_workspace_provenance_via_bridge!
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "spec_a.md").write_text("Pipe Burst Pressure: 180 psig for header SUB-101.\n", encoding="utf-8")
            (root / "spec_b.md").write_text("Addendum for SUB-101: Pipe Burst Pressure: 140 psig.\n", encoding="utf-8")
            bridge = LocalWorkspaceBridge(workdir=root)
            ws = asyncio.run(scan_workspace_provenance_via_bridge(bridge, str(root), ["SUB-101"]))
            nconfs = ws.get("numeric_contradictions") or []
            self.assertTrue(any("burst_pressure" in c["param"] for c in nconfs), nconfs)

    def test_theorem_114_schema_induced_sheets_dxf_nulls_and_docx_memo_template(self) -> None:
        prompt = (
            "## Deliverable\n"
            "Write `output/submission.zip` with `calc.xlsx` (including the `LifeCycleCost` sheet and sheet named `EnergyRollup`).\n"
            "Also write memo from Rahul Nimkar, to Adrian Vance, copied to Rachel Marlbeck. Save as `Memo.docx`."
        )
        sheets = extract_prompt_required_xlsx_sheets(prompt)
        self.assertIn("LifeCycleCost", sheets)
        self.assertIn("EnergyRollup", sheets)
        recips = extract_prompt_required_memo_recipients(prompt)
        self.assertEqual(recips.get("from"), "Rahul Nimkar")
        self.assertEqual(recips.get("to"), "Adrian Vance")
        self.assertEqual(recips.get("cc"), "Rachel Marlbeck")

        # DXF schedule placeholder detection
        dxf_hits = audit_dxf_schedule_placeholders("PLANT GPMTOTAL = None\nCELL_MODEL: CTX-C-1500\nFAN_HP: TBD")
        self.assertIn("GPMTOTAL = None", dxf_hits)
        self.assertIn("FAN_HP: TBD", dxf_hits)

        # DOCX template section & CC recipient preservation
        tpl = _make_minimal_docx_bytes(
            ["1. Documents Reviewed", "2. Design Basis", "3. Findings and Calculations", "4. Disposition"]
        )
        bad_out = _make_minimal_docx_bytes(
            ["FROM: Rahul Nimkar", "TO: Adrian Vance", "1. Documents Reviewed", "Summary of findings."]
        )
        docx_issues = audit_docx_template_preservation(tpl, bad_out, required_recipients=recips)
        joined_d = "\n".join(docx_issues)
        self.assertIn("Rachel Marlbeck", joined_d)
        self.assertIn("dropped template section heading", joined_d)

    def test_theorem_115_table_aware_docx_quarantine_and_precision_register_gate(self) -> None:
        # Table-aware DOCX extraction preserves column adjacency (<w:tr> joined by ' | ')
        dc02_bytes = _make_minimal_docx_bytes(
            ["Design Criteria Memorandum DC-02"],
            table_rows=[
                ["Document", "Title", "Governance Status"],
                ["23 25 00", "HVAC Water Treatment excerpt", "Retained for reference only; do not cite as authority"],
                ["23 65 00", "Cooling Towers Project Spec", "Governing project specification"],
            ],
        )
        txt = extract_docx_structured_text(dc02_bytes)
        self.assertIn("23 25 00 | HVAC Water Treatment excerpt | Retained for reference only", txt)
        pq = detect_prose_quarantined_files(
            [("specs/DC-02.docx", txt)],
            ["specs/23_25_00_HVAC_Water_Treatment_excerpt.docx", "specs/23_65_00_Cooling_Towers_ProjectSpec.docx"],
        )
        self.assertIn("specs/23_25_00_HVAC_Water_Treatment_excerpt.docx", pq)
        self.assertNotIn("specs/23_65_00_Cooling_Towers_ProjectSpec.docx", pq)

        # End-to-end audit catches: missing prompt-named sheet, DXF None field, task.md citation, placeholder clauses
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "specs").mkdir()
            (root / "output").mkdir()
            (root / "specs" / "DC-02_Criteria.docx").write_bytes(dc02_bytes)
            (root / "specs" / "23_25_00_HVAC_Water_Treatment_excerpt.docx").write_bytes(
                _make_minimal_docx_bytes(["Section 23 25 00 excerpt"])
            )
            (root / "specs" / "23_65_00_Cooling_Towers_ProjectSpec.docx").write_bytes(
                _make_minimal_docx_bytes(["Section 23 65 00 governing spec"])
            )

            calc_x = _make_xlsx_bytes({"DesignPoint": [["plant", "gpm"], ["ANNEX", 1500]]})
            dxf_min = (
                "0\nSECTION\n2\nHEADER\n0\nENDSEC\n0\nSECTION\n2\nENTITIES\n"
                "0\nTEXT\n8\n0\n10\n0\n20\n0\n40\n1\n1\nPLANT GPMTOTAL = None\n"
                "0\nENDSEC\n0\nEOF\n"
            )
            reg_csv = "\n".join(
                [
                    "id,document,clause,requirement,value",
                    "R01,23_65_00_Cooling_Towers_ProjectSpec.docx,1.1,Req 1,100",
                    "R02,23_65_00_Cooling_Towers_ProjectSpec.docx,1.2,Req 2,200",
                    "R03,23_65_00_Cooling_Towers_ProjectSpec.docx,N/A,Filler 1,0",
                    "R04,23_65_00_Cooling_Towers_ProjectSpec.docx,TBD,Filler 2,0",
                    "R05,23_65_00_Cooling_Towers_ProjectSpec.docx,General,Filler 3,0",
                    "R06,task.md,1.0,Brief citation,1",
                    "R07,23_25_00_HVAC_Water_Treatment_excerpt.docx,2.1,Reference only,50",
                    "R08,23_65_00_Cooling_Towers_ProjectSpec.docx,1.8,Req 8,800",
                ]
            )
            zpath = root / "output" / "submission.zip"
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr("calc.xlsx", calc_x)
                zf.writestr("sched.dxf", dxf_min)
                zf.writestr("constraint_register.csv", reg_csv)

            bridge = LocalWorkspaceBridge(workdir=root)
            issues = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(zpath)],
                    output_dirs=[str(root / "output")],
                    expected_xlsx_sheets=["LifeCycleCost"],
                )
            )
            joined = "\n".join(issues)
            self.assertIn("missing prompt-named workbook sheet(s)", joined)
            self.assertIn("LifeCycleCost", joined)
            self.assertIn("unfilled/null DXF schedule field(s)", joined)
            self.assertIn("GPMTOTAL = None", joined)
            self.assertIn("superseded-document authority citation", joined)
            self.assertIn("non-governing brief/template citation", joined)
            self.assertIn("register precision risk (Theorem 115)", joined)

            # Universal accidental output/ wrapper inside submission.zip must be rejected even without explicit 'zip root' text
            zbad = root / "output" / "wrapped.zip"
            with zipfile.ZipFile(zbad, "w") as zf:
                zf.writestr("output/calc.xlsx", calc_x)
                zf.writestr("output/constraint_register.csv", reg_csv)
            wrap_issues = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(zbad)],
                    output_dirs=[str(root / "output")],
                    require_zip_root=False,
                )
            )
            self.assertTrue(any("zip root layout violated" in i for i in wrap_issues), wrap_issues)


if __name__ == "__main__":
    unittest.main()
