"""Unit tests for Iteration 8 (Theorems 24-26, .zip/.py extraction, template parity, anti-deferral gate)."""

from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from experiments.iteration_8_validation import run_validation
from ple_coder.harness.agent import (
    PLECoderAgent,
    _extract_requested_output_files,
    _has_deferral_language,
)
from ple_coder.harness.llm_client import AgentAction, ScriptedMockLLMClient
from ple_coder.protocol import LocalWorkspaceBridge, TaskMessage
from ple_coder.tree.registry import SkillTreeRegistry

TREE_PATH = Path(__file__).resolve().parent.parent / "ple_coder" / "leaves" / "tree.json"


class TestIteration8ArchiveTemplateAndDeferralGates(unittest.TestCase):
    def test_theorems_24_25_26_validation(self) -> None:
        res = run_validation()
        self.assertTrue(res["P25_packaging_gate_lift"]["passed"])
        self.assertTrue(res["P26_template_parity_gap_reduction"]["passed"])
        self.assertTrue(res["P27_anti_deferral_gate_gain"]["passed"])

    def test_extracts_real_ple_zip_and_py_deliverable_paths(self) -> None:
        prompt_zip = (
            "You are working in `/filesystem/final_batch4__structural_task5_wind_diaphragm_shear__blind`. "
            "Write your deliverable to "
            "`/filesystem/final_batch4__structural_task5_wind_diaphragm_shear__blind/output/submission.zip` "
            "(also referred to as `output/submission.zip`)."
        )
        files_zip = _extract_requested_output_files(prompt_zip)
        self.assertEqual(
            files_zip,
            ["/filesystem/final_batch4__structural_task5_wind_diaphragm_shear__blind/output/submission.zip"],
        )

        prompt_py = "Deliver your routing script at `/app/files/dc_model/output/solution.py`."
        files_py = _extract_requested_output_files(prompt_py)
        self.assertIn("/app/files/dc_model/output/solution.py", files_py)

    def test_anti_deferral_detector_catches_incomplete_finish_summary(self) -> None:
        self.assertTrue(
            _has_deferral_language(
                "Initialized lateral_schedule.xlsx with preliminary data. "
                "Further iterations will refine the structural analysis and populate the remaining deliverables."
            )
        )
        self.assertFalse(
            _has_deferral_language(
                "Completed wind diaphragm shear analysis and packaged all deliverables into output/submission.zip."
            )
        )

    def test_pre_finish_gate_blocks_deferral_and_missing_zip_then_accepts_valid_zip(self) -> None:
        reg = SkillTreeRegistry.from_file(TREE_PATH)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out_dir = root / "output"
            out_dir.mkdir()
            zip_path = out_dir / "submission.zip"

            # Step 1: deferral summary + missing zip -> blocked
            # Step 2: create valid zip -> ok
            # Step 3: factual summary + valid zip -> accepted!
            def _make_zip_cmd() -> str:
                return (
                    f'py -c "import zipfile; z=zipfile.ZipFile({str(zip_path)!r}, \'w\'); '
                    f'z.writestr(\'report.md\', \'# Engineering Calculation Report\\nAll wind diaphragm shear and drift limits verified.\\n\'); z.close()"'
                )

            llm = ScriptedMockLLMClient(
                [
                    AgentAction(
                        "finish",
                        {"summary": "Initialized preliminary data; next steps will populate remaining deliverables."},
                    ),
                    AgentAction("run_command", {"command": _make_zip_cmd()}),
                    AgentAction(
                        "finish",
                        {"summary": "Completed full calculation package and packaged output/submission.zip."},
                    ),
                ]
            )
            agent = PLECoderAgent(registry=reg, llm=llm, max_steps=10)
            res = asyncio.run(
                agent.solve(
                    TaskMessage(
                        session="iter8-zip-test",
                        instruction="Solve task and write your deliverable to `output/submission.zip`.",
                        workdir=str(root),
                    ),
                    bridge=LocalWorkspaceBridge(root),
                )
            )
            self.assertEqual(res.status, "completed")
            self.assertTrue(zip_path.is_file())
            with zipfile.ZipFile(zip_path, "r") as zf:
                self.assertIn("report.md", zf.namelist())
            # Step 1 premature/deferral finish blocked, Step 3 accepted
            self.assertFalse(res.trace.steps[0].ok)
            self.assertTrue(res.trace.steps[2].ok)


if __name__ == "__main__":
    unittest.main()
