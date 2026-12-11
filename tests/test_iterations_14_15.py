"""Unit tests for Iterations 14-15 (verify.physics_conservation_checker & HarborTraceMiner)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from ple_coder.sleep.harbor_trace_miner import mine_harbor_runs_and_sleep, parse_harbor_run_dir
from ple_coder.tree.registry import SkillTreeRegistry

TREE_PATH = Path(__file__).resolve().parent.parent / "ple_coder" / "leaves" / "tree.json"


class TestIterations14And15ConservationAndHarborMiner(unittest.TestCase):
    def test_physics_conservation_checker_passes_balanced_and_catches_sign_error(self) -> None:
        reg = SkillTreeRegistry.from_file(TREE_PATH)
        self.assertGreaterEqual(len(reg.tree.nodes["verify"].children), 3)
        self.assertLessEqual(reg.tree.max_branching_factor(), 5)

        ok_res = reg.run_leaf(
            "verify.physics_conservation_checker",
            {
                "forces": [48.0, -24.0, -24.0],
                "moments": [1200.0, -1200.0],
                "inflows": [500.0, 250.0],
                "outflows": [750.0],
                "dcr_checks": [{"name": "shear", "demand": 400.0, "capacity": 868.0}],
            },
        )
        self.assertTrue(ok_res.ok)
        self.assertTrue(ok_res.output["conservation_passed"])
        self.assertEqual(ok_res.output["violation_count"], 0)

        bad_res = reg.run_leaf(
            "verify.physics_conservation_checker",
            {
                "forces": [48.0, -24.0, 24.0],  # sign flip!
                "inflows": [500.0],
                "outflows": [420.0],  # mass/energy leak!
                "dcr_checks": [{"name": "chord", "demand": 135.0, "capacity": 120.0}],
            },
        )
        self.assertTrue(bad_res.ok)
        self.assertFalse(bad_res.output["conservation_passed"])
        self.assertEqual(bad_res.output["violation_count"], 3)

    def test_harbor_trace_miner_parses_harbor_runs_and_runs_sleep_distillation(self) -> None:
        reg = SkillTreeRegistry.from_file(TREE_PATH)
        with tempfile.TemporaryDirectory() as tmp:
            runs_root = Path(tmp) / "runs"
            run_dir = runs_root / "sample-run-1"
            trial_dir = run_dir / "attempt1" / "jobs" / "dev" / "roof-deck-design__abc"
            (trial_dir / "agent").mkdir(parents=True)
            (trial_dir / "verifier").mkdir(parents=True)

            (run_dir / "results.json").write_text(
                json.dumps(
                    {
                        "tasks": [
                            {
                                "id": "roof-deck-design",
                                "score": 0.014,
                                "trial": "attempt1/jobs/dev/roof-deck-design__abc",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            (trial_dir / "verifier" / "test-stdout.txt").write_text(
                '{"exec_status": "ok", "valid": 1, "combined_score": 0.014}\n', encoding="utf-8"
            )
            (trial_dir / "agent" / "ple-coder-v1.txt").write_text(
                'read_file {"path": "/app/task.md"} -> \'100 bytes\'\n'
                'exec {"command": "python3 audit"} -> \'exit_code=0\\n["unmodified template copy rejected"]\'\n',
                encoding="utf-8",
            )

            traces = parse_harbor_run_dir(run_dir)
            self.assertEqual(len(traces), 1)
            self.assertTrue(traces[0].safety_gate_passed)
            self.assertEqual(traces[0].contract_errors, 1)

            evolved, report, mined = mine_harbor_runs_and_sleep(reg.tree, runs_root)
            self.assertEqual(len(mined), 1)
            self.assertIsNotNone(report)
            self.assertGreaterEqual(evolved.nodes["root"].stats.visits, 1)


if __name__ == "__main__":
    unittest.main()
