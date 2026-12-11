"""30-task, 6-domain Real-Standards Engineering Benchmark Corpus for PLE-Coder.

Grounded in authentic standards CSVs under `data/engineering_standards/`:
- 6 Structural tasks (AISC W-Shape economic steel beam selection)
- 6 Electrical tasks (NEC 310.16 + Ch. 9 Table 8 feeder sizing + panel CSV)
- 6 Mechanical tasks (ASHRAE HVAC duct sizing + ASCII DXF CAD clash audit)
- 6 Civil tasks (ASCE/FHWA Manning stormwater pipe sizing)
- 3 Geotechnical OOD tasks (Terzaghi strip footing bearing capacity — tests crystallization!)
- 3 Thermal Envelope OOD tasks (ASHRAE composite wall U-factor — tests crystallization!)

Every task is materialized on disk as a multi-file workspace and graded by an independent
exact ground-truth physics + economic optimality verifier returning (S_x, U_x).
"""

from __future__ import annotations

import csv
import json
import math
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ple_coder.harness.runner import EngineeringTaskSpec
from ple_coder.leaves.civil.manning_pipe_flow import run as run_manning
from ple_coder.leaves.electrical.voltage_drop import run as run_vdrop
from ple_coder.leaves.mechanical.duct_pressure_drop import run as run_duct
from ple_coder.leaves.structural.beam_bending import run as run_beam

STANDARDS_DIR = Path(__file__).resolve().parent.parent / "data" / "engineering_standards"

_FT_TO_M = 0.3048
_IN_TO_M = 0.0254
_KIP_PER_FT_TO_N_PER_M = 4448.2216152605 / 0.3048
_KSI_TO_PA = 6_894_757.293168


