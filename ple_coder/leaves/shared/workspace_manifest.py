"""Deterministic workspace manifest leaf: inventories files, types, and sizes."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

from ple_coder.tree.schema import ContractError


def run(args: dict[str, Any]) -> dict[str, Any]:
    root = Path(args["root_dir"]).resolve()
    max_entries = int(args.get("max_entries", 200))
    if not root.exists() or not root.is_dir():
        raise ContractError(f"Workspace directory does not exist or is not a directory: {root}")

    files: list[dict[str, Any]] = []
    ext_counts: Counter[str] = Counter()
    total_bytes = 0

    for item in sorted(root.rglob("*")):
        if not item.is_file():
            continue
        rel = item.relative_to(root).as_posix()
        size = item.stat().st_size
        ext = item.suffix.lower() or "<none>"
        ext_counts[ext] += 1
        total_bytes += size
        if len(files) < max_entries:
            files.append({"path": rel, "ext": ext, "bytes": size})

    return {
        "root_dir": str(root),
        "total_files": sum(ext_counts.values()),
        "total_bytes": total_bytes,
        "by_extension": dict(sorted(ext_counts.items())),
        "entries": files,
        "truncated": sum(ext_counts.values()) > len(files),
    }
