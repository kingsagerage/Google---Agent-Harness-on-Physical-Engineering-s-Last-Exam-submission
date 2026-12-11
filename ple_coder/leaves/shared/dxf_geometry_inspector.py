"""Deterministic pure-Python ASCII DXF CAD geometry & 2D clash-detection leaf (Theorem 13).

Parses standard ASCII DXF `ENTITIES` sections (`LINE`, `LWPOLYLINE`, `CIRCLE`, `TEXT`/`MTEXT`),
computes per-layer counts, total segment lengths, bounding boxes, and exact 2D segment-to-segment
minimum clearance / clash detection between two specified engineering layers (e.g., HVAC vs. BEAM).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from ple_coder.tree.schema import ContractError, estimate_tokens

Point2D = tuple[float, float]
Segment2D = tuple[Point2D, Point2D]


def _dist_point_to_segment(p: Point2D, a: Point2D, b: Point2D) -> float:
    px, py = p
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    len_sq = dx * dx + dy * dy
    if len_sq <= 1e-18:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / len_sq))
    proj_x = ax + t * dx
    proj_y = ay + t * dy
    return math.hypot(px - proj_x, py - proj_y)


def _orient(a: Point2D, b: Point2D, c: Point2D) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _on_segment(a: Point2D, b: Point2D, p: Point2D) -> bool:
    return (
        min(a[0], b[0]) - 1e-9 <= p[0] <= max(a[0], b[0]) + 1e-9
        and min(a[1], b[1]) - 1e-9 <= p[1] <= max(a[1], b[1]) + 1e-9
    )


def _segments_intersect(s1: Segment2D, s2: Segment2D) -> bool:
    a, b = s1
    c, d = s2
    o1 = _orient(a, b, c)
    o2 = _orient(a, b, d)
    o3 = _orient(c, d, a)
    o4 = _orient(c, d, b)
    if (o1 * o2 < 0.0) and (o3 * o4 < 0.0):
        return True
    if abs(o1) <= 1e-9 and _on_segment(a, b, c):
        return True
    if abs(o2) <= 1e-9 and _on_segment(a, b, d):
        return True
    if abs(o3) <= 1e-9 and _on_segment(c, d, a):
        return True
    if abs(o4) <= 1e-9 and _on_segment(c, d, b):
        return True
    return False


def _segment_distance(s1: Segment2D, s2: Segment2D) -> float:
    if _segments_intersect(s1, s2):
        return 0.0
    a, b = s1
    c, d = s2
    return min(
        _dist_point_to_segment(a, c, d),
        _dist_point_to_segment(b, c, d),
        _dist_point_to_segment(c, a, b),
        _dist_point_to_segment(d, a, b),
    )


def _parse_dxf_entities(lines: list[str]) -> list[dict[str, Any]]:
    pairs: list[tuple[int, str]] = []
    i = 0
    while i + 1 < len(lines):
        code_str = lines[i].strip()
        val_str = lines[i + 1].strip()
        i += 2
        try:
            code = int(code_str)
        except ValueError:
            continue
        pairs.append((code, val_str))

    in_entities = False
    entities: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None

    idx = 0
    while idx < len(pairs):
        code, val = pairs[idx]
        idx += 1

        if code == 0 and val == "SECTION":
            if idx < len(pairs) and pairs[idx] == (2, "ENTITIES"):
                in_entities = True
                idx += 1
            continue
        if code == 0 and val == "ENDSEC":
            if current is not None:
                entities.append(current)
                current = None
            in_entities = False
            continue
        if not in_entities:
            continue

        if code == 0:
            if current is not None:
                entities.append(current)
            current = {"type": val, "layer": "0", "points": []}
            continue

        if current is None:
            continue
        if code == 8:
            current["layer"] = val
        elif code == 10:
            current.setdefault("x1", float(val))
            current["points"].append([float(val), 0.0])
        elif code == 20:
            current.setdefault("y1", float(val))
            if current["points"]:
                current["points"][-1][1] = float(val)
        elif code == 11:
            current["x2"] = float(val)
        elif code == 21:
            current["y2"] = float(val)
        elif code == 40:
            current["radius"] = float(val)
        elif code == 1:
            current["text"] = val

    if current is not None:
        entities.append(current)
    return entities


def run(args: dict[str, Any]) -> dict[str, Any]:
    file_path = Path(args["file_path"]).resolve()
    if not file_path.exists() or not file_path.is_file():
        raise ContractError(f"DXF file does not exist: {file_path}")

    clash_layer_a: str | None = args.get("clash_layer_a")
    clash_layer_b: str | None = args.get("clash_layer_b")
    min_clearance = float(args.get("min_clearance", 0.0))
    if min_clearance < 0.0:
        raise ContractError(f"min_clearance must be >= 0, got {min_clearance}")

    raw_text = file_path.read_text(encoding="utf-8", errors="replace")
    raw_tokens = estimate_tokens(raw_text)
    entities = _parse_dxf_entities(raw_text.splitlines())
    if not entities:
        raise ContractError(f"No valid DXF ENTITIES found in {file_path.name!r}")

    layer_stats: dict[str, dict[str, Any]] = {}
    layer_segments: dict[str, list[Segment2D]] = {}
    all_xs: list[float] = []
    all_ys: list[float] = []

    for ent in entities:
        layer = str(ent["layer"])
        etype = str(ent["type"])
        st = layer_stats.setdefault(layer, {"entity_count": 0, "total_length": 0.0, "types": {}})
        st["entity_count"] += 1
        st["types"][etype] = st["types"].get(etype, 0) + 1

        segs: list[Segment2D] = []
        if etype == "LINE" and "x1" in ent and "y1" in ent and "x2" in ent and "y2" in ent:
            p1 = (float(ent["x1"]), float(ent["y1"]))
            p2 = (float(ent["x2"]), float(ent["y2"]))
            segs.append((p1, p2))
        elif etype == "LWPOLYLINE" and len(ent["points"]) >= 2:
            pts = [(float(px), float(py)) for px, py in ent["points"]]
            for j in range(len(pts) - 1):
                segs.append((pts[j], pts[j + 1]))
        elif etype == "CIRCLE" and "x1" in ent and "y1" in ent and "radius" in ent:
            cx, cy, rad = float(ent["x1"]), float(ent["y1"]), float(ent["radius"])
            all_xs.extend([cx - rad, cx + rad])
            all_ys.extend([cy - rad, cy + rad])
            st["total_length"] += 2.0 * math.pi * rad

        for p1, p2 in segs:
            all_xs.extend([p1[0], p2[0]])
            all_ys.extend([p1[1], p2[1]])
            st["total_length"] += math.hypot(p2[0] - p1[0], p2[1] - p1[1])
            layer_segments.setdefault(layer, []).append((p1, p2))

    out: dict[str, Any] = {
        "file_name": file_path.name,
        "total_entities": len(entities),
        "layers": layer_stats,
        "bounding_box": (
            {"min_x": min(all_xs), "min_y": min(all_ys), "max_x": max(all_xs), "max_y": max(all_ys)}
            if all_xs
            else {}
        ),
        "raw_tokens": raw_tokens,
    }

    if clash_layer_a and clash_layer_b:
        segs_a = layer_segments.get(clash_layer_a, [])
        segs_b = layer_segments.get(clash_layer_b, [])
        clashes = 0
        min_dist = float("inf")
        for sa in segs_a:
            for sb in segs_b:
                d = _segment_distance(sa, sb)
                if d < min_dist:
                    min_dist = d
                if d <= min_clearance + 1e-9:
                    clashes += 1
        out["clash_audit"] = {
            "layer_a": clash_layer_a,
            "layer_b": clash_layer_b,
            "min_clearance_required": min_clearance,
            "measured_min_distance": None if math.isinf(min_dist) else min_dist,
            "clash_count": clashes,
            "clash_free": clashes == 0,
        }

    summary_tokens = estimate_tokens(json.dumps(out, sort_keys=True))
    out["summary_tokens"] = summary_tokens
    out["compression_ratio"] = raw_tokens / max(1, summary_tokens)
    return out
