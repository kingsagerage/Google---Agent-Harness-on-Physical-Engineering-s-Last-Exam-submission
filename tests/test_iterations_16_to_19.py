"""Unit tests for Iterations 16-19 (Theorems 41-52)."""

from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from ple_coder.harness.agent import (
    PLECoderAgent,
    _audit_archive_and_templates_via_bridge,
    _bootstrap_workspace_dossier,
    _compact_messages_for_llm,
    _extract_numeric_fact_lines,
)
from ple_coder.harness.llm_client import (
    AgentAction,
    ScriptedMockLLMClient,
    build_openai_request_body,
    parse_openai_message_to_action,
)
from ple_coder.protocol import LocalWorkspaceBridge, TaskMessage
from ple_coder.sleep.theory_metrics import (
    native_tool_call_parse_gain,
    prompt_cache_cost_reduction,
    turn0_dossier_savings,
)
from ple_coder.tree.registry import SkillTreeRegistry
from ple_coder.tree.schema import SkillTree

try:
    import openpyxl

    HAS_OPENPYXL = True
except Exception:
    HAS_OPENPYXL = False


class TestIterations16To19(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        tree_path = Path(__file__).resolve().parents[1] / "ple_coder" / "leaves" / "tree.json"
        cls.registry = SkillTreeRegistry.from_file(tree_path)
        cls.tree = cls.registry.tree

    def test_tree_21_leaves_and_branching_cap(self) -> None:
        leaves = [n for n in self.tree.nodes.values() if n.kind == "leaf"]
        self.assertGreaterEqual(len(leaves), 21)
        for node in self.tree.nodes.values():
            if node.kind == "branch":
                self.assertLessEqual(len(node.children), 5, f"Branch {node.node_id} exceeds b_max=5")
        self.assertGreaterEqual(len(self.tree.nodes["domains.mechanical"].children), 3)
        self.assertGreaterEqual(len(self.tree.nodes["domains.electrical"].children), 3)
        self.assertGreaterEqual(len(self.tree.nodes["domains.structural"].children), 3)
        self.assertGreaterEqual(len(self.tree.nodes["domains.civil"].children), 4)

    def test_theorem_41_to_43_openai_shaping_and_native_tool_calls(self) -> None:
        msgs = [
            {"role": "system", "content": "System prompt"},
            {"role": "user", "content": "Solve task"},
        ]
        # Claude Opus 5.5: omits temperature, adds cache_control & tools & max_tokens=16384
        claude_body = build_openai_request_body("google-cloud/claude-opus-5-5", msgs)
        self.assertNotIn("temperature", claude_body)
        self.assertNotIn("response_format", claude_body)
        self.assertEqual(claude_body["max_tokens"], 32000)
        self.assertIn("tools", claude_body)
        self.assertEqual(claude_body["messages"][0]["content"][0]["cache_control"], {"type": "ephemeral"})
        self.assertEqual(claude_body["messages"][-1]["content"][0]["cache_control"], {"type": "ephemeral"})

        # Gemini 4 Argon: has temperature=0, no thinkingBudget, JSON mode by default
        argon_body = build_openai_request_body("google-cloud/gemini-4-argon", msgs, use_native_tools=False)
        self.assertEqual(argon_body["temperature"], 0.0)
        self.assertNotIn("thinkingBudget", argon_body)
        self.assertEqual(argon_body["response_format"], {"type": "json_object"})

        # Native tool_calls parser (Theorem 41)
        tc_msg = {
            "role": "assistant",
            "content": "Checking flushing velocity",
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {
                        "name": "leaf_run",
                        "arguments": json.dumps({"leaf_id": "domains.mechanical.pipe_flushing_velocity", "leaf_args": {"pipe_id_m": 0.15, "flow_m3_s": 0.04}}),
                    },
                }
            ],
        }
        act = parse_openai_message_to_action(tc_msg)
        self.assertEqual(act.action, "leaf_run")
        self.assertEqual(act.args["leaf_id"], "domains.mechanical.pipe_flushing_velocity")
        self.assertEqual(act.thought, "Checking flushing velocity")

    def test_theorem_44_to_46_turn0_dossier_bootstrap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project").mkdir()
            (root / "templates").mkdir()
            (root / "output").mkdir()
            (root / "task.md").write_text(
                "# Task\nWrite your final submission to `output/submission.zip`.\n",
                encoding="utf-8",
            )
            (root / "project" / "spec.txt").write_text("Design wind speed: 120 mph\n", encoding="utf-8")
            if HAS_OPENPYXL:
                wb = openpyxl.Workbook()
                ws = wb.active
                ws.title = "Summary"
                ws.append(["Zone", "Deck_Type", "Max_DCR", "Cost_USD"])
                wb.save(root / "templates" / "design_template.xlsx")

            bridge = LocalWorkspaceBridge(root)
            dossier = asyncio.run(_bootstrap_workspace_dossier(bridge, str(root), "Read task.md"))
            self.assertIsNotNone(dossier)
            assert dossier is not None
            self.assertIn("output/submission.zip", dossier["task_md"])
            paths = [f["path"] for f in dossier["files"]]
            self.assertIn("project/spec.txt", paths)
            if HAS_OPENPYXL:
                self.assertIn("design_template.xlsx", dossier["template_schemas"])
                self.assertEqual(
                    dossier["template_schemas"]["design_template.xlsx"]["Summary"],
                    ["Zone", "Deck_Type", "Max_DCR", "Cost_USD"],
                )

    def test_theorem_47_numeric_preserving_compaction(self) -> None:
        long_doc = (
            "General administrative overview of the engineering facility and contracting terms.\n" * 10
            + "Design Wind Pressure: 42.5 psf\n"
            + "Allowable Drift Limit: 1.25 in per ASCE 7-22\n"
            + "Cooling Water Min Velocity = 5.0 fps\n"
            + "More prose text without numbers.\n" * 15
        )
        facts = _extract_numeric_fact_lines(long_doc, max_lines=12)
        joined = " | ".join(facts)
        self.assertIn("42.5 psf", joined)
        self.assertIn("ASCE 7-22", joined)
        self.assertIn("5.0 fps", joined)

        msgs: list[dict[str, str]] = [
            {"role": "system", "content": "sys"},
            {"role": "user", "content": "init"},
            {"role": "assistant", "content": "read"},
            {"role": "user", "content": json.dumps({"observation": {"ok": True, "path": "project/spec.pdf", "content": long_doc}})},
        ]
        for i in range(10):
            msgs.append({"role": "assistant", "content": f"step {i}"})
            msgs.append({"role": "user", "content": json.dumps({"observation": {"ok": True, "stdout": f"ok {i}"}})})
        compacted = _compact_messages_for_llm(msgs, keep_recent_obs=8)
        old_obs = json.loads(compacted[3]["content"])["observation"]
        self.assertTrue(old_obs["compacted"])
        self.assertIn("numeric_facts", old_obs)
        self.assertTrue(any("42.5 psf" in f for f in old_obs["numeric_facts"]))

    @unittest.skipUnless(HAS_OPENPYXL, "openpyxl required for Theorem 48 test")
    def test_theorem_48_template_header_preservation_audit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "templates").mkdir()
            (root / "output").mkdir()
            tpl_wb = openpyxl.Workbook()
            ws = tpl_wb.active
            ws.title = "Zone_Design"
            ws.append(["Zone_ID", "Deck_Profile", "Gage", "Bending_DCR", "Cost_USD"])
            ws2 = tpl_wb.create_sheet("Summary")
            ws2.append(["Metric", "Value", "Units"])
            tpl_wb.save(root / "templates" / "deck_template.xlsx")

            # Build bad output that drops Summary sheet and renames Zone_Design headers
            bad_xlsx = root / "bad_deck.xlsx"
            bad_wb = openpyxl.Workbook()
            bws = bad_wb.active
            bws.title = "Zone_Design"
            bws.append(["ColA", "ColB", "ColC", "ColD", "ColE"])
            bws.append(["Z1", "1.5B", 20, 0.72, 12500])
            bad_wb.save(bad_xlsx)

            bad_zip = root / "output" / "submission.zip"
            with zipfile.ZipFile(bad_zip, "w") as zf:
                zf.write(bad_xlsx, arcname="deck.xlsx")

            bridge = LocalWorkspaceBridge(root)
            issues = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(bad_zip)],
                    output_dirs=[str(root / "output")],
                )
            )
            joined = " ; ".join(issues)
            self.assertIn("missing sheet(s)", joined)
            self.assertIn("template header schema violated", joined)

            # Now build a compliant output preserving both sheets and headers
            good_xlsx = root / "good_deck.xlsx"
            good_wb = openpyxl.Workbook()
            gws = good_wb.active
            gws.title = "Zone_Design"
            gws.append(["Zone_ID", "Deck_Profile", "Gage", "Bending_DCR", "Cost_USD"])
            gws.append(["Z1", "1.5B20", 20, 0.72, 12500])
            gws2 = good_wb.create_sheet("Summary")
            gws2.append(["Metric", "Value", "Units"])
            gws2.append(["Total Cost", 12500, "USD"])
            good_wb.save(good_xlsx)
            with zipfile.ZipFile(bad_zip, "w") as zf:
                zf.write(good_xlsx, arcname="deck.xlsx")

            clean_issues = asyncio.run(
                _audit_archive_and_templates_via_bridge(
                    bridge=bridge,
                    zip_paths=[str(bad_zip)],
                    output_dirs=[str(root / "output")],
                )
            )
            self.assertEqual(clean_issues, [])

    def test_theorem_49_spillway_hydraulics(self) -> None:
        res = self.registry.run_leaf(
            "domains.civil.spillway_hydraulics",
            {
                "weir_length_m": 20.0,
                "design_head_m": 1.5,
                "peak_inflow_m3_s": 55.0,
                "crest_height_above_weir_m": 2.1,
            },
        )
        self.assertTrue(res.ok, res.error)
        self.assertAlmostEqual(res.output["discharge_capacity_m3_s"], 1.70 * 20.0 * (1.5 ** 1.5), places=4)
        self.assertTrue(res.output["all_checks_passed"])

    def test_theorem_50_earthwork_compaction(self) -> None:
        res = self.registry.run_leaf(
            "domains.civil.earthwork_compaction",
            {
                "field_dry_density": 122.0,
                "max_dry_density": 126.0,
                "field_moisture_pct": 11.4,
                "optimum_moisture_pct": 12.0,
                "min_relative_compaction_pct": 95.0,
            },
        )
        self.assertTrue(res.ok, res.error)
        self.assertAlmostEqual(res.output["relative_compaction_pct"], 100.0 * 122.0 / 126.0, places=4)
        self.assertTrue(res.output["all_checks_passed"])

    def test_theorem_51_pipe_flushing_velocity(self) -> None:
        res = self.registry.run_leaf(
            "domains.mechanical.pipe_flushing_velocity",
            {
                "pipe_id_m": 0.154,
                "flow_m3_s": 0.038,
                "min_velocity_m_s": 1.5,
                "pipe_length_m": 120.0,
            },
        )
        self.assertTrue(res.ok, res.error)
        self.assertGreater(res.output["velocity_m_s"], 2.0)
        self.assertGreater(res.output["reynolds_number"], 100_000.0)
        self.assertTrue(res.output["all_checks_passed"])

    def test_theorem_52_feeder_capacity_check(self) -> None:
        res = self.registry.run_leaf(
            "domains.electrical.feeder_capacity_check",
            {
                "active_power_kw": 2000.0,
                "system_voltage_kv": 12.47,
                "feeder_resistance_ohm": 1.2,
                "feeder_reactance_ohm": 0.8,
                "feeder_rated_ampacity_a": 400.0,
                "existing_load_kw": 300.0,
                "max_voltage_rise_pct": 3.0,
            },
        )
        self.assertTrue(res.ok, res.error)
        self.assertLess(res.output["voltage_rise_pct"], 3.0)
        self.assertTrue(res.output["all_checks_passed"])

    def test_theory_metric_evaluators_41_44(self) -> None:
        g = native_tool_call_parse_gain(script_lines=120)
        self.assertGreater(g["reliability_gain"], 0.30)
        c = prompt_cache_cost_reduction(cached_fraction=0.68, cache_read_multiplier=0.10)
        self.assertAlmostEqual(c, 0.612, places=3)
        d = turn0_dossier_savings(
            discovery_turns_saved=4,
            mean_llm_turn_sec=4.0,
            bootstrap_sec=0.4,
            base_prompt_tokens=2000.0,
            mean_disc_obs_tokens=500.0,
        )
        self.assertGreater(d["time_saved_sec"], 10.0)
        self.assertGreater(d["tokens_saved"], 8000)


if __name__ == "__main__":
    unittest.main()
