"""Unit tests for Iterations 55-57 (Theorems 75-77): Progressive MCP, Ephemeral Vision & Full-Format Schema Parity."""

from __future__ import annotations

import asyncio
import json
import struct
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path
from typing import Any

from ple_coder.harness.agent import (
    PLECoderAgent,
    _audit_archive_and_templates_via_bridge,
    _bootstrap_workspace_dossier,
    _compact_messages_for_llm,
    _format_compact_mcp_catalog,
    _format_mcp_namespace_summary,
    _has_deferral_language,
    _resolve_visual_tile_crop,
    _suggest_mcp_tools,
)
from ple_coder.harness.llm_client import (
    AgentAction,
    OpenAICompatibleLLMClient,
    ScriptedMockLLMClient,
    build_openai_request_body,
)
from ple_coder.protocol import LocalWorkspaceBridge, TaskMessage
from ple_coder.sleep.theory_metrics import (
    ephemeral_vision_savings,
    mcp_catalog_reachability,
    nyquist_visual_tiling_grid,
    schema_parity_parseability_lift,
)
from ple_coder.tree.registry import SkillTreeRegistry


def _make_minimal_png(width: int = 16, height: int = 16) -> bytes:
    """Create a valid RGB PNG image without external dependencies."""
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw_rows = b"".join(b"\x00" + (b"\x20\x60\xc0" * width) for _ in range(height))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw_rows))
        + chunk(b"IEND", b"")
    )


class _RecordingMockLLM(ScriptedMockLLMClient):
    """Captures every prompt_messages snapshot sent to next_action."""

    def __init__(self, actions: list[AgentAction]) -> None:
        super().__init__(actions)
        self.seen_prompts: list[list[dict[str, Any]]] = []

    async def next_action(self, messages: list[dict[str, Any]]) -> AgentAction:
        self.seen_prompts.append(list(messages))
        return await super().next_action(messages)


