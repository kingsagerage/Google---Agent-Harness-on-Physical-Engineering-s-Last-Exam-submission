"""End-to-end integration test for Option 1 Wake-Sleep iteration cycle."""

from __future__ import annotations

import asyncio
import tempfile
import unittest
from pathlib import Path

from ple_coder.harness.agent import PLECoderAgent
from ple_coder.harness.llm_client import AgentAction, ScriptedMockLLMClient
from ple_coder.protocol import LocalWorkspaceBridge, TaskMessage
from ple_coder.sleep.sleep_engine import SleepEngine
from ple_coder.tree.registry import SkillTreeRegistry
from ple_coder.tree.schema import SkillNode

TREE_PATH = Path(__file__).resolve().parent.parent / "ple_coder" / "leaves" / "tree.json"

REPEATED_HELPER_SCRIPT = """def pipe_velocity_m_s(flow_m3_s: float, diameter_m: float) -> float:
    area = 3.141592653589793 * (diameter_m / 2.0) ** 2
    return flow_m3_s / area
"""


class TestWakeSleepCycle(unittest.TestCase):
    def test_end_to_end_wake_to_sleep_credit_mining_shaping_and_mdl_gate(self) -> None:
        registry = SkillTreeRegistry.from_file(TREE_PATH)
        traces = []

        for idx in (1, 2):
            with tempfile.TemporaryDirectory() as tmp:
                bridge = LocalWorkspaceBridge(tmp)
                scripted_llm = ScriptedMockLLMClient(
                    [
                        AgentAction("tree_inspect", {"node_id": "domains"}),
                        AgentAction("tree_inspect", {"node_id": "domains.electrical"}),
                        AgentAction(
                            "leaf_run",
                            {
                                "leaf_id": "domains.electrical.voltage_drop",
                                "leaf_args": {
                                    "current_a": 30.0 + idx * 5.0,
                                    "one_way_length_m": 25.0,
                                    "conductor_area_mm2": 10.0,
                                    "system_voltage_v": 240.0,
                                    "phases": 1,
                                },
                            },
                        ),
                        AgentAction(
                            "write_file",
                            {"path": "helpers/hydraulics.py", "content": REPEATED_HELPER_SCRIPT},
                        ),
                        AgentAction("finish", {"summary": f"Solved mock task {idx}."}),
                    ]
                )
                agent = PLECoderAgent(registry=registry, llm=scripted_llm)
                task = TaskMessage(
                    session=f"sess-{idx}",
                    instruction=f"Verify voltage drop and compute pipe velocity for project {idx}.",
                    workdir=tmp,
                )
                result = asyncio.run(agent.solve(task=task, bridge=bridge, task_id=f"dev-{idx}"))
                self.assertEqual(result.status, "completed")
                # Simulate verifier reward S_x = 1, U_x = 0.85
                result.trace.safety_gate_passed = True
                result.trace.economic_utility = 0.85
                traces.append(result.trace)

        engine = SleepEngine(b_max=5, target_group_size=3, complexity_scale=1e-4)
        evolved_tree, report = engine.run_sleep_cycle(registry.tree, traces)

        # 1. Credit assignment backpropagated up root -> domains -> domains.electrical -> voltage_drop
        self.assertEqual(evolved_tree.get("domains.electrical.voltage_drop").stats.visits, 2)
        self.assertAlmostEqual(evolved_tree.get("domains.electrical.voltage_drop").stats.mean_reward, 0.85)
        self.assertEqual(evolved_tree.get("root").stats.visits, 2)

        # 2. Abstraction miner detected the repeated pipe_velocity_m_s helper across both tasks
        self.assertEqual(len(report.abstraction_candidates), 1)
        cand = report.abstraction_candidates[0]
        self.assertEqual(cand.function_name, "pipe_velocity_m_s")
        self.assertEqual(cand.occurrences, 2)

        # 3. Tree shaping (Theorem 1) automatically splits an overloaded 7-child branch to b <= 5
        bloated = evolved_tree.clone()
        for k in range(6):
            nid = f"shared.extra_{k}"
            bloated.nodes[nid] = SkillNode(
                node_id=nid,
                kind="leaf",
                title=f"Extra Leaf {k}",
                summary="Synthetic leaf for shaping test.",
                parent_id="shared",
                callable_path="ple_coder.leaves.shared.unit_converter:run",
                tags=["misc"],
            )
            bloated.nodes["shared"].children.append(nid)
        self.assertGreater(bloated.max_branching_factor(), 5)

        shaped_tree, shaped_ids = engine.shape_tree(bloated)
        self.assertIn("shared", shaped_ids)
        self.assertLessEqual(shaped_tree.max_branching_factor(), 5)

        # 4. Theorem 3 MDL gate commits a genuinely beneficial leaf and rejects a useless one
        new_leaf = SkillNode(
            node_id="domains.electrical.feeder_helper",
            kind="leaf",
            title="Feeder Helper",
            summary="Promoted deterministic helper.",
            parent_id="domains.electrical",
            callable_path="ple_coder.leaves.electrical.voltage_drop:run",
        )
        candidate_tree = engine.propose_add_leaf(evolved_tree, "domains.electrical", new_leaf)

        kept_good, dec_good = engine.commit_or_reject_mutation(
            current_tree=evolved_tree,
            candidate_tree=candidate_tree,
            rewards_current=[0.50, 0.55, 0.60, 0.50, 0.55],
            rewards_candidate=[0.80, 0.85, 0.80, 0.75, 0.80],
        )
        self.assertTrue(dec_good.accepted)
        self.assertIn("domains.electrical.feeder_helper", kept_good.nodes)

        kept_bad, dec_bad = engine.commit_or_reject_mutation(
            current_tree=evolved_tree,
            candidate_tree=candidate_tree,
            rewards_current=[0.80, 0.80, 0.80, 0.80, 0.80],
            rewards_candidate=[0.80, 0.80, 0.80, 0.80, 0.80],
        )
        self.assertFalse(dec_bad.accepted)
        self.assertNotIn("domains.electrical.feeder_helper", kept_bad.nodes)


if __name__ == "__main__":
    unittest.main()
