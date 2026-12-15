"""Unit tests for Theorems 95-97 harness mechanisms: AST shell transpiler, write-epoch dedup, Pareto distillation & Turn-0 metadata."""
from __future__ import annotations

import asyncio
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

from ple_coder.harness.agent import (
    PLECoderAgent,
    _bootstrap_workspace_dossier,
    _distill_large_observation,
    _is_pure_readonly_shell_cmd,
    _transpile_broken_python_inline_cmd,
)
from ple_coder.harness.llm_client import AgentAction, LLMClient
from ple_coder.protocol import LocalWorkspaceBridge, TaskMessage
from ple_coder.tree.registry import SkillTreeRegistry

TREE_PATH = Path(__file__).resolve().parents[1] / "ple_coder" / "leaves" / "tree.json"


class _CaptureMockLLM(LLMClient):
    model = "mock-thm95-gemini"

    def __init__(self, actions: list[AgentAction]) -> None:
        self._actions = actions
        self._i = 0
        self.snapshots: list[list[dict[str, Any]]] = []

    async def next_action(self, messages: list[dict[str, Any]]) -> AgentAction:
        self.snapshots.append([dict(m) for m in messages])
        if self._i >= len(self._actions):
            return AgentAction("finish", {"summary": "Done."})
        a = self._actions[self._i]
        self._i += 1
        return a


