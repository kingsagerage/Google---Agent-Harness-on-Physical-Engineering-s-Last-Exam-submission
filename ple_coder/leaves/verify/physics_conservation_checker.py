"""Universal Physics Conservation, Static Equilibrium & Unity-DCR Auditor (Theorem 40).

Verifies static force/moment equilibrium, mass/energy/current conservation balances,
and positive-capacity unity DCR limits across Structural, Mechanical, Civil, and Electrical designs.
"""

from __future__ import annotations

import math
from typing import Any

from ple_coder.tree.schema import ContractError


def run(args: dict[str, Any]) -> dict[str, Any]:
    forces = args.get("forces", [])
    moments = args.get("moments", [])
    inflows = args.get("inflows", [])
    outflows = args.get("outflows", [])
    dcr_checks = args.get("dcr_checks", [])
    rel_tol = float(args.get("rel_tol", 0.01))

    if rel_tol <= 0.0 or rel_tol > 0.5:
        raise ContractError(f"rel_tol must be in (0, 0.5], got {rel_tol}")

    violations: list[str] = []
    metrics: dict[str, float] = {}

    if forces:
        f_vals = [float(x) for x in forces]
        if any(not math.isfinite(x) for x in f_vals):
            raise ContractError("Non-finite value in forces")
        f_sum = sum(f_vals)
        f_scale = max(sum(abs(x) for x in f_vals), 1e-9)
        f_res = abs(f_sum) / f_scale
        metrics["force_equilibrium_residual"] = f_res
        if f_res > rel_tol:
            violations.append(f"Force equilibrium violated: sum={f_sum:.4g}, rel_residual={f_res:.4f} > {rel_tol}")

    if moments:
        m_vals = [float(x) for x in moments]
        if any(not math.isfinite(x) for x in m_vals):
            raise ContractError("Non-finite value in moments")
        m_sum = sum(m_vals)
        m_scale = max(sum(abs(x) for x in m_vals), 1e-9)
        m_res = abs(m_sum) / m_scale
        metrics["moment_equilibrium_residual"] = m_res
        if m_res > rel_tol:
            violations.append(f"Moment equilibrium violated: sum={m_sum:.4g}, rel_residual={m_res:.4f} > {rel_tol}")

    if inflows or outflows:
        in_vals = [float(x) for x in inflows]
        out_vals = [float(x) for x in outflows]
        if any(not math.isfinite(x) for x in in_vals + out_vals):
            raise ContractError("Non-finite value in inflows/outflows")
        s_in = sum(in_vals)
        s_out = sum(out_vals)
        b_scale = max(abs(s_in), abs(s_out), 1e-9)
        b_res = abs(s_in - s_out) / b_scale
        metrics["conservation_balance_residual"] = b_res
        if b_res > rel_tol:
            violations.append(
                f"Conservation balance violated: sum_in={s_in:.4g}, sum_out={s_out:.4g}, rel_residual={b_res:.4f} > {rel_tol}"
            )

    max_dcr = 0.0
    for item in dcr_checks:
        if not isinstance(item, dict):
            raise ContractError("Each dcr_checks entry must be a dict with name, demand, capacity")
        name = str(item.get("name", "unnamed"))
        demand = float(item["demand"])
        capacity = float(item["capacity"])
        if not math.isfinite(demand) or not math.isfinite(capacity) or capacity <= 0.0 or demand < 0.0:
            raise ContractError(f"Invalid demand/capacity for {name!r}: demand={demand}, capacity={capacity}")
        dcr = demand / capacity
        max_dcr = max(max_dcr, dcr)
        if dcr > 1.0 + 1e-9:
            violations.append(f"DCR violation on {name}: {demand:.4g}/{capacity:.4g} = {dcr:.3f} > 1.0")
    if dcr_checks:
        metrics["max_dcr"] = max_dcr

    return {
        "conservation_passed": len(violations) == 0,
        "violation_count": len(violations),
        "violations": violations,
        "metrics": metrics,
    }
