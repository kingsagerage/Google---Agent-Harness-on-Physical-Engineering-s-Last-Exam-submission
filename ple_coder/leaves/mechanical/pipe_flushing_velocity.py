"""Deterministic Cooling-Water Pipe Flushing Velocity, Reynolds & Pump Flow Checker (Theorem 51)."""

from __future__ import annotations

import math
from typing import Any

from ple_coder.tree.schema import ContractError


def run(args: dict[str, Any]) -> dict[str, Any]:
    pipe_id_m = float(args["pipe_id_m"])
    flow_m3_s = float(args["flow_m3_s"])
    min_velocity_m_s = float(args.get("min_velocity_m_s", 1.5))
    max_velocity_m_s = float(args.get("max_velocity_m_s", 3.5))
    min_reynolds = float(args.get("min_reynolds", 4000.0))
    fluid_density_kg_m3 = float(args.get("fluid_density_kg_m3", 998.2))
    dynamic_viscosity_pa_s = float(args.get("dynamic_viscosity_pa_s", 0.001002))
    pipe_length_m = float(args.get("pipe_length_m", 100.0))
    roughness_m = float(args.get("roughness_m", 0.000045))

    if pipe_id_m <= 0.0 or flow_m3_s < 0.0 or fluid_density_kg_m3 <= 0.0 or dynamic_viscosity_pa_s <= 0.0:
        raise ContractError("pipe_id_m, density, and viscosity must be > 0; flow_m3_s >= 0")

    area_m2 = 0.25 * math.pi * (pipe_id_m ** 2)
    velocity_m_s = flow_m3_s / area_m2
    reynolds = (fluid_density_kg_m3 * velocity_m_s * pipe_id_m) / dynamic_viscosity_pa_s

    required_min_flow_m3_s = area_m2 * min_velocity_m_s
    required_min_flow_gpm = required_min_flow_m3_s * 15850.323141
    actual_flow_gpm = flow_m3_s * 15850.323141
    pipe_volume_m3 = area_m2 * max(0.0, pipe_length_m)
    single_volume_flush_time_s = (pipe_volume_m3 / flow_m3_s) if flow_m3_s > 0.0 else math.inf

    # Swamee-Jain Darcy friction factor & straight-pipe head loss
    if reynolds <= 0.0:
        friction_f = 0.0
    elif reynolds < 2300.0:
        friction_f = 64.0 / reynolds
    else:
        rel_rough = roughness_m / (3.7 * pipe_id_m)
        friction_f = 0.25 / (math.log10(rel_rough + 5.74 / (reynolds ** 0.9)) ** 2)

    head_loss_m = (
        friction_f * (pipe_length_m / pipe_id_m) * (velocity_m_s ** 2) / (2.0 * 9.80665)
        if pipe_length_m > 0.0
        else 0.0
    )
    pressure_drop_kpa = (fluid_density_kg_m3 * 9.80665 * head_loss_m) / 1000.0

    min_vel_passed = velocity_m_s >= min_velocity_m_s
    max_vel_passed = velocity_m_s <= max_velocity_m_s
    turbulent_passed = reynolds >= min_reynolds

    return {
        "area_m2": area_m2,
        "velocity_m_s": velocity_m_s,
        "velocity_ft_s": velocity_m_s * 3.280839895,
        "reynolds_number": reynolds,
        "actual_flow_gpm": actual_flow_gpm,
        "required_min_flow_m3_s": required_min_flow_m3_s,
        "required_min_flow_gpm": required_min_flow_gpm,
        "pipe_volume_m3": pipe_volume_m3,
        "single_volume_flush_time_s": single_volume_flush_time_s,
        "friction_factor": friction_f,
        "head_loss_m": head_loss_m,
        "pressure_drop_kpa": pressure_drop_kpa,
        "min_velocity_passed": min_vel_passed,
        "max_velocity_passed": max_vel_passed,
        "turbulent_passed": turbulent_passed,
        "all_checks_passed": min_vel_passed and max_vel_passed and turbulent_passed,
    }
