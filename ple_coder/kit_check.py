"""Offline PLE submission compliance checker (`py -m ple_coder.kit_check`).

Validates the exact structural and protocol requirements enforced by `google-research/ple`'s
`kit check` prior to Docker container packaging:
- `submission.yaml` required fields (`name`, `model_api`, `install`, `serve`)
- `requirements.txt` and `serve.py` presence
- Skill Tree integrity (`ple_coder/leaves/tree.json`) and Theorem 1 branching cap (`b <= 5`)
- `artifacts/` directory limits (unpacked, < 512 MiB, <= 10,000 files, zero symlinks)
- Protocol v1 WebSocket JSON frame round-trip test against `serve.handle_connection`
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Any

from ple_coder.tree.registry import SkillTreeRegistry

MAX_ARTIFACTS_BYTES = 512 * 1024 * 1024
MAX_ARTIFACTS_FILES = 10_000


class _InMemoryWebSocket:
    """Mock WebSocket implementing `recv`/`send` for offline PLE Protocol v1 verification."""

    def __init__(self, incoming_frames: list[dict[str, Any]]) -> None:
        self._incoming = [json.dumps(f) for f in incoming_frames]
        self.sent: list[dict[str, Any]] = []

    async def recv(self) -> str:
        if not self._incoming:
            raise RuntimeError("No more mock frames available")
        return self._incoming.pop(0)

    async def send(self, message: str) -> None:
        self.sent.append(json.loads(message))


def _parse_simple_yaml(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore[import-untyped]

        return dict(yaml.safe_load(text) or {})
    except ImportError:
        # Lightweight stdlib parser for flat/list submission.yaml fields
        out: dict[str, Any] = {}
        current_list_key: str | None = None
        for raw in text.splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("- ") and current_list_key:
                out.setdefault(current_list_key, []).append(line[2:].strip())
                continue
            if ":" in line:
                k, v = line.split(":", 1)
                k, v = k.strip(), v.strip()
                if not v:
                    out[k] = []
                    current_list_key = k
                else:
                    out[k] = v
                    current_list_key = None
        return out


def check_submission(repo_root: Path | None = None) -> tuple[bool, list[str]]:
    root = (repo_root or Path(__file__).resolve().parent.parent).resolve()
    errors: list[str] = []

    # 1. Required files
    for fname in ("submission.yaml", "serve.py", "requirements.txt"):
        if not (root / fname).is_file():
            errors.append(f"Missing required submission file: {fname}")

    # 2. submission.yaml schema
    manifest_path = root / "submission.yaml"
    if manifest_path.is_file():
        manifest = _parse_simple_yaml(manifest_path)
        for req_key in ("name", "model_api", "install", "serve"):
            if not manifest.get(req_key):
                errors.append(f"submission.yaml missing required field: {req_key}")

    # 3. Skill Tree integrity
    tree_path = root / "ple_coder" / "leaves" / "tree.json"
    if not tree_path.is_file():
        errors.append("Missing skill tree manifest: ple_coder/leaves/tree.json")
    else:
        try:
            reg = SkillTreeRegistry.from_file(tree_path)
            if reg.tree.max_branching_factor() > 5:
                errors.append(
                    f"Skill Tree violates Theorem 1 branching cap: b={reg.tree.max_branching_factor()} > 5"
                )
        except Exception as exc:
            errors.append(f"Invalid Skill Tree manifest: {exc}")

    # 4. artifacts/ directory constraints (< 512 MiB, <= 10,000 files, no symlinks)
    art_dir = root / "artifacts"
    if art_dir.exists():
        if art_dir.is_symlink() or not art_dir.is_dir():
            errors.append("artifacts/ must be a real unpacked directory (no symlinks)")
        else:
            total_bytes = 0
            total_files = 0
            for item in art_dir.rglob("*"):
                if item.is_symlink():
                    errors.append(f"Symlink prohibited inside artifacts/: {item}")
                elif item.is_file():
                    total_files += 1
                    total_bytes += item.stat().st_size
            if total_files > MAX_ARTIFACTS_FILES:
                errors.append(f"artifacts/ has {total_files} files (limit: {MAX_ARTIFACTS_FILES})")
            if total_bytes > MAX_ARTIFACTS_BYTES:
                errors.append(f"artifacts/ is {total_bytes} bytes (limit: {MAX_ARTIFACTS_BYTES})")

    # 5. Protocol v1 dry-run handshake check against serve.handle_connection (with mock LLM)
    try:
        import os
        import serve as serve_mod

        old_env = {
            k: os.environ.pop(k, None)
            for k in (
                "GEMINI_API_KEY",
                "GOOGLE_API_KEY",
                "MODEL_BASE_URL",
                "MODEL_API_KEY",
                "PLE_MODEL_BASE_URL",
                "OPENAI_BASE_URL",
            )
        }
        try:
            from ple_coder.harness import llm_client as lc

            orig_get = lc.get_env_var
            lc.get_env_var = lambda name, default="": default  # Force offline mock for protocol check
            try:
                ws = _InMemoryWebSocket(
                    [
                        {
                            "type": "task",
                            "protocol": 1,
                            "session": "kit-check-01",
                            "instruction": "Protocol v1 dry-run verification.",
                            "workdir": str(root),
                            "limits": {"agent_timeout_sec": 60, "exec_timeout_sec": 10},
                            "mcp_servers": [],
                        }
                    ]
                )
                asyncio.run(serve_mod.handle_connection(ws))
                if (
                    not ws.sent
                    or ws.sent[-1].get("type") != "done"
                    or not ws.sent[-1].get("final_message")
                ):
                    errors.append(
                        f"serve.handle_connection did not emit valid final 'done' frame with final_message: {ws.sent}"
                    )
            finally:
                lc.get_env_var = orig_get
        finally:
            for k, v in old_env.items():
                if v is not None:
                    os.environ[k] = v
    except Exception as exc:
        errors.append(f"Protocol v1 dry-run handshake failed: {type(exc).__name__}: {exc}")

    return len(errors) == 0, errors


def main() -> None:
    ok, errors = check_submission()
    if ok:
        print("[OK] PLE-Coder submission passed offline kit_check (ready for Docker/PLE kit).")
        sys.exit(0)
    print("[FAIL] PLE-Coder submission check found issues:")
    for err in errors:
        print(f"  - {err}")
    sys.exit(1)


if __name__ == "__main__":
    main()
