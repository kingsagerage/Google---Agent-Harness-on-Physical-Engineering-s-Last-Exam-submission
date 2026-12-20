"""Integration tests for Theorems 107-109 harness upgrades (Stratified Mining, Parametric Closure, Contradiction Graph)."""

from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from ple_coder.harness.agent import (
    _audit_archive_and_templates_via_bridge,
    _extract_binary_via_bridge,
    _extract_expected_zip_spec,
)
from ple_coder.harness.provenance_graph import (
    format_provenance_digest,
    scan_workspace_provenance_via_bridge,
)
from ple_coder.leaves.shared.project_requirements_miner import run as run_miner
from ple_coder.protocol import LocalWorkspaceBridge


class TestTheorems107To109Harness(unittest.TestCase):
    def test_theorem_107_stratified_miner_prevents_head_of_line_starvation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # File 1 alphabetically has 60 normative lines (would starve all later files under greedy max_reqs=20)
            (root / "a_verbose_notes.md").write_text(
                "\n".join(
                    f"Note {i}: General workmanship shall maintain tolerance <= {i + 1} mm per Section 1.{i}."
                    for i in range(1, 61)
                ),
                encoding="utf-8",
            )
            (root / "standards").mkdir()
            (root / "standards" / "asce_code.md").write_text(
                "ASCE 7-22 Section 26.5: Basic wind speed shall be at least 115 mph for Risk Category II.\n"
                "ASCE 7-22 Table 12.2-1: Seismic drift ratio must not exceed 0.020.",
                encoding="utf-8",
            )
            (root / "specs").mkdir()
            (root / "specs" / "dc02_criteria.md").write_text(
                "DC-02 Section 4.1: Design wet-bulb temperature shall be 76.5 deg F for thermal sizing.\n"
                "DC-02 Section 4.2: Cooling tower redundancy must provide N+1 capacity at 100% load.",
                encoding="utf-8",
            )
            (root / "water").mkdir()
            (root / "water" / "allocation.md").write_text(
                "Water Allocation Clause 3.2: Annual reclaimed water makeup shall not exceed 12500000 gallons.",
                encoding="utf-8",
            )
            (root / "library").mkdir()
            (root / "library" / "old_criteria.md").write_text(
                "Status: SUPERSEDED by DC-02.\n"
                "Old Rule 1.1: Wet-bulb temperature shall be 72.0 deg F.",
                encoding="utf-8",
            )

            out = run_miner({"root_dir": str(root), "max_requirements": 20})
            self.assertTrue(out["stratified_fair_share"])
            self.assertEqual(out["total_governing_files_with_reqs"], 4)
            pfc = out["per_file_counts"]
            # Every single active governing document must be represented (zero starvation!)
            for fname in ("a_verbose_notes.md", "asce_code.md", "dc02_criteria.md", "allocation.md"):
                self.assertIn(fname, pfc)
                self.assertGreaterEqual(pfc[fname], 1)
            # Superseded file must be skipped and never appear in mined requirements
            self.assertTrue(any("old_criteria.md" in s for s in out["superseded_files_skipped"]))
            self.assertFalse(any("old_criteria.md" in r["source"] for r in out["requirements"]))

    def test_theorem_108_parametric_set_expansion_and_companion_symmetry(self) -> None:
        prompt_bound = (
            "## Deliverable\n"
            "Produce `output/submission.zip` containing, for each of the three plants P in {CUP, ANNEX, LAB}:\n"
            "1. `CT_SCHEDULE_P.dxf`\n"
            "2. `CT_CALC_P.xlsx`\n"
            "plus, once for the package:\n"
            "3. `constraint_register.csv`\n"
            "4. `design_basis.md`\n"
        )
        literals, patterns, req_root = _extract_expected_zip_spec(prompt_bound)
        self.assertFalse(req_root)
        self.assertEqual(patterns, [])
        expected_set = {
            "CT_SCHEDULE_CUP.dxf",
            "CT_SCHEDULE_ANNEX.dxf",
            "CT_SCHEDULE_LAB.dxf",
            "CT_CALC_CUP.xlsx",
            "CT_CALC_ANNEX.xlsx",
            "CT_CALC_LAB.xlsx",
            "constraint_register.csv",
            "design_basis.md",
        }
        self.assertEqual(set(literals), expected_set)

        # Unbound parameterized templates must be captured as patterns and checked for companion symmetry
        prompt_unbound = (
            "## Deliverable\n"
            "Write `output/submission.zip` containing for each scenario: `plan_<item>.dxf`, `calc_<item>.xlsx`, and `summary.md`."
        )
        lits_u, pats_u, _ = _extract_expected_zip_spec(prompt_unbound)
        self.assertEqual(lits_u, ["summary.md"])
        self.assertEqual(len(pats_u), 2)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out_dir = root / "output"
            out_dir.mkdir()
            zpath = out_dir / "submission.zip"
            dxf_min = "0\nSECTION\n2\nHEADER\n0\nENDSEC\n0\nSECTION\n2\nENTITIES\n0\nENDSEC\n0\nEOF\n"
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr("summary.md", "Complete engineering summary covering all required scenarios with verification.")
                zf.writestr("plan_A.dxf", dxf_min)
                zf.writestr("plan_B.dxf", dxf_min)
                # Missing calc_B.xlsx (only calc_A.xlsx present) -> must trigger companion mismatch!
                zf.writestr("calc_A.xlsx", b"PK\x03\x04dummy")

            bridge = LocalWorkspaceBridge(workdir=root)
            issues = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(zpath)],
                    output_dirs=[str(out_dir)],
                    expected_zip_members=lits_u,
                    expected_zip_patterns=pats_u,
                )
            )
            self.assertTrue(any("companion parametric deliverable mismatch" in iss for iss in issues), issues)

            # Binary-safe zip inspection via _extract_binary_via_bridge
            zip_obs = asyncio.run(_extract_binary_via_bridge(bridge, str(zpath), zpath.read_bytes()))
            self.assertTrue(zip_obs["ok"])
            self.assertEqual(zip_obs["auto_extracted_from"], "zip")
            self.assertTrue(zip_obs["valid_zip"])
            self.assertEqual(zip_obs["member_count"], 4)
            self.assertIn("plan_A.dxf", str(zip_obs["content"]))

    def test_theorem_109_contradiction_graph_detects_numeric_and_date_conflicts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "report_geotech.md").write_text(
                "Verification of Item 051 (CB-GEO-007).\n"
                "Foundation layout basis: S-101 Rev.1 dated 04/10/2025.\n"
                "Assumed founding elevation El. 746.0 ft across Block C.\n"
                "Clay characterization: liquid limit of 34-39 and plasticity index of 15-19.\n",
                encoding="utf-8",
            )
            (root / "S-101_foundation_plan.md").write_text(
                "Drawing S-101 Rev.2 dated 2025-09-12.\n"
                "Block C spread footing founding elevation El. 740.5 ft.\n",
                encoding="utf-8",
            )
            (root / "lab_summary.csv").write_text(
                "Sample | LL | PI\nB-3 | 41 | 21\nB-4 | 40 | 21\n",
                encoding="utf-8",
            )

            bridge = LocalWorkspaceBridge(workdir=root)
            ws = asyncio.run(
                scan_workspace_provenance_via_bridge(
                    bridge=bridge,
                    workdir=str(root),
                    seeds=["Item 051", "CB-GEO-007"],
                )
            )
            # Normalized date conflict on S-101 (04/10/2025 -> 2025-04-10 vs 2025-09-12)
            d_confs = ws.get("date_conflicts") or []
            self.assertTrue(
                any(c["entity"] == "S-101" and "2025-04-10" in c["dates"] and "2025-09-12" in c["dates"] for c in d_confs),
                d_confs,
            )
            # All 3 numerical contradictions caught deterministically
            n_confs = {c["param"]: c for c in (ws.get("numeric_contradictions") or [])}
            self.assertIn("elevation_datum", n_confs, n_confs)
            self.assertIn("liquid_limit", n_confs, n_confs)
            self.assertIn("plasticity_index", n_confs, n_confs)

            digest = format_provenance_digest(ws, mcp_hits=[], seeds=["Item 051", "CB-GEO-007"])
            self.assertIsNotNone(digest)
            assert digest is not None
            self.assertIn("numeric_contradictions", digest)
            self.assertLessEqual(len(json.dumps(digest)), 1150)


if __name__ == "__main__":
    unittest.main()
