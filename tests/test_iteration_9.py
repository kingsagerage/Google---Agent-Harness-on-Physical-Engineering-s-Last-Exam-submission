"""Unit tests for Iteration 9 (Theorems 27-29, SHA-256 template mutation, 0-byte PDF guard, project coverage)."""

from __future__ import annotations

import asyncio
import tempfile
import unittest
import zipfile
from pathlib import Path

from experiments.iteration_9_validation import run_validation
from ple_coder.harness.agent import _audit_archive_and_templates_via_bridge
from ple_coder.protocol import LocalWorkspaceBridge


class TestIteration9AntiShortcutAndInputCoverage(unittest.TestCase):
    def test_theorems_27_28_29_empirical_validation(self) -> None:
        res = run_validation()
        self.assertTrue(res["P28_anti_shortcut_gate_lift"]["passed"])
        self.assertTrue(res["P29_hypergeometric_input_coverage"]["passed"])
        self.assertTrue(res["P30_pipeline_skill_offload_scaling"]["passed"])

    def test_audit_rejects_zero_byte_pdf_unmodified_template_and_unread_project_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "templates").mkdir()
            (root / "project").mkdir()
            (root / "output").mkdir()

            tpl_dxf = root / "templates" / "diaphragm_plan_template.dxf"
            tpl_bytes = b"0\nSECTION\n2\nENTITIES\n0\nENDSEC\n0\nEOF\n"
            tpl_dxf.write_bytes(tpl_bytes)

            (root / "project" / "criteria.pdf").write_bytes(b"%PDF-1.4 criteria")
            (root / "project" / "framing.xlsx").write_bytes(b"PK\x03\x04 framing")
            (root / "project" / "site_wind.csv").write_text("v,115\n", encoding="utf-8")

            zip_path = root / "output" / "submission.zip"
            with zipfile.ZipFile(zip_path, "w") as zf:
                # 1) 0-byte PDF stub
                zf.writestr("calculations.pdf", b"")
                # 2) SHA-256 identical copy of template
                zf.writestr("diaphragm_plan.dxf", tpl_bytes)
                # 3) trivially short markdown
                zf.writestr("design_basis.md", b"ok")

            bridge = LocalWorkspaceBridge(root)
            issues_bad = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(zip_path)],
                    output_dirs=[str(root / "output")],
                    inspected_refs=["project/criteria.pdf"],  # only 1/3 read!
                )
            )
            joined = "\n".join(issues_bad)
            self.assertIn("0-byte stub file rejected", joined)
            self.assertIn("unmodified template copy rejected", joined)
            self.assertIn("trivially short text deliverable rejected", joined)
            self.assertIn("insufficient project input coverage", joined)

            # Now fix all four issues -> audit should return zero issues!
            with zipfile.ZipFile(zip_path, "w") as zf:
                zf.writestr("calculations.pdf", b"%PDF-1.4\n" + (b"0" * 300) + b"\n%%EOF\n")
                zf.writestr(
                    "diaphragm_plan.dxf",
                    tpl_bytes
                    + b"0\nSECTION\n2\nENTITIES\n0\nLINE\n8\nDECK_Z1\n10\n0.0\n20\n0.0\n11\n100.0\n21\n60.0\n0\nENDSEC\n0\nEOF\n",
                )
                zf.writestr(
                    "design_basis.md",
                    b"# Structural Design Basis\nASCE 7-22 wind speed 115 mph, Exposure C, semi-rigid diaphragm verified.\n",
                )

            issues_good = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(zip_path)],
                    output_dirs=[str(root / "output")],
                    inspected_refs=["project/criteria.pdf", "project/framing.xlsx"],  # 2/3 >= 50%
                )
            )
            self.assertEqual(issues_good, [])


if __name__ == "__main__":
    unittest.main()