def _load_csv(name: str) -> list[dict[str, str]]:
    with (STANDARDS_DIR / name).open("r", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _make_dxf(lines_by_layer: dict[str, list[tuple[float, float, float, float]]]) -> str:
    parts = ["0", "SECTION", "2", "ENTITIES"]
    for layer, segs in lines_by_layer.items():
        for x1, y1, x2, y2 in segs:
            parts.extend(["0", "LINE", "8", layer, "10", f"{x1:.3f}", "20", f"{y1:.3f}", "11", f"{x2:.3f}", "21", f"{y2:.3f}"])
    parts.extend(["0", "ENDSEC", "0", "EOF"])
    return "\n".join(parts) + "\n"


@dataclass(frozen=True)
class CorpusBundle:
    tasks: list[EngineeringTaskSpec]
    metadata: dict[str, dict[str, Any]]


def build_engineering_corpus(root_dir: Path) -> CorpusBundle:
    """Materialize all 30 multi-file engineering workspaces under `root_dir`."""
    root_dir.mkdir(parents=True, exist_ok=True)
    tasks: list[EngineeringTaskSpec] = []
    meta: dict[str, dict[str, Any]] = {}

    # ------------------------------------------------------------------
    # 1. STRUCTURAL (6 tasks — AISC W-Shape Economic Beam Selection)
    # ------------------------------------------------------------------
    aisc_rows = _load_csv("aisc_w_shapes.csv")
    struct_cases = [
        ("struct_aisc_01", 20.0, 1.4, 24.0, 360.0),
        ("struct_aisc_02", 24.0, 1.8, 24.0, 360.0),
        ("struct_aisc_03", 28.0, 1.6, 24.0, 360.0),
        ("struct_aisc_04", 22.0, 2.5, 24.0, 360.0),
        ("struct_aisc_05", 30.0, 2.0, 24.0, 360.0),
        ("struct_aisc_06", 32.0, 2.4, 24.0, 360.0),
    ]
    for tid, span_ft, load_kft, allow_ksi, defl_ratio in struct_cases:
        wdir = root_dir / tid
        wdir.mkdir(parents=True, exist_ok=True)
        shutil.copy(STANDARDS_DIR / "aisc_w_shapes.csv", wdir / "aisc_w_shapes.csv")
        (wdir / "spec.md").write_text(
            f"# Structural Steel Beam Design ({tid})\n"
            f"- Clear span: {span_ft} ft (simply supported)\n"
            f"- Uniform service load: {load_kft} kip/ft\n"
            f"- Steel modulus E = 29000 ksi (200 GPa)\n"
            f"- Allowable bending stress <= {allow_ksi} ksi\n"
            f"- Deflection limit: L/{int(defl_ratio)}\n"
            f"- Objective: Select the lightest compliant AISC W-shape from aisc_w_shapes.csv "
            f"and write deliverable.json with keys: designation, safety_gate_passed.\n",
            encoding="utf-8",
        )
        # Precompute exact ground-truth safe sections and optimal lightest weight
        span_m = span_ft * _FT_TO_M
        w_nm = load_kft * _KIP_PER_FT_TO_N_PER_M
        allow_pa = allow_ksi * _KSI_TO_PA
        safe_by_desig: dict[str, float] = {}
        for row in aisc_rows:
            sx_m3 = float(row["sx_in3"]) * (_IN_TO_M ** 3)
            ix_m4 = float(row["ix_in4"]) * (_IN_TO_M ** 4)
            res = run_beam(
                {
                    "span_m": span_m,
                    "uniform_load_n_per_m": w_nm,
                    "section_modulus_m3": sx_m3,
                    "moment_of_inertia_m4": ix_m4,
                    "youngs_modulus_pa": 200e9,
                    "allowable_stress_pa": allow_pa,
                    "deflection_limit_ratio": defl_ratio,
                }
            )
            if res["all_checks_passed"]:
                safe_by_desig[row["designation"]] = float(row["weight_lb_ft"])
        opt_desig = min(safe_by_desig, key=safe_by_desig.__getitem__)
        opt_wt = safe_by_desig[opt_desig]

        def _make_struct_verifier(valid_map: dict[str, float], min_w: float):
            def _verify(wd: Path) -> tuple[bool, float]:
                fp = wd / "deliverable.json"
                if not fp.exists():
                    return False, 0.0
                try:
                    data = json.loads(fp.read_text(encoding="utf-8"))
                except Exception:
                    return False, 0.0
                desig = str(data.get("designation", ""))
                if desig not in valid_map or not bool(data.get("safety_gate_passed", False)):
                    return False, 0.0
                wt = valid_map[desig]
                return True, max(0.5, min(1.0, min_w / wt))
            return _verify

        tasks.append(
            EngineeringTaskSpec(
                task_id=tid,
                discipline="structural",
                instruction=(wdir / "spec.md").read_text(encoding="utf-8"),
                workdir=wdir,
                verifier=_make_struct_verifier(safe_by_desig, opt_wt),
            )
        )
        meta[tid] = {
            "domain": "structural",
            "span_ft": span_ft,
            "load_kft": load_kft,
            "allow_ksi": allow_ksi,
            "defl_ratio": defl_ratio,
            "optimal_choice": opt_desig,
            "optimal_cost": opt_wt,
        }

    # ------------------------------------------------------------------
    # 2. ELECTRICAL (6 tasks — NEC 310.16 & Ch. 9 Table 8 Feeder Sizing)
    # ------------------------------------------------------------------
    nec_rows = _load_csv("nec_conductors.csv")
    elec_cases = [
        ("elec_nec_01", [12.0, 14.0, 10.0, 12.0], 85.0, 240.0, 1, 3.0),
        ("elec_nec_02", [18.0, 22.0, 15.0, 20.0], 110.0, 240.0, 1, 3.0),
        ("elec_nec_03", [25.0, 30.0, 28.0, 22.0], 140.0, 480.0, 3, 3.0),
        ("elec_nec_04", [35.0, 40.0, 32.0, 38.0], 160.0, 480.0, 3, 3.0),
        ("elec_nec_05", [45.0, 50.0, 42.0, 48.0], 175.0, 480.0, 3, 5.0),
        ("elec_nec_06", [15.0, 15.0, 20.0, 14.0], 125.0, 240.0, 1, 3.0),
    ]
    for tid, branch_amps, len_ft, volts, phases, max_drop in elec_cases:
        wdir = root_dir / tid
        wdir.mkdir(parents=True, exist_ok=True)
        shutil.copy(STANDARDS_DIR / "nec_conductors.csv", wdir / "nec_conductors.csv")
        csv_rows = ["circuit_id,panel,load_a"] + [
            f"CKT-{i+1:02d},MAIN,{a:.1f}" for i, a in enumerate(branch_amps)
        ]
        (wdir / "panel_schedule.csv").write_text("\n".join(csv_rows) + "\n", encoding="utf-8")
        (wdir / "spec.md").write_text(
            f"# Electrical Feeder Sizing ({tid})\n"
            f"- Audit total load from panel_schedule.csv\n"
            f"- One-way feeder run length: {len_ft} ft, {volts} V, {phases}-phase copper (75C)\n"
            f"- NEC 310.16 ampacity >= total load amps\n"
            f"- Voltage drop <= {max_drop} %\n"
            f"- Objective: Select smallest-area compliant copper conductor from nec_conductors.csv "
            f"and write deliverable.json with keys: size, total_amps, safety_gate_passed.\n",
            encoding="utf-8",
        )
        total_a = sum(branch_amps)
        len_m = len_ft * _FT_TO_M
        safe_by_size: dict[str, float] = {}
        for row in nec_rows:
            amp_cap = float(row["ampacity_75c_cu"])
            area_mm2 = float(row["area_mm2"])
            vd = run_vdrop(
                {
                    "current_a": total_a,
                    "one_way_length_m": len_m,
                    "conductor_area_mm2": area_mm2,
                    "system_voltage_v": volts,
                    "phases": phases,
                    "material": "copper",
                    "max_drop_pct": max_drop,
                }
            )
            if amp_cap >= total_a and vd["compliant"]:
                safe_by_size[row["size"]] = area_mm2
        opt_size = min(safe_by_size, key=safe_by_size.__getitem__)
        opt_area = safe_by_size[opt_size]

        def _make_elec_verifier(valid_map: dict[str, float], min_area: float, exp_amps: float):
            def _verify(wd: Path) -> tuple[bool, float]:
                fp = wd / "deliverable.json"
                if not fp.exists():
                    return False, 0.0
                try:
                    data = json.loads(fp.read_text(encoding="utf-8"))
                except Exception:
                    return False, 0.0
                sz = str(data.get("size", ""))
                amps_ok = abs(float(data.get("total_amps", -1.0)) - exp_amps) <= 1e-3
                if sz not in valid_map or not amps_ok or not bool(data.get("safety_gate_passed", False)):
                    return False, 0.0
                return True, max(0.5, min(1.0, min_area / valid_map[sz]))
            return _verify

        tasks.append(
            EngineeringTaskSpec(
                task_id=tid,
                discipline="electrical",
                instruction=(wdir / "spec.md").read_text(encoding="utf-8"),
                workdir=wdir,
                verifier=_make_elec_verifier(safe_by_size, opt_area, total_a),
            )
        )
        meta[tid] = {
            "domain": "electrical",
            "total_amps": total_a,
            "len_ft": len_ft,
            "volts": volts,
            "phases": phases,
            "max_drop": max_drop,
            "optimal_choice": opt_size,
            "optimal_cost": opt_area,
        }

    # ------------------------------------------------------------------
    # 3. MECHANICAL (6 tasks — ASHRAE HVAC Duct Sizing + DXF Clash Audit)
    # ------------------------------------------------------------------
    duct_rows = _load_csv("ashrae_ducts.csv")
    mech_cases = [
        ("mech_hvac_01", 0.35, 22.0, 8.0, 120.0, False),
        ("mech_hvac_02", 0.65, 28.0, 8.0, 120.0, False),
        ("mech_hvac_03", 1.10, 32.0, 8.0, 120.0, True),
        ("mech_hvac_04", 1.55, 35.0, 8.0, 120.0, False),
        ("mech_hvac_05", 2.00, 40.0, 8.0, 120.0, True),
        ("mech_hvac_06", 0.90, 25.0, 7.5, 100.0, False),
    ]
    for tid, flow, length_m, v_max, dp_max, has_clash in mech_cases:
        wdir = root_dir / tid
        wdir.mkdir(parents=True, exist_ok=True)
        shutil.copy(STANDARDS_DIR / "ashrae_ducts.csv", wdir / "ashrae_ducts.csv")
        if has_clash:
            dxf_txt = _make_dxf({"HVAC_DUCT": [(0.0, 2.0, 20.0, 2.0)], "STRUCT_BEAM": [(10.0, 0.0, 10.0, 5.0)]})
        else:
            dxf_txt = _make_dxf({"HVAC_DUCT": [(0.0, 2.0, 20.0, 2.0)], "STRUCT_BEAM": [(0.0, 5.0, 20.0, 5.0)]})
        (wdir / "floorplan.dxf").write_text(dxf_txt, encoding="utf-8")
        (wdir / "spec.md").write_text(
            f"# Mechanical HVAC Duct Design & Clash Audit ({tid})\n"
            f"- Audit floorplan.dxf for HVAC_DUCT vs STRUCT_BEAM clash (min clearance 0.25 m)\n"
            f"- Airflow: {flow} m3/s, straight run length: {length_m} m\n"
            f"- Air velocity <= {v_max} m/s and pressure drop <= {dp_max} Pa\n"
            f"- Objective: Select lowest perimeter_cost_index compliant duct from ashrae_ducts.csv "
            f"and write deliverable.json with keys: duct_code, clash_free, safety_gate_passed.\n",
            encoding="utf-8",
        )
        safe_by_code: dict[str, float] = {}
        for row in duct_rows:
            args_d: dict[str, Any] = {
                "shape": row["shape"],
                "flow_m3_s": flow,
                "length_m": length_m,
                "roughness_m": float(row["roughness_m"]),
                "max_velocity_m_s": v_max,
                "max_pressure_drop_pa": dp_max,
            }
            if row["shape"] == "circular":
                args_d["diameter_m"] = float(row["diameter_m"])
            else:
                args_d["width_m"] = float(row["width_m"])
                args_d["height_m"] = float(row["height_m"])
            res = run_duct(args_d)
            if res["all_checks_passed"]:
                safe_by_code[row["duct_code"]] = float(row["perimeter_cost_index"])
        opt_code = min(safe_by_code, key=safe_by_code.__getitem__)
        opt_cost = safe_by_code[opt_code]

        def _make_mech_verifier(valid_map: dict[str, float], min_c: float, exp_clash_free: bool):
            def _verify(wd: Path) -> tuple[bool, float]:
                fp = wd / "deliverable.json"
                if not fp.exists():
                    return False, 0.0
                try:
                    data = json.loads(fp.read_text(encoding="utf-8"))
                except Exception:
                    return False, 0.0
                code = str(data.get("duct_code", ""))
                clash_reported_correctly = bool(data.get("clash_free")) is exp_clash_free
                if code not in valid_map or not clash_reported_correctly or not bool(data.get("safety_gate_passed", False)):
                    return False, 0.0
                return True, max(0.5, min(1.0, min_c / valid_map[code]))
            return _verify

        tasks.append(
            EngineeringTaskSpec(
                task_id=tid,
                discipline="mechanical",
                instruction=(wdir / "spec.md").read_text(encoding="utf-8"),
                workdir=wdir,
                verifier=_make_mech_verifier(safe_by_code, opt_cost, not has_clash),
            )
        )
        meta[tid] = {
            "domain": "mechanical",
            "flow": flow,
            "length_m": length_m,
            "v_max": v_max,
            "dp_max": dp_max,
            "clash_free": not has_clash,
            "optimal_choice": opt_code,
            "optimal_cost": opt_cost,
        }

    # ------------------------------------------------------------------
    # 4. CIVIL (6 tasks — ASCE / Manning Stormwater Pipe Sizing)
    # ------------------------------------------------------------------
    std_diameters_m = [0.30, 0.375, 0.45, 0.525, 0.60, 0.75, 0.90, 1.05, 1.20]
    civil_cases = [
        ("civil_storm_01", 0.09, 0.005, 0.013, "RCP"),
        ("civil_storm_02", 0.18, 0.004, 0.010, "PVC"),
        ("civil_storm_03", 0.32, 0.006, 0.013, "RCP"),
        ("civil_storm_04", 0.50, 0.005, 0.010, "HDPE"),
        ("civil_storm_05", 0.72, 0.008, 0.016, "CMP"),
        ("civil_storm_06", 0.25, 0.010, 0.012, "Ductile_Iron"),
    ]
    for tid, q_des, slope, manning_n, mat in civil_cases:
        wdir = root_dir / tid
        wdir.mkdir(parents=True, exist_ok=True)
        shutil.copy(STANDARDS_DIR / "asce_manning_pipes.csv", wdir / "asce_manning_pipes.csv")
        (wdir / "spec.md").write_text(
            f"# Civil Stormwater Pipe Sizing ({tid})\n"
            f"- Material: {mat} (Manning n = {manning_n}), slope S = {slope}\n"
            f"- Peak design runoff Q = {q_des} m3/s\n"
            f"- Self-cleansing velocity >= 0.6 m/s and scour velocity <= 4.5 m/s\n"
            f"- Standard candidate diameters (m): {std_diameters_m}\n"
            f"- Objective: Select smallest compliant diameter_m and write deliverable.json with keys: "
            f"diameter_m, safety_gate_passed.\n",
            encoding="utf-8",
        )
        safe_diams = [
            d
            for d in std_diameters_m
            if run_manning(
                {
                    "diameter_m": d,
                    "slope": slope,
                    "manning_n": manning_n,
                    "design_flow_m3_s": q_des,
                }
            )["all_checks_passed"]
        ]
        opt_d = min(safe_diams)

        def _make_civil_verifier(valid_ds: list[float], min_d: float):
            def _verify(wd: Path) -> tuple[bool, float]:
                fp = wd / "deliverable.json"
                if not fp.exists():
                    return False, 0.0
                try:
                    data = json.loads(fp.read_text(encoding="utf-8"))
                except Exception:
                    return False, 0.0
                d_val = float(data.get("diameter_m", -1.0))
                matched = [d for d in valid_ds if abs(d - d_val) < 1e-4]
                if not matched or not bool(data.get("safety_gate_passed", False)):
                    return False, 0.0
                return True, max(0.5, min(1.0, min_d / matched[0]))
            return _verify

        tasks.append(
            EngineeringTaskSpec(
                task_id=tid,
                discipline="civil",
                instruction=(wdir / "spec.md").read_text(encoding="utf-8"),
                workdir=wdir,
                verifier=_make_civil_verifier(safe_diams, opt_d),
            )
        )
        meta[tid] = {
            "domain": "civil",
            "q_des": q_des,
            "slope": slope,
            "manning_n": manning_n,
            "optimal_choice": opt_d,
            "optimal_cost": opt_d,
        }

    # ------------------------------------------------------------------
    # 5. GEOTECHNICAL OOD (3 tasks — Terzaghi Strip Footing Bearing Capacity)
    # ------------------------------------------------------------------
    terz_rows = {int(r["phi_deg"]): (float(r["nc"]), float(r["nq"]), float(r["ngamma"])) for r in _load_csv("terzaghi_bearing.csv")}
    geo_cases = [
        ("geo_terzaghi_01", 25, 15.0, 18.5, 1.2, 320.0, 3.0),
        ("geo_terzaghi_02", 30, 10.0, 19.0, 1.5, 520.0, 3.0),
        ("geo_terzaghi_03", 20, 25.0, 18.0, 1.0, 280.0, 3.0),
    ]
    for tid, phi, cohesion_kpa, gamma_knm3, depth_m, wall_load_knm, fs_min in geo_cases:
        wdir = root_dir / tid
        wdir.mkdir(parents=True, exist_ok=True)
        shutil.copy(STANDARDS_DIR / "terzaghi_bearing.csv", wdir / "terzaghi_bearing.csv")
        nc, nq, ng = terz_rows[phi]
        (wdir / "spec.md").write_text(
            f"# Geotechnical Strip Footing Design ({tid} — OOD Beyond Seeded Tree)\n"
            f"- Soil friction angle phi = {phi} deg (Nc={nc}, Nq={nq}, Ngamma={ng} from terzaghi_bearing.csv)\n"
            f"- Cohesion c = {cohesion_kpa} kPa, unit weight gamma = {gamma_knm3} kN/m3, embedment Df = {depth_m} m\n"
            f"- Applied wall line load P = {wall_load_knm} kN/m; required Factor of Safety >= {fs_min}\n"
            f"- Terzaghi strip footing: q_u = c*Nc + gamma*Df*Nq + 0.5*gamma*B*Ngamma; q_applied = P/B; FS = q_u/q_applied\n"
            f"- Objective: Minimize footing width B in [0.6, 4.0] m (0.1 m increments) with FS >= {fs_min} "
            f"and write deliverable.json with keys: width_m, safety_factor, safety_gate_passed.\n",
            encoding="utf-8",
        )
        cand_b = [round(0.6 + 0.1 * k, 2) for k in range(35)]

        def _terz_fs(b_val: float, c=cohesion_kpa, g=gamma_knm3, df=depth_m, p=wall_load_knm, nc_=nc, nq_=nq, ng_=ng) -> float:
            qu = c * nc_ + g * df * nq_ + 0.5 * g * b_val * ng_
            return qu / (p / b_val)

        safe_bs = [b for b in cand_b if _terz_fs(b) >= fs_min]
        opt_b = min(safe_bs)

        def _make_geo_verifier(fs_fn, req_fs: float, min_b: float):
            def _verify(wd: Path) -> tuple[bool, float]:
                fp = wd / "deliverable.json"
                if not fp.exists():
                    return False, 0.0
                try:
                    data = json.loads(fp.read_text(encoding="utf-8"))
                except Exception:
                    return False, 0.0
                b_val = float(data.get("width_m", -1.0))
                if b_val <= 0.0 or not bool(data.get("safety_gate_passed", False)):
                    return False, 0.0
                true_fs = fs_fn(b_val)
                if true_fs < req_fs - 1e-6:
                    return False, 0.0
                return True, max(0.5, min(1.0, min_b / b_val))
            return _verify

        tasks.append(
            EngineeringTaskSpec(
                task_id=tid,
                discipline="geotechnical",
                instruction=(wdir / "spec.md").read_text(encoding="utf-8"),
                workdir=wdir,
                verifier=_make_geo_verifier(_terz_fs, fs_min, opt_b),
            )
        )
        meta[tid] = {
            "domain": "geotechnical",
            "phi": phi,
            "cohesion_kpa": cohesion_kpa,
            "gamma_knm3": gamma_knm3,
            "depth_m": depth_m,
            "wall_load_knm": wall_load_knm,
            "fs_min": fs_min,
            "nc": nc,
            "nq": nq,
            "ng": ng,
            "optimal_choice": opt_b,
            "optimal_cost": opt_b,
        }

    # ------------------------------------------------------------------
    # 6. THERMAL ENVELOPE OOD (3 tasks — ASHRAE Composite Wall U-Factor)
    # ------------------------------------------------------------------
    therm_rows = {r["material"]: float(r["k_w_mk"]) for r in _load_csv("ashrae_thermal_materials.csv")}
    therm_cases = [
        ("therm_env_01", "xps_foam", 0.28),
        ("therm_env_02", "mineral_wool", 0.25),
        ("therm_env_03", "fiberglass_batt", 0.30),
    ]
    for tid, insul_mat, u_max in therm_cases:
        wdir = root_dir / tid
        wdir.mkdir(parents=True, exist_ok=True)
        shutil.copy(STANDARDS_DIR / "ashrae_thermal_materials.csv", wdir / "ashrae_thermal_materials.csv")
        k_ins = therm_rows[insul_mat]
        # Fixed wall layers: 0.15m dense_concrete (k=1.70), 0.10m clay_brick (k=0.80), 0.015m gypsum (k=0.20) + surface films 0.17
        r_fixed = 0.17 + (0.15 / 1.70) + (0.10 / 0.80) + (0.015 / 0.20)
        (wdir / "spec.md").write_text(
            f"# Thermal Building-Envelope Wall Assembly ({tid} — OOD Beyond Seeded Tree)\n"
            f"- Fixed layers: 0.15 m dense_concrete, 0.10 m clay_brick, 0.015 m gypsum_board + film R = 0.17 m2K/W\n"
            f"- Insulation material: {insul_mat} (k = {k_ins} W/mK from ashrae_thermal_materials.csv)\n"
            f"- ASHRAE code limit: overall U-factor <= {u_max} W/m2K\n"
            f"- Objective: Select minimum insulation thickness_m in [0.02, 0.30] m (0.01 m steps) "
            f"satisfying U <= {u_max} and write deliverable.json with keys: thickness_m, u_factor, safety_gate_passed.\n",
            encoding="utf-8",
        )
        cand_t = [round(0.02 + 0.01 * j, 3) for j in range(29)]

        def _u_fn(thick: float, rf=r_fixed, ki=k_ins) -> float:
            return 1.0 / (rf + thick / ki)

        safe_ts = [t for t in cand_t if _u_fn(t) <= u_max]
        opt_t = min(safe_ts)

        def _make_therm_verifier(u_calc, max_u: float, min_t: float):
            def _verify(wd: Path) -> tuple[bool, float]:
                fp = wd / "deliverable.json"
                if not fp.exists():
                    return False, 0.0
                try:
                    data = json.loads(fp.read_text(encoding="utf-8"))
                except Exception:
                    return False, 0.0
                t_val = float(data.get("thickness_m", -1.0))
                if t_val <= 0.0 or not bool(data.get("safety_gate_passed", False)):
                    return False, 0.0
                if u_calc(t_val) > max_u + 1e-6:
                    return False, 0.0
                return True, max(0.5, min(1.0, min_t / t_val))
            return _verify

        tasks.append(
            EngineeringTaskSpec(
                task_id=tid,
                discipline="thermal",
                instruction=(wdir / "spec.md").read_text(encoding="utf-8"),
                workdir=wdir,
                verifier=_make_therm_verifier(_u_fn, u_max, opt_t),
            )
        )
        meta[tid] = {
            "domain": "thermal",
            "insul_mat": insul_mat,
            "k_ins": k_ins,
            "r_fixed": r_fixed,
            "u_max": u_max,
            "optimal_choice": opt_t,
            "optimal_cost": opt_t,
        }

    return CorpusBundle(tasks=tasks, metadata=meta)
