"""Unit tests for Iteration 7 (Theorems 21-23, bridge-backed modalities, binary auto-extraction, output/ gate)."""

from __future__ import annotations

import asyncio
import json
import unittest
from pathlib import Path

from experiments.iteration_7_validation import run_validation
from ple_coder.harness.agent import (
    PLECoderAgent,
    _extract_requested_output_dirs,
    _extract_requested_output_files,
)
from ple_coder.harness.llm_client import AgentAction, ScriptedMockLLMClient
from ple_coder.protocol import ExecResult, TaskBridge, TaskMessage
from ple_coder.tree.registry import SkillTreeRegistry

TREE_PATH = Path(__file__).resolve().parent.parent / "ple_coder" / "leaves" / "tree.json"


class _FakeRemoteContainerBridge(TaskBridge):
    """Simulates an isolated PLE task container whose files do NOT exist on the local serve filesystem."""

    def __init__(self) -> None:
        self.files: dict[str, bytes] = {
            "/remote_app/task.md": (
                b"# Structural Wind Diaphragm Task\n"
                b"Write all deliverables to `/remote_app/output/` including `output/summary.json`.\n"
            ),
            "/remote_app/criteria.pdf": b"%PDF-1.4\n...binary pdf bytes...\n",
            "/remote_app/loads.csv": b"panel,load_a\nMAIN,12.0\nMAIN,18.0\n",
        }
        self.commands: list[str] = []

    async def run_command(self, command: str) -> ExecResult:
        self.commands.append(command)
        if "pdftotext" in command and "criteria.pdf" in command:
            return ExecResult(0, "Wind speed V = 115 mph, Exposure C, Risk Category II.\n")
        if command.startswith("find ") and "/remote_app/output" in command:
            found = [p for p in self.files if p.startswith("/remote_app/output/")]
            return ExecResult(0, "\n".join(found))
        if command.startswith("find ") and "/remote_app" in command:
            lines = [f"{len(b)}\t{p}" for p, b in self.files.items()]
            return ExecResult(0, "\n".join(lines))
        return ExecResult(0, "")

    async def read_file(self, path: str) -> bytes:
        if path not in self.files:
            raise FileNotFoundError(path)
        return self.files[path]

    async def write_file(self, path: str, content: bytes) -> None:
        self.files[path] = content


class TestIteration7TwoContainerAndCompletionGates(unittest.TestCase):
    def test_theorems_21_22_23_empirical_validation(self) -> None:
        res = run_validation()
        self.assertTrue(res["P22_binary_modality_and_dispatch"]["passed"])
        self.assertTrue(res["P23_premature_stop_gate_survival"]["passed"])
        self.assertTrue(res["P24_deliverable_checklist_lift"]["passed"])

    def test_extractors_parse_output_dirs_and_files(self) -> None:
        instr = (
            "Work in `/filesystem/task_x`. Read `task.md` first; "
            "write your deliverable to `/filesystem/task_x/output/` and create `output/report.md`."
        )
        self.assertEqual(_extract_requested_output_dirs(instr), ["/filesystem/task_x/output"])
        self.assertIn("output/report.md", _extract_requested_output_files(instr))

    def test_two_container_bridge_leaves_pdf_extraction_and_output_gate(self) -> None:
        reg = SkillTreeRegistry.from_file(TREE_PATH)
        bridge = _FakeRemoteContainerBridge()
        llm = ScriptedMockLLMClient(
            [
                # 1. Read task.md -> harvests output/ dir + output/summary.json
                AgentAction("read_file", {"path": "/remote_app/task.md"}),
                # 2. Read binary PDF -> auto-extracted via pdftotext (Theorem 21)
                AgentAction("read_file", {"path": "/remote_app/criteria.pdf"}),
                # 3. Call shared.workspace_manifest on remote container dir (Theorem 21 bridge dispatch)
                AgentAction("leaf_run", {"leaf_id": "shared.workspace_manifest", "leaf_args": {"root_dir": "/remote_app"}}),
                # 4. Call shared.csv_schedule_auditor on remote CSV (Theorem 21 bridge dispatch)
                AgentAction(
                    "leaf_run",
                    {
                        "leaf_id": "shared.csv_schedule_auditor",
                        "leaf_args": {"file_path": "/remote_app/loads.csv", "numeric_columns": ["load_a"]},
                    },
                ),
                # 5. Premature finish before writing output/summary.json -> BLOCKED by Theorem 22/23 gate!
                AgentAction("finish", {"summary": "Progress update: next steps will compute wind."}),
                # 6. Write required deliverable inside output/
                AgentAction("write_file", {"path": "/remote_app/output/summary.json", "content": '{"ok": true}'}),
                # 7. Final finish -> ACCEPTED!
                AgentAction("finish", {"summary": "Completed and wrote /remote_app/output/summary.json."}),
            ]
        )
        agent = PLECoderAgent(registry=reg, llm=llm, max_steps=15)
        res = asyncio.run(
            agent.solve(
                TaskMessage(
                    session="iter7-test",
                    instruction="Read task.md; write your deliverable to `/remote_app/output/`.",
                    workdir="/remote_app",
                ),
                bridge=bridge,
            )
        )
        self.assertEqual(res.status, "completed")
        self.assertIn("/remote_app/output/summary.json", bridge.files)
        # Step 2 (criteria.pdf) triggered pdftotext inside task container
        self.assertTrue(any("pdftotext" in c for c in bridge.commands))
        # Step 3 & 4 (remote leaves) succeeded across two-container boundary
        self.assertTrue(res.trace.steps[2].ok)
        self.assertTrue(res.trace.steps[3].ok)
        # Step 5 premature finish was blocked, Step 7 accepted
        self.assertFalse(res.trace.steps[4].ok)
        self.assertTrue(res.trace.steps[6].ok)


if __name__ == "__main__":
    unittest.main()
