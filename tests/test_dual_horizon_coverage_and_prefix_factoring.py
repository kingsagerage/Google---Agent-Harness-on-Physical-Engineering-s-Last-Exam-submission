"""Unit tests for Theorems 98-100 harness mechanisms: Prefix-Factored Turn-0 Dossiers & Budget-Gated Anti-Satisficing Gate."""
from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from ple_coder.harness.agent import (
    PLECoderAgent,
    _bootstrap_workspace_dossier,
    _evaluate_stratum_coverage,
    _extract_workspace_strata,
)
from ple_coder.harness.llm_client import AgentAction, LLMClient
from ple_coder.protocol import LocalWorkspaceBridge, TaskMessage
from ple_coder.tree.registry import SkillTreeRegistry

TREE_PATH = Path(__file__).resolve().parents[1] / "ple_coder" / "leaves" / "tree.json"


class _ScriptedCaptureLLM(LLMClient):
    model = "mock-dual-horizon"

    def __init__(self, actions: list[AgentAction]) -> None:
        self._actions = actions
        self._i = 0
        self.snapshots: list[list[dict[str, Any]]] = []

    async def next_action(self, messages: list[dict[str, Any]]) -> AgentAction:
        self.snapshots.append([dict(m) for m in messages])
        if self._i >= len(self._actions):
            return AgentAction("finish", {"summary": "Final verified memo."})
        a = self._actions[self._i]
        self._i += 1
        return a


class TestDualHorizonCoverageAndPrefixFactoring(unittest.TestCase):
    def test_theorem99_prefix_factored_dossier_compresses_multi_folder_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "task.md").write_text("Verify structural design.", encoding="utf-8")
            subdirs = [
                "PackageA/00_Program",
                "PackageA/01_Geotech",
                "PackageA/02_Structural",
                "PackageA/03_Specifications",
                "PackageA/04_Materials",
                "PackageA/05_Field",
            ]
            for sd in subdirs:
                d = root / sd
                d.mkdir(parents=True, exist_ok=True)
                for j in range(4):
                    (d / f"document_{j:02d}_report.txt").write_text("sample", encoding="utf-8")

            dossier = asyncio.run(_bootstrap_workspace_dossier(LocalWorkspaceBridge(root), str(root), "Verify."))
            self.assertIsNotNone(dossier)
            assert dossier is not None
            # >15 files triggers Theorem 99 prefix-factored directory map!
            self.assertIn("files_by_dir", dossier)
            self.assertNotIn("files", dossier)
            self.assertEqual(dossier["file_count"], 25)
            # Verify substantial size savings vs flat path-dict representation
            grouped_len = len(json.dumps(dossier["files_by_dir"]))
            flat_repr = [{"path": f"{d}/{fn}", "bytes": 6} for d, fns in dossier["files_by_dir"].items() for fn in fns]
            flat_len = len(json.dumps(flat_repr))
            self.assertLess(grouped_len, flat_len * 0.65)

            strata = _extract_workspace_strata(dossier)
            self.assertEqual(len(strata), 6)
            cov, uncov = _evaluate_stratum_coverage(strata, ["PackageA/00_Program/document_00_report.txt", "02_Structural"])
            self.assertEqual(len(cov), 2)
            self.assertEqual(len(uncov), 4)

    def test_theorem98_anti_satisficing_gate_blocks_premature_finish_and_respects_reserve_horizon(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "task.md").write_text("Audit all project directories.", encoding="utf-8")
            for sd in ("00_Program", "01_Geotech", "02_Structural", "03_Specifications", "05_Field", "07_Correspondence"):
                d = root / sd
                d.mkdir()
                for j in range(3):
                    (d / f"{sd.lower()}_doc_{j}.txt").write_text(f"Data for {sd}", encoding="utf-8")

            # Case A: Ample remaining turns (max_steps=40, finish at turn 2 with only 1/6 dirs read) -> BLOCKS ONCE!
            actions_early = [
                AgentAction("read_file", {"path": str(root / "00_Program" / "00_program_doc_0.txt")}),
                AgentAction("finish", {"summary": "Premature finish after 1 dir."}),
                AgentAction("read_file", {"path": str(root / "01_Geotech" / "01_geotech_doc_0.txt")}),
                AgentAction("finish", {"summary": "Completed after additional review."}),
            ]
            llm_early = _ScriptedCaptureLLM(actions_early)
            agent_early = PLECoderAgent(
                SkillTreeRegistry.from_file(TREE_PATH),
                llm=llm_early,
                max_steps=40,
                require_post_write_audit=False,
                enforce_stratum_coverage=True,
            )
            res_early = asyncio.run(
                agent_early.solve(TaskMessage(session="early-sat", instruction="Audit.", workdir=str(root)), LocalWorkspaceBridge(root))
            )
            self.assertEqual(res_early.status, "completed")
            # Turn 2 finish MUST be blocked with Theorem 98 message; Turn 4 finish allowed (1-shot gate!)
            self.assertEqual(len(llm_early.snapshots), 4)
            obs2 = json.loads(llm_early.snapshots[2][-1]["content"])["observation"]
            self.assertFalse(obs2["ok"])
            self.assertIn("anti-satisficing coverage check (Theorem 98)", obs2["error"])
            self.assertIn("01_Geotech", obs2["error"])

            # Case B: Tight budget inside reserve horizon (max_steps=10 -> reserve=3, finish at turn 8 -> remaining=2 <= 3) -> MUST NOT BLOCK!
            actions_late = [AgentAction("read_file", {"path": str(root / "00_Program" / "00_program_doc_0.txt")})] * 7 + [
                AgentAction("finish", {"summary": "Late finish inside reserve horizon."})
            ]
            llm_late = _ScriptedCaptureLLM(actions_late)
            agent_late = PLECoderAgent(
                SkillTreeRegistry.from_file(TREE_PATH),
                llm=llm_late,
                max_steps=10,
                require_post_write_audit=False,
                enforce_stratum_coverage=True,
            )
            res_late = asyncio.run(
                agent_late.solve(TaskMessage(session="late-safe", instruction="Audit.", workdir=str(root)), LocalWorkspaceBridge(root))
            )
            self.assertEqual(res_late.status, "completed")
            self.assertEqual(len(llm_late.snapshots), 8)  # Zero extra blocks inside reserve horizon!


if __name__ == "__main__":
    unittest.main()
