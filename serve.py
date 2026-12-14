"""PLE WebSocket Protocol v1 server entrypoint for PLE-Coder.

Listens on `0.0.0.0:$PORT` (default 8080), receives a PLE `task` frame, and
delegates solving to `PLECoderAgent` backed by the Hierarchical Skill Tree.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from pathlib import Path

from ple_coder.harness.agent import PLECoderAgent
from ple_coder.harness.llm_client import build_llm_client_from_env
from ple_coder.protocol import TaskMessage, WebSocketTaskBridge
from ple_coder.tree.registry import SkillTreeRegistry

logging.basicConfig(
    level=os.environ.get("PLE_CODER_LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("ple_coder.serve")

_BASE_TREE_PATH = Path(__file__).parent / "ple_coder" / "leaves" / "tree.json"
_SLEEP_TREE_PATH = Path(__file__).parent / "ple_coder" / "leaves" / "tree_sleep_evolved.json"
DEFAULT_TREE_PATH = _SLEEP_TREE_PATH if _SLEEP_TREE_PATH.is_file() else _BASE_TREE_PATH


async def handle_connection(websocket) -> None:
    raw = await websocket.recv()
    payload = json.loads(raw)
    task = TaskMessage.from_dict(payload)
    logger.info("Accepted PLE session=%s workdir=%s", task.session, task.workdir)

    tree_path = Path(os.environ.get("PLE_CODER_TREE_PATH", str(DEFAULT_TREE_PATH)))
    registry = SkillTreeRegistry.from_file(tree_path)
    llm_client = build_llm_client_from_env()
    bridge = WebSocketTaskBridge(websocket)

    async def emit_usage(usage: dict) -> None:
        try:
            await websocket.send(
                json.dumps(
                    {
                        "type": "usage",
                        "model": str(usage.get("model") or ""),
                        "input_tokens": int(usage.get("input_tokens") or 0),
                        "output_tokens": int(usage.get("output_tokens") or 0),
                        "cache_read_tokens": int(usage.get("cache_read_tokens") or 0),
                    }
                )
            )
        except Exception:
            pass

    # Theorem 63: Extended 160-step horizon supported by O(W) linear compaction & 71s TPM window backoff
    max_steps = int(os.environ.get("PLE_CODER_MAX_STEPS", "160"))
    agent = PLECoderAgent(registry=registry, llm=llm_client, max_steps=max_steps)
    try:
        result = await agent.solve(task=task, bridge=bridge, on_usage=emit_usage)
        final_message = result.summary
        status = result.status
    except TimeoutError:
        final_message = "Task timed out by evaluator; deliverables written so far are ready for grading."
        status = "timeout"
    except Exception as exc:
        logger.exception("Unhandled error during PLE session=%s", task.session)
        await websocket.send(json.dumps({"type": "error", "message": f"{type(exc).__name__}: {exc}"}))
        return

    await websocket.send(
        json.dumps(
            {
                "type": "done",
                "final_message": final_message,
            }
        )
    )
    logger.info("Completed PLE session=%s status=%s", task.session, status)


async def main() -> None:
    try:
        import websockets
    except ImportError as exc:
        raise RuntimeError(
            "The 'websockets' package is required to run serve.py. Install via `pip install -e .`."
        ) from exc

    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8080"))
    logger.info("Starting PLE-Coder WebSocket server on %s:%d", host, port)
    async with websockets.serve(
        handle_connection,
        host,
        port,
        max_size=16 * 1024 * 1024,
        ping_interval=None,
    ):
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())
