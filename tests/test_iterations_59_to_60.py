"""Unit tests for Iterations 59-60 (Theorems 79-80): Column-Scoped Grounding & Empirical-Bayes Harbor Sleep."""

from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from ple_coder.harness.agent import _audit_archive_and_templates_via_bridge
from ple_coder.protocol import LocalWorkspaceBridge
from ple_coder.sleep.harbor_trace_miner import mine_harbor_runs_with_analytics
from ple_coder.sleep.theory_metrics import (
    citation_forfeit_recovery_bound,
    empirical_bayes_sleep_concentration,
)
from ple_coder.tree.registry import SkillTreeRegistry


class TestIterations59To60(unittest.TestCase):
    def test_theorem_79_column_scoped_filename_grounding_across_criteria_addenda(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Exact layout of data-hall-device-takeoff: docs live in criteria/ & addenda/ & drawings/, NOT project/!
            (root / "criteria").mkdir()
            (root / "addenda").mkdir()
            (root / "drawings").mkdir()
            (root / "output").mkdir()
            (root / "criteria" / "takeoff_criteria_manual.md").write_text("# Criteria\nE-01 exact count", encoding="utf-8")
            (root / "addenda" / "ADD-02_addendum.md").write_text("# Addendum 02\nLatest issue governs", encoding="utf-8")
            (root / "drawings" / "E-001_symbol_legend.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 100)

            zpath = root / "output" / "submission.zip"
            bridge = LocalWorkspaceBridge(root)

            # Exact 0.000_O9555 bug: column 'document' has English prose "Takeoff Criteria Manual", while col 4 mentions E-001!
            prose_rows = ["requirement_id,document,clause,value_used,satisfaction_method"] + [
                f"C{i},Takeoff Criteria Manual,Clause C{i},E-001 legend checked,Complied via E-001 plan"
                for i in range(1, 11)
            ]
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr("register.csv", "\n".join(prose_rows) + "\n")
            bad_issues = asyncio.run(
                _audit_archive_and_templates_via_bridge(bridge, [str(zpath)], [str(root / "output")])
            )
            self.assertTrue(any("column-scoped ungrounded CSV register" in i for i in bad_issues), bad_issues)

            # Exact 0.104_win fix: actual filenames in 'document' column -> 0 issues!
            good_rows = ["requirement,document,clause,value,how_satisfied"] + [
                f"E-{i:02d},takeoff_criteria_manual.md,5.{i},Exact,Verified against ADD-02_addendum.md"
                for i in range(1, 11)
            ]
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr("register.csv", "\n".join(good_rows) + "\n")
            clean_issues = asyncio.run(
                _audit_archive_and_templates_via_bridge(bridge, [str(zpath)], [str(root / "output")])
            )
            self.assertEqual(clean_issues, [])

        m_bad = citation_forfeit_recovery_bound(p_phys=0.50, header_aligned=False, doc_col_grounding=0.0, econ_opt=0.9555)
        self.assertEqual(m_bad["score_base"], 0.0)
        self.assertAlmostEqual(m_bad["base_forfeited"], 0.20, places=4)
        m_good = citation_forfeit_recovery_bound(p_phys=0.50, header_aligned=True, doc_col_grounding=0.90, econ_opt=0.9555)
        self.assertGreater(m_good["score_base"], 0.17)

    def test_theorem_80_harbor_sleep_multi_branch_analytics_and_concentration(self) -> None:
        tree_path = Path(__file__).resolve().parents[1] / "ple_coder" / "leaves" / "tree.json"
        tree = SkillTreeRegistry.from_file(tree_path).tree

        with tempfile.TemporaryDirectory() as tmp:
            runs_root = Path(tmp)
            r1 = runs_root / "run-demo"
            t_dir = r1 / "attempt1" / "jobs" / "dev" / "data-hall-device-takeoff__abc"
            (t_dir / "verifier").mkdir(parents=True)
            (t_dir / "agent").mkdir(parents=True)
            (r1 / "results.json").write_text(
                json.dumps(
                    {
                        "model": "gemini/gemini-3.5-flash-lite",
                        "tasks": [
                            {
                                "id": "data-hall-device-takeoff",
                                "score": 0.0,
                                "status": "ok",
                                "seconds": 300,
                                "trial": "attempt1/jobs/dev/data-hall-device-takeoff__abc",
                                "tokens": {"input": 500000, "cache": 350000, "output": 10000},
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (t_dir / "verifier" / "test-stdout.txt").write_text('{"valid": 1.0, "combined_score": 0.0}\n', encoding="utf-8")
            (t_dir / "verifier" / "artifacts.json").write_text(
                json.dumps({"satisfied": {"E-04": True, "E-10": True}, "cited": {"E-04": False, "E-10": False}}),
                encoding="utf-8",
            )
            (t_dir / "verifier" / "paper_score.json").write_text(
                json.dumps({"note": "p=0/23 h=0/14 G=0 A=0 O'=0.9555"}),
                encoding="utf-8",
            )

            evolved, _report, traces, analytics = mine_harbor_runs_with_analytics(tree, runs_root)
            self.assertEqual(analytics["total_trials"], 1)
            self.assertIn("REGISTER_CITATION_FORFEIT", analytics["failure_tag_counts"])
            self.assertIn("HARD_CONSTRAINT_CLIFF", analytics["failure_tag_counts"])
            self.assertIn("domains.electrical", analytics["discipline_branch_stats"])
            # Near-miss shaped reward > 0 even when raw score = 0.0!
            self.assertGreater(analytics["discipline_branch_stats"]["domains.electrical"]["mean_shaped"], 0.15)
            self.assertGreater(evolved.nodes["domains.electrical"].stats.visits, 0)

        eb_small = empirical_bayes_sleep_concentration(n_branch_visits=5)
        eb_large = empirical_bayes_sleep_concentration(n_branch_visits=50)
        self.assertLess(eb_large["total_error_bound"], eb_small["total_error_bound"])


if __name__ == "__main__":
    unittest.main()
