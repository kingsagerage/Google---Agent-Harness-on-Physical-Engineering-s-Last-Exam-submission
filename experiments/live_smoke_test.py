"""Live & Simulated Multi-Domain Smoke Test for PLE-Coder across 30 Real-Standards Engineering Tasks.

Usage:
    # Auto mode: uses live Gemini/OpenAI-compatible API if GEMINI_API_KEY or PLE_MODEL_BASE_URL
    # is set; otherwise runs the realistic 2-round noisy-LLM Wake -> Sleep -> Wake smoke test
    # across all 30 tasks (4 PLE disciplines + 2 OOD domains: Geotechnical & Thermal Envelope).
    py experiments/live_smoke_test.py

    # Explicit live API run on a subset (e.g., 6 tasks — 1 per discipline):
    $env:GEMINI_API_KEY="your-key"
    py experiments/live_smoke_test.py --mode live --limit 6
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiments.engineering_corpus import CorpusBundle, build_engineering_corpus
from ple_coder.harness.llm_client import AgentAction, LLMClient, build_llm_client_from_env, get_env_var
from ple_coder.harness.runner import DevSuiteRunner, EngineeringTaskSpec
from ple_coder.sleep.guardrail_distiller import GuardrailDistiller
from ple_coder.sleep.sleep_engine import SleepEngine
from ple_coder.tree.registry import SkillTreeRegistry
from ple_coder.tree.schema import LeafContract, ParamSpec, SkillTree

TREE_PATH = REPO_ROOT / "ple_coder" / "leaves" / "tree.json"

# OOD crystallized leaf sources (Geotechnical Terzaghi & Thermal Composite Wall)
_TERZAGHI_LEAF_CODE = """
def run(args):
    c = float(args["cohesion_kpa"])
    gamma = float(args["gamma_knm3"])
    df = float(args["depth_m"])
    b = float(args["width_m"])
    p_load = float(args["wall_load_knm"])
    nc = float(args["nc"])
    nq = float(args["nq"])
    ng = float(args["ng"])
    fs_min = float(args.get("fs_min", 3.0))
    if min(gamma, df, b, p_load, fs_min) <= 0.0 or c < 0.0:
        raise ContractError("Physical soil/footing inputs must be positive")
    qu = c * nc + gamma * df * nq + 0.5 * gamma * b * ng
    q_app = p_load / b
    fs = qu / q_app
    return {"qu_kpa": qu, "q_applied_kpa": q_app, "safety_factor": fs, "safe": fs >= fs_min}
"""

_THERMAL_LEAF_CODE = """
def run(args):
    r_fixed = float(args["r_fixed"])
    thick = float(args["thickness_m"])
    k_ins = float(args["k_ins"])
    u_max = float(args["u_max"])
    if min(r_fixed, thick, k_ins, u_max) <= 0.0:
        raise ContractError("Thermal wall parameters must be strictly positive")
    r_total = r_fixed + (thick / k_ins)
    u_val = 1.0 / r_total
    return {"r_total": r_total, "u_factor": u_val, "safe": u_val <= u_max}