class TestIterations55To57(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        tree_path = Path(__file__).resolve().parents[1] / "ple_coder" / "leaves" / "tree.json"
        cls.registry = SkillTreeRegistry.from_file(tree_path)

    def test_theorem_75_progressive_mcp_catalog_and_suggestions(self) -> None:
        # 60-tool gateway where mail/rfi tools sit AFTER index 40 (previously truncated!)
        tools = [
            {
                "name": f"calendar_v2_op_{i:02d}",
                "description": f"Calendar operation number {i} with verbose docs.",
                "inputSchema": {"type": "object", "properties": {"date": {"type": "string"}}, "required": ["date"]},
            }
            for i in range(45)
        ] + [
            {
                "name": "mail_search_messages",
                "description": "Search project email threads by keyword or sender.",
                "inputSchema": {
                    "type": "object",
                    "properties": {"query": {"type": "string"}, "folder": {"type": "string"}},
                    "required": ["query"],
                },
            },
            {
                "name": "rfi_list_items",
                "description": "List open and closed project RFIs.",
                "inputSchema": {"type": "object", "properties": {"status": {"type": "string"}}},
            },
        ]
        compact = _format_compact_mcp_catalog(tools, max_tools=150)
        self.assertEqual(len(compact), 47)
        names = [t["name"] for t in compact]
        self.assertIn("mail_search_messages", names)
        self.assertIn("rfi_list_items", names)
        mail_entry = next(t for t in compact if t["name"] == "mail_search_messages")
        self.assertEqual(mail_entry.get("req"), ["query"])
        self.assertIn("folder", mail_entry.get("opt", []))

        # Hallucinated tool name from real fill-compaction-acceptance run -> recovers real mail tool!
        sugg = _suggest_mcp_tools("gmail_v2_search_threads", tools, top_k=5)
        self.assertTrue(any(s["name"] == "mail_search_messages" for s in sugg), sugg)

        metrics = mcp_catalog_reachability(num_tools=47, full_schema_bytes=1200, compact_index_bytes=90, obs_cap_bytes=12000)
        self.assertLess(metrics["rho_flat"], 0.30)
        self.assertEqual(metrics["rho_progressive"], 1.0)
        self.assertGreater(metrics["compression_ratio"], 12.0)

    def test_theorem_76_ephemeral_multimodal_vision_and_compaction(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            img_path = root / "drawing_S101.png"
            img_path.write_bytes(_make_minimal_png(40, 40))

            llm = _RecordingMockLLM(
                [
                    AgentAction(
                        action="inspect_visual",
                        args={"path": "drawing_S101.png", "crop": [0.5, 0.5, 1.0, 1.0]},
                    ),
                    AgentAction(action="read_file", args={"path": "notes.txt"}),
                    AgentAction(action="finish", args={"summary": "Visually verified S-101 revision block."}),
                ]
            )
            (root / "notes.txt").write_text("S-101 Rev.2 verified 12/12/2025.", encoding="utf-8")

            agent = PLECoderAgent(registry=self.registry, llm=llm, max_steps=6, require_post_write_audit=False)
            task = TaskMessage(
                session="vision-test",
                instruction="Inspect drawing_S101.png visually.",
                workdir=str(root),
            )
            res = asyncio.run(agent.solve(task=task, bridge=LocalWorkspaceBridge(root)))
            self.assertEqual(res.status, "completed")
            # Prompt 1 (turn 2, right after inspect_visual) MUST contain the active image_url block
            p_after_vis = llm.seen_prompts[1]
            self.assertIsInstance(p_after_vis[-1]["content"], list)
            self.assertTrue(any(b.get("type") == "image_url" for b in p_after_vis[-1]["content"]))
            # Prompt 2 (turn 3, after read_file) MUST have compacted the old image_url into a text receipt (W_img=1)!
            p_next = llm.seen_prompts[2]
            has_any_img = any(
                isinstance(m.get("content"), list)
                and any(isinstance(b, dict) and b.get("type") == "image_url" for b in m["content"])
                for m in p_next
            )
            self.assertFalse(has_any_img, "Older image_url must be compacted on the very next turn (Theorem 76)")

            # Verify Claude, Argon, and Gemma request builders & TPM token estimator handle multimodal messages cleanly
            claude_body = build_openai_request_body("google-cloud/claude-opus-5-5", p_after_vis, use_native_tools=True)
            self.assertIn("messages", claude_body)
            gemma_client = OpenAICompatibleLLMClient("http://localhost:9999/v1", "gemini/gemma-4-26b-a4b-it", "k")
            est = gemma_client._estimate_request_tokens(p_after_vis, len(json.dumps(p_after_vis).encode("utf-8")))
            self.assertLess(est, 6000)

        vis_m = ephemeral_vision_savings(num_views=4, horizon_steps=80, tokens_per_image=1000, crop_area_fraction=0.09)
        self.assertGreater(vis_m["savings_factor"], 30.0)
        self.assertAlmostEqual(vis_m["dpi_gain"], 1.0 / 0.3, places=2)

    def test_theorem_77_full_format_csv_json_schema_parity_and_anti_placeholder(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "templates").mkdir()
            (root / "output").mkdir()
            (root / "templates" / "foundation_geometry_template.json").write_text(
                json.dumps(
                    {
                        "project_id": "EXAMPLE",
                        "pads": [{"pad_id": "P1", "system": "SPREAD", "width_ft": 10.0, "settlement_in": 0.5}],
                    }
                ),
                encoding="utf-8",
            )
            (root / "templates" / "schedule_template.csv").write_text(
                "item_id,load_kips,capacity_kips,dcr\nITEM-1,,,\n",
                encoding="utf-8",
            )

            bridge = LocalWorkspaceBridge(root)
            dossier = asyncio.run(_bootstrap_workspace_dossier(bridge, str(root), "Fill templates."))
            self.assertIsNotNone(dossier)
            assert dossier is not None
            self.assertIn("foundation_geometry_template.json", dossier["template_schemas"])
            self.assertIn("schedule_template.csv", dossier["template_schemas"])
            self.assertEqual(
                dossier["template_schemas"]["schedule_template.csv"]["columns"],
                ["item_id", "load_kips", "capacity_kips", "dcr"],
            )

            # Bad submission: renamed JSON nested keys & missing CSV 'dcr' column
            zpath = root / "output" / "submission.zip"
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr(
                    "foundation_geometry.json",
                    json.dumps({"project_id": "CR-1", "pads": [{"pad": "P1", "B_in": 150}]}),
                )
                zf.writestr("schedule.csv", "item_id,load_kips,capacity_kips\nITEM-1,50,100\n")

            bad_issues = asyncio.run(
                _audit_archive_and_templates_via_bridge(bridge, [str(zpath)], [str(root / "output")])
            )
            self.assertTrue(any("JSON template item schema mismatch" in i for i in bad_issues), bad_issues)
            self.assertTrue(any("CSV template header mismatch" in i for i in bad_issues), bad_issues)

            # Good submission: matching exact schema keys & columns -> 0 issues
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr(
                    "foundation_geometry.json",
                    json.dumps(
                        {
                            "project_id": "CR-1",
                            "pads": [{"pad_id": "P1", "system": "SPREAD", "width_ft": 12.5, "settlement_in": 0.45}],
                        }
                    ),
                )
                zf.writestr("schedule.csv", "item_id,load_kips,capacity_kips,dcr\nITEM-1,50,100,0.50\n")

            clean_issues = asyncio.run(
                _audit_archive_and_templates_via_bridge(bridge, [str(zpath)], [str(root / "output")])
            )
            self.assertEqual(clean_issues, [])

        # Anti-placeholder guard catches exact data-hall-device-takeoff admission
        self.assertTrue(
            _has_deferral_language("Due to the lack of visual access to the drawings, placeholder quantities were used.")
        )
        self.assertFalse(_has_deferral_language("All 22 feeders verified via inspect_visual and NEC tables."))

        sp = schema_parity_parseability_lift(num_keys=20, drift_prob=0.08, repair_efficacy=0.85)
        self.assertGreater(sp["multiplicative_ratio"], 4.0)

    def test_theorem_78_multiscale_visual_tiling_and_zero_count_gate(self) -> None:
        # Overlapping 2x2 tile shorthand & title_block shorthand
        self.assertEqual(_resolve_visual_tile_crop("2x2:1", None), [0.0, 0.0, 0.55, 0.55])
        self.assertEqual(_resolve_visual_tile_crop("2x2:4", None), [0.45, 0.45, 1.0, 1.0])
        self.assertEqual(_resolve_visual_tile_crop("title_block", None), [0.65, 0.70, 1.0, 1.0])

        # Nyquist math evaluator: 4800px sheet capped at 1536px -> g* = 3 restores >= 12px legibility, 0 split with overlap
        nyq = nyquist_visual_tiling_grid(orig_dim=4800, max_dim=1536, native_symbol_px=18.0, min_legible_px=12.0, overlap_delta=0.05)
        self.assertGreater(nyq["downscale_factor"], 3.0)
        self.assertLess(nyq["fullpage_symbol_px"], 6.0)
        self.assertEqual(nyq["min_grid_order"], 3.0)
        self.assertGreaterEqual(nyq["tile_symbol_px"], 12.0)
        self.assertEqual(nyq["p_split_with_overlap"], 0.0)

        # End-to-end zero-count gate: high-res drawing downscaled >= 1.5x -> blocks zero-device finish until zoomed tile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # 600x400 image viewed at max_dim=256 -> downscale_factor = 600/256 = 2.34x >= 1.5x!
            (root / "plan_E201.png").write_bytes(_make_minimal_png(600, 400))
            llm = _RecordingMockLLM(
                [
                    AgentAction(action="inspect_visual", args={"path": "plan_E201.png", "max_dim": 256}),
                    AgentAction(
                        action="finish",
                        args={"summary": "After review of plan_E201, no electrical devices were identified; all quantities are zero."},
                    ),
                    AgentAction(action="inspect_visual", args={"path": "plan_E201.png", "tile": "2x2:1", "max_dim": 256}),
                    AgentAction(
                        action="finish",
                        args={"summary": "Zoomed 2x2 quadrants inspected; counted 14 receptacles and 4 panels."},
                    ),
                ]
            )
            agent = PLECoderAgent(registry=self.registry, llm=llm, max_steps=8, require_post_write_audit=False)
            task = TaskMessage(session="nyquist-test", instruction="Inspect plan_E201.png.", workdir=str(root))
            res = asyncio.run(agent.solve(task=task, bridge=LocalWorkspaceBridge(root)))
            self.assertEqual(res.status, "completed")
            finish_steps = [s for s in res.trace.steps if s.action == "finish"]
            self.assertEqual(len(finish_steps), 2)
            self.assertFalse(finish_steps[0].ok)
            self.assertTrue(finish_steps[1].ok)

    def test_duplicate_visual_loop_guard_blocks_third_repeat(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "plan_E001.png").write_bytes(_make_minimal_png(600, 400))
            llm = _RecordingMockLLM(
                [
                    AgentAction(action="inspect_visual", args={"path": "plan_E001.png", "tile": "2x2:1", "max_dim": 256}),
                    AgentAction(action="inspect_visual", args={"path": "plan_E001.png", "tile": "2x2:1", "max_dim": 256}),
                    AgentAction(action="inspect_visual", args={"path": "plan_E001.png", "tile": "2x2:1", "max_dim": 256}),
                    AgentAction(action="finish", args={"summary": "Stopped looping and finalized takeoff."}),
                ]
            )
            agent = PLECoderAgent(registry=self.registry, llm=llm, max_steps=6, require_post_write_audit=False)
            task = TaskMessage(session="vis-loop-test", instruction="Inspect plan_E001.png.", workdir=str(root))
            res = asyncio.run(agent.solve(task=task, bridge=LocalWorkspaceBridge(root)))
            self.assertEqual(res.status, "completed")
            vis_steps = [s for s in res.trace.steps if s.action == "inspect_visual"]
            self.assertEqual([s.ok for s in vis_steps], [True, True, False])

    def test_turn0_mcp_namespace_summary_prevents_context_dilution(self) -> None:
        tools = (
            [{"name": f"calendar_op_{i}", "description": "Cal"} for i in range(40)]
            + [{"name": f"mail_op_{i}", "description": "Mail"} for i in range(15)]
            + [{"name": f"rfi_op_{i}", "description": "RFI"} for i in range(8)]
        )
        summary = _format_mcp_namespace_summary(tools)
        self.assertEqual(summary["total_tools"], 63)
        self.assertEqual(summary["namespaces"], {"calendar": 40, "mail": 15, "rfi": 8})
        # Ultra-compact: < 300 bytes for 63 tools vs ~15 KB flat catalog!
        self.assertLess(len(json.dumps(summary)), 300)


if __name__ == "__main__":
    unittest.main()
