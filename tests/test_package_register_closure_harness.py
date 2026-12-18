import asyncio
import csv
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from ple_coder.harness.agent import (
    _audit_archive_and_templates_via_bridge,
    _extract_expected_zip_members,
)
from ple_coder.protocol import LocalWorkspaceBridge


class TestPackageRegisterClosureHarness(unittest.TestCase):
    def test_extract_expected_zip_members_and_root_flag(self) -> None:
        prompt = """
        # Structural Package
        Input templates are in `templates/deck_design_TEMPLATE.xlsx`.
        ## Deliverable
        Write one file, `output/submission.zip`, containing at its root:
        - `deck_design.xlsx` — design tables
        - `constraint_register.csv` — all governing requirements
        - `calculations.pdf` — full calculation package
        - `design_basis.md` — governing design basis
        - `CT_SCHEDULE_P.dxf` — parameterized per plant
        """
        members, req_root = _extract_expected_zip_members(prompt)
        self.assertTrue(req_root)
        self.assertIn("deck_design.xlsx", members)
        self.assertIn("constraint_register.csv", members)
        self.assertIn("calculations.pdf", members)
        self.assertIn("design_basis.md", members)
        self.assertNotIn("deck_design_TEMPLATE.xlsx", members)
        self.assertNotIn("CT_SCHEDULE_P.dxf", members)

    def test_missing_prompt_member_and_nested_zip_root_caught(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            out_dir = root / "output"
            out_dir.mkdir()
            zp = out_dir / "submission.zip"
            with zipfile.ZipFile(zp, "w") as zf:
                zf.writestr("nested/design_basis.md", "Comprehensive design basis document with all governing loads and equations.")
            bridge = LocalWorkspaceBridge(root)
            issues = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(zp)],
                    output_dirs=[str(out_dir)],
                    expected_zip_members=["design_basis.md", "calculations.pdf"],
                    require_zip_root=True,
                )
            )
            joined = "\n".join(issues)
            self.assertIn("zip root layout violated", joined)
            self.assertIn("missing prompt-required deliverable calculations.pdf", joined)

    def test_superseded_quarantine_and_dynamic_register_breadth(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            pdir = root / "project"
            pdir.mkdir()
            for idx in range(1, 6):
                (pdir / f"doc_0{idx}_criteria.md").write_text(
                    f"# Governing Document {idx}\nShall satisfy load criteria {idx}.\n",
                    encoding="utf-8",
                )
            (pdir / "doc_01_criteria_rev0.md").write_text(
                "STATUS: SUPERSEDED\nOld superseded criteria.\n",
                encoding="utf-8",
            )
            (pdir / "doc_01_criteria_rev1.md").write_text(
                "# Current Rev 1\nGoverning criteria.\n",
                encoding="utf-8",
            )
            out_dir = root / "output"
            out_dir.mkdir()
            zp = out_dir / "submission.zip"

            # 1) Small 9-row register citing only 1 doc + 1 superseded doc -> catches BOTH issues
            buf = io.StringIO()
            w = csv.writer(buf)
            w.writerow(["id", "document", "clause", "requirement", "value"])
            w.writerow(["R01", "doc_01_criteria_rev0.md", "1.1", "Old load limit", "40 psf"])
            for i in range(2, 10):
                w.writerow([f"R0{i}", "doc_01_criteria.md", f"1.{i}", f"Requirement {i}", f"{10*i} psf"])
            with zipfile.ZipFile(zp, "w") as zf:
                zf.writestr("constraint_register.csv", buf.getvalue())

            bridge = LocalWorkspaceBridge(root)
            issues = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(zp)],
                    output_dirs=[str(out_dir)],
                    allow_soft_register_breadth=True,
                )
            )
            joined = "\n".join(issues)
            self.assertIn("superseded-document authority citation", joined)
            self.assertIn("register breadth warning (Theorem 101)", joined)

            # 2) Budget-gated: allow_soft_register_breadth=False suppresses breadth warning (0 timeout risk)
            issues_reserve = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(zp)],
                    output_dirs=[str(out_dir)],
                    allow_soft_register_breadth=False,
                )
            )
            self.assertFalse(any("register breadth warning" in x for x in issues_reserve))
            self.assertTrue(any("superseded-document authority citation" in x for x in issues_reserve))

            # 3) Clean 20-row register across 5 governing docs with 0 superseded citations -> ZERO register issues
            buf2 = io.StringIO()
            w2 = csv.writer(buf2)
            w2.writerow(["id", "document", "clause", "requirement", "value"])
            for i in range(1, 21):
                d_idx = ((i - 1) % 5) + 1
                w2.writerow([f"R{i:02d}", f"doc_0{d_idx}_criteria.md", f"{d_idx}.{i}", f"Requirement {i}", f"{10*i} psf"])
            with zipfile.ZipFile(zp, "w") as zf:
                zf.writestr("constraint_register.csv", buf2.getvalue())

            issues_clean = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(zp)],
                    output_dirs=[str(out_dir)],
                    allow_soft_register_breadth=True,
                )
            )
            self.assertFalse(any("superseded-document" in x or "register breadth" in x for x in issues_clean))

    def test_multimode_demand_capacity_and_bom_arithmetic_audit(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            out_dir = root / "output"
            out_dir.mkdir()
            zp = out_dir / "submission.zip"

            calc_csv = (
                "zone_id,shear_demand_plf,shear_capacity_plf,gravity_demand_psf,gravity_capacity_psf,uplift_demand_psf,uplift_capacity_psf\n"
                "Z1,320,400,50,65,45,60\n"
                "Z2,480,410,50,65,72,55\n"
            )
            bom_csv = (
                "line_item,description,quantity,unit_price,extended_price\n"
                "BOX-1,4in Square Box,10,12.50,125.00\n"
                "DEV-2,Duplex Receptacle,8,15.00,150.00\n"
            )
            with zipfile.ZipFile(zp, "w") as zf:
                zf.writestr("calc_summary.csv", calc_csv)
                zf.writestr("bom.csv", bom_csv)

            bridge = LocalWorkspaceBridge(root)
            issues = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(zp)],
                    output_dirs=[str(out_dir)],
                )
            )
            joined = "\n".join(issues)
            self.assertIn("shear_demand_plf=480>shear_capacity_plf=410", joined)
            self.assertIn("uplift_demand_psf=72>uplift_capacity_psf=55", joined)
            self.assertIn("line-item arithmetic mismatch", joined)
            self.assertIn("8*15=120.00!=150.00", joined)


if __name__ == "__main__":
    unittest.main()
