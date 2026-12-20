"""Integration tests for Theorems 110-112 (SKU Grounding, Version-Lattice & Prose Quarantine, Row Floors)."""

from __future__ import annotations

import asyncio
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

import openpyxl

from ple_coder.harness.agent import _audit_archive_and_templates_via_bridge
from ple_coder.harness.authority_and_catalog import (
    detect_prose_quarantined_files,
    detect_version_dominated_files,
    extract_prompt_workbook_row_floors,
    find_nearest_catalog_skus,
)
from ple_coder.leaves.shared.project_requirements_miner import run as run_miner
from ple_coder.protocol import LocalWorkspaceBridge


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


class TestTheorems110To112Harness(unittest.TestCase):
    def test_theorem_111_version_lattice_and_prose_quarantine(self) -> None:
        files = [
            "water/UFC_3-230-13_Industrial_Water_Treatment_2023.pdf",
            "water/UFM_3-230-13_Industrial_Water_Treatment_2026.pdf",
            "drawings/M-401_ROOF_MECHANICAL_PLAN_RevB.dxf",
            "drawings/M-401_ROOF_MECHANICAL_PLAN_RevC.dxf",
            "climate/weather_2023.csv",
            "climate/weather_2024.csv",
            "specs/23_25_00_HVAC_Water_Treatment_excerpt.docx",
            "specs/23_65_00_Cooling_Towers_ProjectSpec.docx",
            "standards/UFC_3-400-02_Engineering_Weather_Data_2018.pdf",
        ]
        dom = detect_version_dominated_files(files)
        self.assertIn("water/UFC_3-230-13_Industrial_Water_Treatment_2023.pdf", dom)
        self.assertNotIn("water/UFM_3-230-13_Industrial_Water_Treatment_2026.pdf", dom)
        self.assertIn("drawings/M-401_ROOF_MECHANICAL_PLAN_RevB.dxf", dom)
        self.assertNotIn("drawings/M-401_ROOF_MECHANICAL_PLAN_RevC.dxf", dom)
        # CSV time-series must NEVER be falsely quarantined!
        self.assertNotIn("climate/weather_2023.csv", dom)

        dc02_text = (
            "UFC 3-230-13 Industrial Water Treatment (2023) is superseded by UFM 3-230-13. "
            "Retained in the project library for reference only. Do not cite it as authority.\n"
            "UFC 3-400-02, Engineering Weather Data (2018, Change 2)\n"
            "CANCELLED. The copy in the project library is the cancelled edition.\n"
            "Specification 23 25 00 excerpt is retained for reference only and not adopted.\n"
        )
        pq = detect_prose_quarantined_files([("specs/DC-02_Criteria.md", dc02_text)], files)
        self.assertIn("water/UFC_3-230-13_Industrial_Water_Treatment_2023.pdf", pq)
        self.assertIn("standards/UFC_3-400-02_Engineering_Weather_Data_2018.pdf", pq)
        self.assertIn("specs/23_25_00_HVAC_Water_Treatment_excerpt.docx", pq)
        # Replacement governing document UFM 3-230-13 and 23_65_00 must NEVER be quarantined!
        self.assertNotIn("water/UFM_3-230-13_Industrial_Water_Treatment_2026.pdf", pq)
        self.assertNotIn("specs/23_65_00_Cooling_Towers_ProjectSpec.docx", pq)

    def test_theorem_110_and_111_and_112_end_to_end_audit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "vendor_data").mkdir()
            (root / "water").mkdir()
            (root / "specs").mkdir()
            (root / "output").mkdir()

            # Real vendor catalog with valid SKUs (CTX-C-1200, CTX-C-1500, CTX-C-1800)
            (root / "vendor_data" / "tower_catalog.csv").write_text(
                "model,tons,gpm,hp\n"
                "CTX-C-1200,450,1350,40\n"
                "CTX-C-1500,560,1680,50\n"
                "CTX-C-1800,670,2010,60\n",
                encoding="utf-8",
            )
            # Edition dominance pair + prose-declared reference-only excerpt
            (root / "water" / "UFC_3-230-13_Industrial_Water_Treatment_2023.md").write_text(
                "Clause 3.1: Maximum cycles of concentration shall not exceed 4.0.\n",
                encoding="utf-8",
            )
            (root / "water" / "UFM_3-230-13_Industrial_Water_Treatment_2026.md").write_text(
                "Clause 4.2: Maximum cycles of concentration shall not exceed 5.5.\n",
                encoding="utf-8",
            )
            (root / "specs" / "23_25_00_HVAC_Water_Treatment_excerpt.md").write_text(
                "Section 23 25 00: Blowdown conductivity shall not exceed 2500 uS/cm.\n",
                encoding="utf-8",
            )
            (root / "specs" / "DC-02_Criteria.md").write_text(
                "Governing Criteria DC-02: Design wet-bulb temperature shall be 76.5 deg F.\n"
                "UFC 3-230-13 (2023) is superseded by UFM 3-230-13. Retained for reference only. Do not cite it as authority.\n"
                "Specification 23 25 00 excerpt is retained for reference only.\n",
                encoding="utf-8",
            )

            # Verify stratified miner skips BOTH 2023 edition and 23_25_00 excerpt!
            mined = run_miner({"root_dir": str(root), "max_requirements": 40})
            self.assertIn("water/UFC_3-230-13_Industrial_Water_Treatment_2023.md", mined["superseded_files_skipped"])
            self.assertIn("specs/23_25_00_HVAC_Water_Treatment_excerpt.md", mined["superseded_files_skipped"])
            self.assertFalse(any("2023" in r["source"] or "23_25_00" in r["source"] for r in mined["requirements"]))

            # Build deliverable zip with:
            #  1) Hallucinated SKU 'CTX-1350' in CT_CALC_ANNEX.xlsx (only 5 data rows vs prompt floor 40!)
            #  2) Register citing quarantined 2023 edition & reference-only 23_25_00 excerpt
            calc_bytes = _make_xlsx_bytes(
                {
                    "Design": [["plant", "model", "gpm"], ["ANNEX", "CTX-1350", 1600]],
                    "OffDesign": [["bin", "hours", "kw"]] + [[i, 100, 35.0] for i in range(1, 6)],
                }
            )
            reg_csv = "\n".join(
                [
                    "id,document,clause,requirement,value",
                    "R01,UFM_3-230-13_Industrial_Water_Treatment_2026.md,4.2,Max cycles,5.5",
                    "R02,UFC_3-230-13_Industrial_Water_Treatment_2023.md,3.1,Old cycles,4.0",
                    "R03,23_25_00_HVAC_Water_Treatment_excerpt.md,23 25 00,Blowdown,2500",
                    "R04,DC-02_Criteria.md,1.1,Wet bulb,76.5 F",
                    "R05,DC-02_Criteria.md,1.2,Redundancy,N+1",
                    "R06,DC-02_Criteria.md,1.3,Flow,1600 gpm",
                    "R07,DC-02_Criteria.md,1.4,Approach,7.0 F",
                    "R08,DC-02_Criteria.md,1.5,Range,10.0 F",
                ]
            )
            zpath = root / "output" / "submission.zip"
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr("CT_CALC_ANNEX.xlsx", calc_bytes)
                zf.writestr("constraint_register.csv", reg_csv)

            prompt = (
                "## Deliverable\n"
                "Produce `output/submission.zip` containing `CT_CALC_ANNEX.xlsx` "
                "(off-design scenario table with **at least 40 rows**) and `constraint_register.csv`."
            )
            row_floor = extract_prompt_workbook_row_floors(prompt)
            self.assertEqual(row_floor, 40)

            bridge = LocalWorkspaceBridge(workdir=root)
            issues = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(zpath)],
                    output_dirs=[str(root / "output")],
                    min_xlsx_rows=row_floor,
                )
            )
            joined = "\n".join(issues)
            # Theorem 110: catches hallucinated 'CTX-1350' AND suggests valid CTX-C-1500/1200/1800
            self.assertIn("ungrounded catalogue SKU/model 'CTX-1350'", joined)
            self.assertIn("CTX-C-", joined)
            # Theorem 111: catches BOTH 2023 older edition AND prose-quarantined 23_25_00 excerpt
            self.assertIn("superseded-document authority citation", joined)
            # Theorem 112: catches under-populated 5-row workbook vs prompt's 40-row floor
            self.assertIn("under-populated workbook", joined)
            self.assertIn("at least 40 rows", joined)

            # Verify fuzzy helper directly
            near = find_nearest_catalog_skus("CTX-1350", ["CTX-C-1200", "CTX-C-1500", "CTX-C-1800"])
            self.assertTrue(len(near) >= 1 and near[0].startswith("CTX-C-"))


if __name__ == "__main__":
    unittest.main()