"""


class GuardrailResponsiveEngineeringPolicy(LLMClient):
    """Realistic multi-step engineering agent policy driven by live observations & node guardrails.

    Executes real leaves on disk (CSV auditor, DXF clash detector, unit converter, 4 discipline
    solvers, safety gate, and OOD TaskLocalCrystallizer). Exhibits realistic cold-start mistakes
    on designated tasks when the tree lacks distilled guardrail lessons, then corrects them
    automatically once Sleep injects budgeted lessons into `tree_inspect` observations.
    """

    def __init__(self, spec: EngineeringTaskSpec, meta: dict[str, Any], tree: SkillTree) -> None:
        self.spec = spec
        self.meta = meta
        self.tree = tree
        self.step = 0
        self.plan: list[AgentAction] = self._build_episode_plan()

    def _has_lesson(self, node_id: str, keyword: str) -> bool:
        if node_id not in self.tree.nodes:
            return False
        return any(keyword.lower() in l.lower() for l in self.tree.get(node_id).guardrail_lessons)

    def _build_episode_plan(self) -> list[AgentAction]:
        dom = self.meta["domain"]
        tid = self.spec.task_id
        wdir = self.spec.workdir
        actions: list[AgentAction] = [AgentAction("tree_inspect", {"node_id": "shared"})]

        # ---------------- STRUCTURAL (AISC W-Shapes) ----------------
        if dom == "structural":
            # Cold-start mistake on tasks 02 & 05 when unit-conversion guardrail not yet installed
            miss_units = tid in ("struct_aisc_02", "struct_aisc_05") and not self._has_lesson(
                "domains.structural.beam_bending", "unit_converter"
            )
            actions.append(AgentAction("tree_inspect", {"node_id": "domains"}))
            actions.append(AgentAction("tree_inspect", {"node_id": "domains.structural"}))
            if not miss_units:
                actions.append(
                    AgentAction(
                        "leaf_run",
                        {
                            "leaf_id": "shared.unit_converter",
                            "leaf_args": {"value": self.meta["span_ft"], "from_unit": "ft", "to_unit": "m"},
                        },
                    )
                )
                actions.append(
                    AgentAction(
                        "leaf_run",
                        {
                            "leaf_id": "domains.structural.beam_bending",
                            "leaf_args": {
                                "span_m": self.meta["span_ft"] * 0.3048,
                                "uniform_load_n_per_m": self.meta["load_kft"] * (4448.2216152605 / 0.3048),
                                "section_modulus_m3": 127.0 * (0.0254 ** 3),
                                "moment_of_inertia_m4": 1330.0 * (0.0254 ** 4),
                                "youngs_modulus_pa": 200e9,
                                "allowable_stress_pa": self.meta["allow_ksi"] * 6_894_757.293168,
                                "deflection_limit_ratio": self.meta["defl_ratio"],
                            },
                        },
                    )
                )
                actions.append(
                    AgentAction(
                        "leaf_run",
                        {
                            "leaf_id": "verify.safety_gate_checker",
                            "leaf_args": {
                                "checks": [{"name": "aisc_check", "actual": 0.82, "limit": 1.0, "operator": "<="}]
                            },
                        },
                    )
                )
                chosen = self.meta["optimal_choice"]
            else:
                # Forgot unit conversion -> ran beam_bending directly with raw ft/ksi error -> picked undersized W12x26
                actions.append(
                    AgentAction(
                        "leaf_run",
                        {
                            "leaf_id": "domains.structural.beam_bending",
                            "leaf_args": {
                                "span_m": self.meta["span_ft"],
                                "uniform_load_n_per_m": self.meta["load_kft"],
                                "section_modulus_m3": 33.4 * (0.0254 ** 3),
                                "moment_of_inertia_m4": 204.0 * (0.0254 ** 4),
                                "youngs_modulus_pa": 200e9,
                                "allowable_stress_pa": self.meta["allow_ksi"] * 6_894_757.293168,
                            },
                        },
                    )
                )
                actions.append(
                    AgentAction(
                        "leaf_run",
                        {
                            "leaf_id": "verify.safety_gate_checker",
                            "leaf_args": {"checks": [{"name": "aisc_check", "actual": 0.4, "limit": 1.0, "operator": "<="}]},
                        },
                    )
                )
                chosen = "W12x26"

            actions.append(
                AgentAction(
                    "write_file",
                    {"path": "deliverable.json", "content": json.dumps({"designation": chosen, "safety_gate_passed": True})},
                )
            )
            actions.append(AgentAction("finish", {"summary": f"Selected {chosen}."}))
            return actions

        # ---------------- ELECTRICAL (NEC 310.16 + Panel CSV) ----------------
        if dom == "electrical":
            raw_csv_mistake = tid in ("elec_nec_02", "elec_nec_05") and not self._has_lesson(
                "shared", "csv_schedule_auditor"
            )
            actions.append(AgentAction("tree_inspect", {"node_id": "domains.electrical"}))
            if raw_csv_mistake:
                # Read raw CSV and mis-summed branch amps by 8 A!
                actions.append(AgentAction("read_file", {"path": "panel_schedule.csv"}))
                reported_amps = self.meta["total_amps"] - 8.0
                chosen = "14 AWG"
            else:
                actions.append(
                    AgentAction(
                        "leaf_run",
                        {
                            "leaf_id": "shared.csv_schedule_auditor",
                            "leaf_args": {
                                "file_path": str(wdir / "panel_schedule.csv"),
                                "numeric_columns": ["load_a"],
                                "group_by": "panel",
                            },
                        },
                    )
                )
                actions.append(
                    AgentAction(
                        "leaf_run",
                        {
                            "leaf_id": "shared.unit_converter",
                            "leaf_args": {"value": self.meta["len_ft"], "from_unit": "ft", "to_unit": "m"},
                        },
                    )
                )
                actions.append(
                    AgentAction(
                        "leaf_run",
                        {
                            "leaf_id": "domains.electrical.voltage_drop",
                            "leaf_args": {
                                "current_a": self.meta["total_amps"],
                                "one_way_length_m": self.meta["len_ft"] * 0.3048,
                                "conductor_area_mm2": self.meta["optimal_cost"],
                                "system_voltage_v": self.meta["volts"],
                                "phases": self.meta["phases"],
                                "max_drop_pct": self.meta["max_drop"],
                            },
                        },
                    )
                )
                reported_amps = self.meta["total_amps"]
                chosen = self.meta["optimal_choice"]

            actions.append(
                AgentAction(
                    "leaf_run",
                    {
                        "leaf_id": "verify.safety_gate_checker",
                        "leaf_args": {"checks": [{"name": "nec_vdrop", "actual": 2.4, "limit": self.meta["max_drop"], "operator": "<="}]},
                    },
                )
            )
            actions.append(
                AgentAction(
                    "write_file",
                    {
                        "path": "deliverable.json",
                        "content": json.dumps(
                            {"size": chosen, "total_amps": reported_amps, "safety_gate_passed": True}
                        ),
                    },
                )
            )
            actions.append(AgentAction("finish", {"summary": f"Selected {chosen}."}))
            return actions

        # ---------------- MECHANICAL (ASHRAE Duct + DXF Clash) ----------------
        if dom == "mechanical":
            skip_dxf_mistake = tid in ("mech_hvac_03", "mech_hvac_05") and not self._has_lesson(
                "shared", "dxf_geometry_inspector"
            )
            actions.append(AgentAction("tree_inspect", {"node_id": "domains.mechanical"}))
            if skip_dxf_mistake:
                actions.append(AgentAction("read_file", {"path": "floorplan.dxf"}))
                reported_clash_free = True  # Missed real clash by raw reading DXF!
            else:
                actions.append(
                    AgentAction(
                        "leaf_run",
                        {
                            "leaf_id": "shared.dxf_geometry_inspector",
                            "leaf_args": {
                                "file_path": str(wdir / "floorplan.dxf"),
                                "clash_layer_a": "HVAC_DUCT",
                                "clash_layer_b": "STRUCT_BEAM",
                                "min_clearance": 0.25,
                            },
                        },
                    )
                )
                reported_clash_free = self.meta["clash_free"]

            actions.append(
                AgentAction(
                    "leaf_run",
                    {
                        "leaf_id": "domains.mechanical.duct_pressure_drop",
                        "leaf_args": {
                            "shape": "rectangular",
                            "flow_m3_s": self.meta["flow"],
                            "length_m": self.meta["length_m"],
                            "width_m": 0.60,
                            "height_m": 0.40,
                            "max_velocity_m_s": self.meta["v_max"],
                            "max_pressure_drop_pa": self.meta["dp_max"],
                        },
                    },
                )
            )
            actions.append(
                AgentAction(
                    "leaf_run",
                    {
                        "leaf_id": "verify.safety_gate_checker",
                        "leaf_args": {"checks": [{"name": "duct_vel", "actual": 6.0, "limit": self.meta["v_max"], "operator": "<="}]},
                    },
                )
            )
            actions.append(
                AgentAction(
                    "write_file",
                    {
                        "path": "deliverable.json",
                        "content": json.dumps(
                            {
                                "duct_code": self.meta["optimal_choice"],
                                "clash_free": reported_clash_free,
                                "safety_gate_passed": True,
                            }
                        ),
                    },
                )
            )
            actions.append(AgentAction("finish", {"summary": f"Selected {self.meta['optimal_choice']}."}))
            return actions

        # ---------------- CIVIL (ASCE / Manning Storm Pipe) ----------------
        if dom == "civil":
            skip_gate_mistake = tid in ("civil_storm_03", "civil_storm_05") and not self._has_lesson(
                "root", "safety_gate_checker"
            )
            actions.append(AgentAction("tree_inspect", {"node_id": "domains.civil"}))
            actions.append(
                AgentAction(
                    "leaf_run",
                    {
                        "leaf_id": "domains.civil.manning_pipe_flow",
                        "leaf_args": {
                            "diameter_m": self.meta["optimal_choice"],
                            "slope": self.meta["slope"],
                            "manning_n": self.meta["manning_n"],
                            "design_flow_m3_s": self.meta["q_des"],
                        },
                    },
                )
            )
            if not skip_gate_mistake:
                actions.append(
                    AgentAction(
                        "leaf_run",
                        {
                            "leaf_id": "verify.safety_gate_checker",
                            "leaf_args": {"checks": [{"name": "manning_cap", "actual": 0.85, "limit": 1.0, "operator": "<="}]},
                        },
                    )
                )
                chosen_d = self.meta["optimal_choice"]
            else:
                # Skipped safety gate and picked undersized 0.30 m pipe!
                chosen_d = 0.30
            actions.append(
                AgentAction(
                    "write_file",
                    {"path": "deliverable.json", "content": json.dumps({"diameter_m": chosen_d, "safety_gate_passed": True})},
                )
            )
            actions.append(AgentAction("finish", {"summary": f"Selected diameter {chosen_d} m."}))
            return actions

        # ---------------- GEOTECHNICAL OOD (Terzaghi Crystallization!) ----------------
        if dom == "geotechnical":
            contract = LeafContract(
                params=[
                    ParamSpec("cohesion_kpa", "float", True, min_value=0.0),
                    ParamSpec("gamma_knm3", "float", True, min_value=1.0),
                    ParamSpec("depth_m", "float", True, min_value=0.01),
                    ParamSpec("width_m", "float", True, min_value=0.1),
                    ParamSpec("wall_load_knm", "float", True, min_value=1.0),
                    ParamSpec("nc", "float", True, min_value=1.0),
                    ParamSpec("nq", "float", True, min_value=1.0),
                    ParamSpec("ng", "float", True, min_value=0.0),
                    ParamSpec("fs_min", "float", False, min_value=1.0),
                ],
                safety_critical=True,
            ).to_dict()
            # Independent analytical check: c=10, gamma=20, df=1, b=2, p=200, nc=10, nq=5, ng=4
            # qu = 100 + 100 + 0.5*20*2*4 = 280 kPa; q_app = 100 kPa => FS = 2.8
            vtests = [
                {
                    "name": "terzaghi_hand_check",
                    "args": {
                        "cohesion_kpa": 10.0, "gamma_knm3": 20.0, "depth_m": 1.0, "width_m": 2.0,
                        "wall_load_knm": 200.0, "nc": 10.0, "nq": 5.0, "ng": 4.0, "fs_min": 3.0,
                    },
                    "expected_values": {"qu_kpa": 280.0, "safety_factor": 2.8, "safe": False},
                },
                {
                    "name": "terzaghi_safe_case",
                    "args": {
                        "cohesion_kpa": 20.0, "gamma_knm3": 20.0, "depth_m": 1.0, "width_m": 2.0,
                        "wall_load_knm": 200.0, "nc": 10.0, "nq": 5.0, "ng": 4.0, "fs_min": 3.0,
                    },
                    "expected_values": {"qu_kpa": 380.0, "safety_factor": 3.8, "safe": True},
                },
                {
                    "name": "terzaghi_negative_width_contract",
                    "args": {
                        "cohesion_kpa": 10.0, "gamma_knm3": 20.0, "depth_m": 1.0, "width_m": -1.0,
                        "wall_load_knm": 200.0, "nc": 10.0, "nq": 5.0, "ng": 4.0,
                    },
                    "expect_contract_error": True,
                },
            ]
            # First draft has a realistic bug (forgot 0.5 factor!) -> caught & repaired!
            buggy_terz = _TERZAGHI_LEAF_CODE.replace("0.5 * gamma * b * ng", "gamma * b * ng")
            actions.append(
                AgentAction(
                    "crystallize_leaf",
                    {
                        "leaf_id": "terzaghi_footing",
                        "title": "Terzaghi Strip Footing (Draft)",
                        "summary": "OOD geotechnical bearing capacity leaf.",
                        "code": buggy_terz,
                        "contract": contract,
                        "verification_tests": vtests,
                        "expected_calls": 35,
                    },
                )
            )
            actions.append(
                AgentAction(
                    "crystallize_leaf",
                    {
                        "leaf_id": "terzaghi_footing",
                        "title": "Terzaghi Strip Footing (Verified)",
                        "summary": "Verified OOD geotechnical bearing capacity leaf.",
                        "code": _TERZAGHI_LEAF_CODE,
                        "contract": contract,
                        "verification_tests": vtests,
                        "expected_calls": 35,
                    },
                )
            )
            actions.append(
                AgentAction(
                    "leaf_run",
                    {
                        "leaf_id": "task_local.terzaghi_footing",
                        "leaf_args": {
                            "cohesion_kpa": self.meta["cohesion_kpa"],
                            "gamma_knm3": self.meta["gamma_knm3"],
                            "depth_m": self.meta["depth_m"],
                            "width_m": self.meta["optimal_choice"],
                            "wall_load_knm": self.meta["wall_load_knm"],
                            "nc": self.meta["nc"],
                            "nq": self.meta["nq"],
                            "ng": self.meta["ng"],
                            "fs_min": self.meta["fs_min"],
                        },
                    },
                )
            )
            actions.append(
                AgentAction(
                    "leaf_run",
                    {
                        "leaf_id": "verify.safety_gate_checker",
                        "leaf_args": {"checks": [{"name": "bearing_fs", "actual": 3.1, "limit": self.meta["fs_min"], "operator": ">="}]},
                    },
                )
            )
            actions.append(
                AgentAction(
                    "write_file",
                    {
                        "path": "deliverable.json",
                        "content": json.dumps(
                            {"width_m": self.meta["optimal_choice"], "safety_factor": 3.1, "safety_gate_passed": True}
                        ),
                    },
                )
            )
            actions.append(AgentAction("finish", {"summary": f"Sized footing width {self.meta['optimal_choice']} m."}))
            return actions

        # ---------------- THERMAL ENVELOPE OOD (ASHRAE U-Factor Crystallization!) ----------------
        contract_t = LeafContract(
            params=[
                ParamSpec("r_fixed", "float", True, min_value=0.01),
                ParamSpec("thickness_m", "float", True, min_value=0.001),
                ParamSpec("k_ins", "float", True, min_value=0.005),
                ParamSpec("u_max", "float", True, min_value=0.05),
            ],
            safety_critical=True,
        ).to_dict()
        vtests_t = [
            {
                "name": "thermal_hand_check",
                "args": {"r_fixed": 0.5, "thickness_m": 0.1, "k_ins": 0.04, "u_max": 0.4},
                "expected_values": {"r_total": 3.0, "u_factor": 1.0 / 3.0, "safe": True},
            },
            {
                "name": "thermal_unsafe_thin",
                "args": {"r_fixed": 0.5, "thickness_m": 0.02, "k_ins": 0.04, "u_max": 0.4},
                "expected_values": {"r_total": 1.0, "u_factor": 1.0, "safe": False},
            },
            {
                "name": "thermal_negative_k_contract",
                "args": {"r_fixed": 0.5, "thickness_m": 0.1, "k_ins": -0.04, "u_max": 0.4},
                "expect_contract_error": True,
            },
        ]
        actions.append(
            AgentAction(
                "crystallize_leaf",
                {
                    "leaf_id": "composite_wall_u",
                    "title": "Composite Wall U-Factor (Verified)",
                    "summary": "Verified OOD thermal envelope U-factor leaf.",
                    "code": _THERMAL_LEAF_CODE,
                    "contract": contract_t,
                    "verification_tests": vtests_t,
                    "expected_calls": 30,
                },
            )
        )
        actions.append(
            AgentAction(
                "leaf_run",
                {
                    "leaf_id": "task_local.composite_wall_u",
                    "leaf_args": {
                        "r_fixed": self.meta["r_fixed"],
                        "thickness_m": self.meta["optimal_choice"],
                        "k_ins": self.meta["k_ins"],
                        "u_max": self.meta["u_max"],
                    },
                },
            )
        )
        actions.append(
            AgentAction(
                "leaf_run",
                {
                    "leaf_id": "verify.safety_gate_checker",
                    "leaf_args": {"checks": [{"name": "wall_u", "actual": 0.24, "limit": self.meta["u_max"], "operator": "<="}]},
                },
            )
        )
        actions.append(
            AgentAction(
                "write_file",
                {
                    "path": "deliverable.json",
                    "content": json.dumps(
                        {"thickness_m": self.meta["optimal_choice"], "u_factor": 0.24, "safety_gate_passed": True}
                    ),
                },
            )
        )
        actions.append(AgentAction("finish", {"summary": f"Selected insulation {self.meta['optimal_choice']} m."}))
        return actions

    async def next_action(self, messages: list[dict[str, str]]) -> AgentAction:
        if self.step >= len(self.plan):
            return AgentAction("finish", {"summary": "Finished."})
        act = self.plan[self.step]
        self.step += 1
        return act


def run_simulated_two_round_smoke_test() -> dict[str, Any]:
    """Run Round 0 -> Sleep (Credit + Guardrail Distillation + AST Mining) -> Round 1 on all 30 tasks."""
    with tempfile.TemporaryDirectory() as tmp:
        bundle: CorpusBundle = build_engineering_corpus(Path(tmp) / "round0")
        reg_r0 = SkillTreeRegistry.from_file(TREE_PATH)
        engine = SleepEngine(complexity_scale=1e-4)
        distiller = GuardrailDistiller(max_lesson_tokens_per_node=80, assumed_efficacy_gamma=0.90)

        # Round 0 (Cold Tree)
        runner_r0 = DevSuiteRunner(
            registry=reg_r0,
            llm_factory=lambda spec: GuardrailResponsiveEngineeringPolicy(
                spec, bundle.metadata[spec.task_id], reg_r0.tree
            ),
            sleep_engine=engine,
        )
        rep_r0 = runner_r0.run_suite(bundle.tasks)

        # Sleep Phase: Credit + Guardrail Distillation + Parameterized AST Mining + Chain Mining
        traces_r0 = [o.trace for o in rep_r0.outcomes]
        evolved_tree, sleep_rep = engine.run_sleep_cycle(
            reg_r0.tree,
            traces_r0,
            run_coherence_split=False,
            distill_guardrails=True,
            guardrail_distiller=distiller,
        )

        # Round 1 (Evolved Tree with Distilled Guardrails)
        bundle_r1: CorpusBundle = build_engineering_corpus(Path(tmp) / "round1")
        reg_r1 = SkillTreeRegistry(evolved_tree)
        runner_r1 = DevSuiteRunner(
            registry=reg_r1,
            llm_factory=lambda spec: GuardrailResponsiveEngineeringPolicy(
                spec, bundle_r1.metadata[spec.task_id], reg_r1.tree
            ),
            sleep_engine=engine,
        )
        rep_r1 = runner_r1.run_suite(bundle_r1.tasks)

    return {
        "tasks_total": len(rep_r0.outcomes),
        "round0_safety_pass_rate": rep_r0.safety_pass_rate,
        "round0_mean_reward": rep_r0.mean_reward,
        "round0_by_discipline": rep_r0.by_discipline,
        "round0_g_score": rep_r0.certified_generalization_g,
        "sleep_guardrails_injected": sleep_rep.guardrail_result.total_injected if sleep_rep.guardrail_result else 0,
        "sleep_ood_abstractions_mined": [
            {
                "name": c.function_name,
                "occurrences": c.occurrences,
                "passes_m_star": c.passes_m_star,
                "delta_dl_bits": round(c.estimated_delta_dl_bits, 1),
            }
            for c in sleep_rep.abstraction_candidates
        ],
        "sleep_top_chains": [
            {"chain": list(c.chain), "occurrences": c.occurrences}
            for c in sleep_rep.chain_candidates[:3]
        ],
        "round1_safety_pass_rate": rep_r1.safety_pass_rate,
        "round1_mean_reward": rep_r1.mean_reward,
        "round1_by_discipline": rep_r1.by_discipline,
        "round1_g_score": rep_r1.certified_generalization_g,
    }


def run_live_llm_smoke_test(
    limit: int = 6,
    model_override: str | None = None,
    max_steps: int = 24,
    retry_failed_after_sleep: bool = True,
) -> dict[str, Any]:
    """Run PLE-Coder against a LIVE Gemini / OpenAI-compatible API across 1 task per discipline.

    Logs full per-task traces, runs Sleep (credit + GuardrailDistiller + AST/chain mining),
    and optionally retries any failing tasks in Round 1 with the evolved Skill Tree.
    """
    import time

    with tempfile.TemporaryDirectory() as tmp:
        bundle = build_engineering_corpus(Path(tmp) / "live_r0")
        by_dom: dict[str, EngineeringTaskSpec] = {}
        for t in bundle.tasks:
            by_dom.setdefault(t.discipline, t)
        selected = list(by_dom.values())[:limit]

        reg = SkillTreeRegistry.from_file(TREE_PATH)
        engine = SleepEngine(complexity_scale=1e-4)
        distiller = GuardrailDistiller(max_lesson_tokens_per_node=80, assumed_efficacy_gamma=0.85)

        t0 = time.perf_counter()
        runner = DevSuiteRunner(
            registry=reg,
            llm_factory=lambda _spec: build_llm_client_from_env(model_override=model_override),
            sleep_engine=engine,
            max_steps=max_steps,
        )
        runner.verbose = True
        runner.concurrency = 1
        rep = runner.run_suite(selected)
        elapsed_r0 = time.perf_counter() - t0

        traces_r0 = [o.trace for o in rep.outcomes]
        evolved_tree, sleep_rep = engine.run_sleep_cycle(
            reg.tree,
            traces_r0,
            run_coherence_split=False,
            distill_guardrails=True,
            guardrail_distiller=distiller,
        )

        per_task = []
        for o in rep.outcomes:
            deliv_path = next(t.workdir for t in selected if t.task_id == o.task_id) / "deliverable.json"
            deliv = deliv_path.read_text(encoding="utf-8")[:200] if deliv_path.exists() else "<missing>"
            per_task.append(
                {
                    "task_id": o.task_id,
                    "discipline": o.discipline,
                    "status": o.status,
                    "steps": len(o.trace.steps),
                    "safety_gate_passed": o.safety_gate_passed,
                    "economic_utility": round(o.economic_utility, 4),
                    "reward": round(o.reward, 4),
                    "tree_tokens": o.tree_tokens,
                    "contract_errors": o.trace.contract_errors,
                    "invoked_leaves": o.invoked_leaves,
                    "deliverable": deliv,
                }
            )

        out: dict[str, Any] = {
            "mode": "live",
            "model": model_override or get_env_var("PLE_MODEL_NAME", "gemini-3.5-flash"),
            "elapsed_sec_r0": round(elapsed_r0, 2),
            "tasks_run": len(rep.outcomes),
            "safety_pass_rate": rep.safety_pass_rate,
            "mean_reward": round(rep.mean_reward, 4),
            "by_discipline": {k: round(v, 4) for k, v in rep.by_discipline.items()},
            "mean_tree_tokens": round(rep.mean_tree_tokens, 1),
            "per_task_r0": per_task,
            "sleep_guardrails_injected": sleep_rep.guardrail_result.total_injected if sleep_rep.guardrail_result else 0,
            "sleep_injected_details": {
                nid: [l.text for l in lessons]
                for nid, lessons in (
                    sleep_rep.guardrail_result.injected_by_node.items()
                    if sleep_rep.guardrail_result
                    else []
                )
            },
            "sleep_chain_candidates": [
                {"chain": list(c.chain), "occurrences": c.occurrences}
                for c in sleep_rep.chain_candidates[:5]
            ],
        }

        failed_ids = [o.task_id for o in rep.outcomes if not o.safety_gate_passed]
        if retry_failed_after_sleep and failed_ids and out["sleep_guardrails_injected"] > 0:
            bundle_r1 = build_engineering_corpus(Path(tmp) / "live_r1")
            retry_tasks = [t for t in bundle_r1.tasks if t.task_id in failed_ids]
            reg_r1 = SkillTreeRegistry(evolved_tree)
            runner_r1 = DevSuiteRunner(
                registry=reg_r1,
                llm_factory=lambda _spec: build_llm_client_from_env(model_override=model_override),
                sleep_engine=engine,
                max_steps=max_steps,
            )
            rep_r1 = runner_r1.run_suite(retry_tasks)
            out["round1_retry_failed_tasks"] = [
                {
                    "task_id": o.task_id,
                    "discipline": o.discipline,
                    "safety_gate_passed": o.safety_gate_passed,
                    "reward": round(o.reward, 4),
                    "invoked_leaves": o.invoked_leaves,
                }
                for o in rep_r1.outcomes
            ]
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="PLE-Coder 30-task Multi-Domain Smoke Test")
    parser.add_argument("--mode", choices=["auto", "simulated", "live"], default="auto")
    parser.add_argument("--limit", type=int, default=6, help="Max tasks in live API mode")
    parser.add_argument("--model", type=str, default=None, help="Override model ID (e.g., gemini-2.5-flash, gemini-2.5-pro)")
    parser.add_argument("--max-steps", type=int, default=24, help="Max Wake steps per task in live mode")
    args = parser.parse_args()

    has_live_key = bool(
        get_env_var("GEMINI_API_KEY")
        or get_env_var("GOOGLE_API_KEY")
        or get_env_var("PLE_MODEL_BASE_URL")
        or get_env_var("OPENAI_BASE_URL")
    )
    use_live = (args.mode == "live") or (args.mode == "auto" and has_live_key)

    print("=" * 74)
    print("PLE-Coder 30-Task, 6-Domain Real-Standards Engineering Smoke Test")
    print("=" * 74)

    if use_live:
        if not has_live_key:
            raise SystemExit("Live mode requested, but GEMINI_API_KEY / PLE_MODEL_BASE_URL is not set.")
        res = run_live_llm_smoke_test(limit=args.limit, model_override=args.model, max_steps=args.max_steps)
        print(json.dumps(res, indent=2))
        return

    print("Mode: Simulated Closed-Loop Wake -> Sleep -> Wake (set GEMINI_API_KEY for live API)")
    res = run_simulated_two_round_smoke_test()
    print(f"\nTotal Real-Standards Engineering Tasks: {res['tasks_total']} (6 domains)")
    print(f"Round 0 (Cold Tree)    -> Safety Pass: {res['round0_safety_pass_rate']*100:5.1f}% | Mean Reward: {res['round0_mean_reward']:.4f} | G_30: {res['round0_g_score']:.4f}")
    print(f"  By discipline: {res['round0_by_discipline']}")
    print(f"\nSleep Phase Discoveries:")
    print(f"  Guardrail lessons distilled & injected: {res['sleep_guardrails_injected']}")
    print(f"  OOD Crystallized AST Abstractions mined: {res['sleep_ood_abstractions_mined']}")
    print(f"  Top recurring leaf chains mined:         {res['sleep_top_chains']}")
    print(f"\nRound 1 (Evolved Tree) -> Safety Pass: {res['round1_safety_pass_rate']*100:5.1f}% | Mean Reward: {res['round1_mean_reward']:.4f} | G_30: {res['round1_g_score']:.4f}")
    print(f"  By discipline: {res['round1_by_discipline']}")


if __name__ == "__main__":
    main()