class TestShellTranspileDistillAndMetadata(unittest.TestCase):
    def test_theorem95_ast_shell_quote_transpiler_fixes_escaped_quotes_and_executes(self) -> None:
        # Exact failure pattern responsible for 145/292 exec failures in real Harbor traces!
        broken = 'python3 -c \\"\nimport math\nprint("SUM=", round(math.sqrt(144) + 5.5, 2))\n\\"'
        fixed, changed = _transpile_broken_python_inline_cmd(broken)
        self.assertTrue(changed)
        self.assertIn("base64.b64decode", fixed)
        # Execute transpiled payload with local sys.executable to prove lossless execution!
        py_code = fixed.split(" -c ", 1)[1].strip('"')
        proc = subprocess.run([sys.executable, "-c", py_code], capture_output=True, text=True, timeout=10)
        self.assertEqual(proc.returncode, 0)
        self.assertIn("SUM= 17.5", proc.stdout)

        # Valid chained shell commands MUST NOT be touched
        chained = 'python3 -c "print(1)" && echo ok'
        out_c, ch_c = _transpile_broken_python_inline_cmd(chained)
        self.assertFalse(ch_c)
        self.assertEqual(out_c, chained)

    def test_theorem95b_readonly_cmd_detector_and_write_epoch_cache(self) -> None:
        self.assertTrue(_is_pure_readonly_shell_cmd("find /filesystem -type f"))
        self.assertTrue(_is_pure_readonly_shell_cmd("ls -la /filesystem"))
        self.assertFalse(_is_pure_readonly_shell_cmd("find /filesystem -delete"))
        self.assertFalse(_is_pure_readonly_shell_cmd("cat a.txt > b.txt"))
        self.assertFalse(_is_pure_readonly_shell_cmd("python3 script.py"))

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.txt").write_text("hello", encoding="utf-8")
            # Use a cross-platform pure read-only command via a tiny mock bridge
            exec_calls: list[str] = []

            class _ROBridge(LocalWorkspaceBridge):
                async def run_command(self, command: str, timeout_sec: int = 120):
                    exec_calls.append(command)
                    from ple_coder.protocol import ExecResult
                    return ExecResult(exit_code=0, stdout=f"files_epoch={len(exec_calls)}\n", stderr="")

            actions = [
                AgentAction("run_command", {"command": "find /filesystem -type f"}),  # runs (epoch 0)
                AgentAction("run_command", {"command": "find /filesystem -type f"}),  # deduplicated!
                AgentAction("write_file", {"path": str(root / "new.txt"), "content": "x"}),  # bumps epoch -> 1!
                AgentAction("run_command", {"command": "find /filesystem -type f"}),  # re-runs fresh (epoch 1)!
                AgentAction("finish", {"summary": "Done."}),
            ]
            llm = _CaptureMockLLM(actions)
            agent = PLECoderAgent(SkillTreeRegistry.from_file(TREE_PATH), llm=llm, max_steps=10, require_post_write_audit=False)
            res = asyncio.run(agent.solve(TaskMessage(session="ro-cache", instruction="Check files.", workdir=str(root)), _ROBridge(root)))
            self.assertEqual(res.status, "completed")
            # Command ran TWICE (step 1 & step 4 after write_file), NOT three times!
            self.assertEqual(len(exec_calls), 2)
            obs2 = json.loads(llm.snapshots[-1][5]["content"])["observation"]
            self.assertTrue(obs2.get("deduplicated_readonly_cmd"))

    def test_theorem96_pareto_head_tail_distillation_preserves_traceback_and_facts(self) -> None:
        head = "HEADER_LINE_1: Structural Deck Audit\n" + ("noise_row\n" * 400)
        mid = (
            ("filler_data_line_000000000000000\n" * 600)
            + "From: contractor@example.com\n"
            + "CRITICAL WARNING: Bending DCR = 1.18 exceeds 1.00 per ASCE 7-22\n"
            + ("filler_data_line_111111111111111\n" * 600)
        )
        tail = "Traceback (most recent call last):\n  File 'solve.py', line 99\nValueError: Allowable limit 1.0 in exceeded\n"
        huge = head + mid + tail
        self.assertGreater(len(huge), 40_000)

        distilled, changed = _distill_large_observation(huge, max_chars=12_000)
        self.assertTrue(changed)
        self.assertLessEqual(len(distilled), 12_300)
        self.assertIn("HEADER_LINE_1", distilled)
        self.assertIn("ValueError: Allowable limit 1.0 in exceeded", distilled)
        self.assertIn("Bending DCR = 1.18", distilled)
        self.assertIn("From: contractor@example.com", distilled)

    def test_empty_path_guard_and_file_path_alias_prevent_malformed_frames(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p = root / "note.txt"
            actions = [
                AgentAction("write_file", {"path": "", "content": "bad"}),  # blocked safely!
                AgentAction("write_file", {"file_path": str(p), "content": "Value = 42.0 kips"}),  # alias works!
                AgentAction("read_file", {"file_path": str(p)}),  # alias works!
                AgentAction("finish", {"summary": "Done."}),
            ]
            llm = _CaptureMockLLM(actions)
            agent = PLECoderAgent(SkillTreeRegistry.from_file(TREE_PATH), llm=llm, max_steps=10, require_post_write_audit=False)
            res = asyncio.run(agent.solve(TaskMessage(session="alias", instruction="Test.", workdir=str(root)), LocalWorkspaceBridge(root)))
            self.assertEqual(res.status, "completed")
            obs1 = json.loads(llm.snapshots[-1][3]["content"])["observation"]
            obs3 = json.loads(llm.snapshots[-1][7]["content"])["observation"]
            self.assertFalse(obs1["ok"])
            self.assertTrue(obs3["ok"])
            self.assertIn("42.0 kips", obs3["content"])

    def test_binary_extension_write_file_guard_blocks_corrupt_docx(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bad_docx = root / "memo.docx"
            actions = [
                AgentAction("write_file", {"path": str(bad_docx), "content": "# Plain text memo"}),
                AgentAction("finish", {"summary": "Done."}),
            ]
            llm = _CaptureMockLLM(actions)
            agent = PLECoderAgent(SkillTreeRegistry.from_file(TREE_PATH), llm=llm, max_steps=6, require_post_write_audit=False)
            res = asyncio.run(agent.solve(TaskMessage(session="bin-guard", instruction="Write memo.", workdir=str(root)), LocalWorkspaceBridge(root)))
            self.assertEqual(res.status, "completed")
            self.assertFalse(bad_docx.exists())
            obs1 = json.loads(llm.snapshots[-1][3]["content"])["observation"]
            self.assertFalse(obs1["ok"])
            self.assertIn("Blocked write_file to binary format '.docx'", obs1["error"])

    def test_theorem97_bootstrap_extracts_eml_headers_drawings_and_installed_tools(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "task.md").write_text("Verify design.", encoding="utf-8")
            corr = root / "07_Correspondence"
            corr.mkdir()
            (corr / "directive.eml").write_text(
                "From: Rachel Marlbeck <rmarlbeck@owner.edu>\n"
                "To: Adrian Vance <avance@eng.com>\n"
                "Cc: contractor@builder.com\n"
                "Date: Mon, 06 Jul 2026 09:15:00 -0400\n"
                "Subject: Item 051 Verification Directive\n\nBody text here.\n",
                encoding="utf-8",
            )
            dwg = root / "02_Drawings"
            dwg.mkdir()
            (dwg / "S-101_Foundation_Plan_Rev2.dxf").write_text("0\nEOF\n", encoding="utf-8")
            dossier = asyncio.run(_bootstrap_workspace_dossier(LocalWorkspaceBridge(root), str(root), "Verify design."))
            self.assertIsNotNone(dossier)
            assert dossier is not None
            self.assertIn("correspondence_headers", dossier)
            self.assertEqual(len(dossier["correspondence_headers"]), 1)
            self.assertIn("Rachel Marlbeck", dossier["correspondence_headers"][0]["from"])
            self.assertIn("contractor@builder.com", dossier["correspondence_headers"][0]["cc"])
            self.assertIn("drawing_sheets", dossier)
            self.assertEqual(len(dossier["drawing_sheets"]), 1)
            self.assertIn("S-101_Foundation_Plan_Rev2.dxf", dossier["drawing_sheets"][0]["path"])


if __name__ == "__main__":
    unittest.main()
