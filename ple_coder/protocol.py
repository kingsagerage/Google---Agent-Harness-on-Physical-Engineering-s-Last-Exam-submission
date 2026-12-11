"""PLE WebSocket Protocol v1 schemas and TaskBridge implementations.

Implements the wire format defined by `google-research/ple` (`docs/protocol.md`):
- Evaluator -> Harness: initial `task` frame containing session, instruction, workdir,
  limits, and local `mcp_servers`.
- Harness -> Evaluator: request frames with unique `id` for `command`, file `path` read,
  and base64 file write (`content_b64`).
- LocalWorkspaceBridge mirrors the same interface directly against a local directory for
  offline unit tests and Wake-Sleep development runs.
"""

from __future__ import annotations

import base64
import itertools
import json
import re
import subprocess
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class TaskLimits:
    agent_timeout_sec: int = 21600
    exec_timeout_sec: int = 600
    max_output_bytes: int = 100_000
    max_write_bytes: int = 10_000_000

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "TaskLimits":
        if not data:
            return cls()
        return cls(
            agent_timeout_sec=int(data.get("agent_timeout_sec", 21600)),
            exec_timeout_sec=int(data.get("exec_timeout_sec", 600)),
            max_output_bytes=int(data.get("max_output_bytes", 100_000)),
            max_write_bytes=int(data.get("max_write_bytes", 10_000_000)),
        )


@dataclass(frozen=True)
class TaskMessage:
    session: str
    instruction: str
    workdir: str = "/app"
    protocol: int = 1
    limits: TaskLimits = field(default_factory=TaskLimits)
    mcp_servers: list[dict[str, Any]] = field(default_factory=list)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "TaskMessage":
        if payload.get("type") != "task":
            raise ValueError(f"Expected frame type 'task', got {payload.get('type')!r}")
        return cls(
            session=str(payload["session"]),
            instruction=str(payload["instruction"]),
            workdir=str(payload.get("workdir", "/app")),
            protocol=int(payload.get("protocol", 1)),
            limits=TaskLimits.from_dict(payload.get("limits")),
            mcp_servers=list(payload.get("mcp_servers", [])),
        )


@dataclass(frozen=True)
class ExecResult:
    exit_code: int
    stdout: str
    stderr: str = ""


class TaskBridge(ABC):
    """Abstract interface between the PLE-Coder harness and a task container."""

    @abstractmethod
    async def run_command(self, command: str) -> ExecResult:
        """Execute a shell command inside the task workspace."""

    @abstractmethod
    async def read_file(self, path: str) -> bytes:
        """Read a file relative to workdir (or absolute inside container)."""

    @abstractmethod
    async def write_file(self, path: str, content: bytes) -> None:
        """Write raw bytes to a file inside the task workspace."""

    async def http_request(
        self,
        url: str,
        method: str = "POST",
        headers: dict[str, str] | None = None,
        body: bytes | None = None,
        timeout_sec: int = 120,
    ) -> dict[str, Any]:
        """Send an HTTP request inside the task container (e.g., to a task MCP server)."""
        raise NotImplementedError("http_request is only supported on container bridges.")


class WebSocketTaskBridge(TaskBridge):
    """PLE Protocol v1 client over a single active WebSocket connection (`docs/protocol.md`)."""

    def __init__(self, websocket: Any) -> None:
        self._ws = websocket
        self._req_counter = 0

    async def _request(self, payload: dict[str, Any]) -> dict[str, Any]:
        self._req_counter += 1
        req_id = str(self._req_counter)
        frame = {"id": req_id, **payload}
        await self._ws.send(json.dumps(frame))
        while True:
            raw = await self._ws.recv()
            resp = json.loads(raw)
            msg_type = resp.get("type")
            if msg_type == "cancel":
                raise TimeoutError(f"Evaluator cancelled task: {resp.get('reason', 'timeout')}")
            if msg_type == "result" and str(resp.get("id")) == req_id:
                if resp.get("ok") is False and resp.get("error"):
                    raise RuntimeError(f"Evaluator error for {req_id}: {resp['error']}")
                return resp

    async def run_command(self, command: str, timeout_sec: int = 120) -> ExecResult:
        resp = await self._request({"type": "exec", "command": command, "timeout_sec": timeout_sec})
        # Protocol v1 combines stdout+stderr into `output`
        output = str(resp.get("output", resp.get("stdout", "")))
        return ExecResult(
            exit_code=int(resp.get("exit_code", 0)),
            stdout=output,
            stderr=str(resp.get("stderr", "")),
        )

    async def read_file(self, path: str) -> bytes:
        resp = await self._request({"type": "read_file", "path": path})
        if "content_b64" in resp and resp["content_b64"] is not None:
            return base64.b64decode(resp["content_b64"])
        return str(resp.get("content", "")).encode("utf-8")

    async def write_file(self, path: str, content: bytes, append: bool = False) -> None:
        encoded = base64.b64encode(content).decode("ascii")
        await self._request(
            {"type": "write_file", "path": path, "content_b64": encoded, "append": append}
        )

    async def http_request(
        self,
        url: str,
        method: str = "POST",
        headers: dict[str, str] | None = None,
        body: bytes | None = None,
        timeout_sec: int = 120,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "type": "http",
            "method": method.upper(),
            "url": url,
            "timeout_sec": timeout_sec,
        }
        if headers:
            payload["headers"] = dict(headers)
        if body is not None:
            payload["body_b64"] = base64.b64encode(body).decode("ascii")
        resp = await self._request(payload)
        raw_b64 = resp.get("body_b64") or ""
        return {
            "status": int(resp.get("status", 0)),
            "headers": dict(resp.get("headers") or {}),
            "body": base64.b64decode(raw_b64) if raw_b64 else b"",
            "truncated": bool(resp.get("truncated", False)),
        }


class MCPError(RuntimeError):
    """Raised on MCP Streamable HTTP transport or JSON-RPC errors."""


class MCPClient:
    """Zero-dependency Streamable HTTP MCP client over PLE Protocol v1 `http` requests."""

    PROTOCOL_VERSION = "2025-03-26"

    def __init__(self, bridge: TaskBridge, url: str, timeout_sec: int = 120) -> None:
        self.bridge = bridge
        self.url = url
        self.timeout_sec = timeout_sec
        self.headers: dict[str, str] = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        self._ids = itertools.count(1)
        self._initialized = False
        self._cached_tools: list[dict[str, Any]] | None = None

    @staticmethod
    def parse_messages(body: str) -> list[dict[str, Any]]:
        """Parse JSON-RPC messages from either raw JSON or SSE (`data:`) payloads."""
        text = body.strip()
        if not text:
            return []
        if text.startswith(("{", "[")):
            chunks = [text]
        else:
            chunks = [
                "\n".join(
                    line[5:].lstrip()
                    for line in block.splitlines()
                    if line.startswith("data:")
                )
                for block in re.split(r"\r?\n\r?\n", text)
            ]
        found: list[dict[str, Any]] = []
        for chunk in chunks:
            if not chunk.strip():
                continue
            try:
                data = json.loads(chunk)
            except ValueError:
                continue
            for item in (data if isinstance(data, list) else [data]):
                if isinstance(item, dict):
                    found.append(item)
        return found

    async def rpc(
        self,
        method: str,
        params: dict[str, Any] | None = None,
        notify: bool = False,
    ) -> dict[str, Any] | None:
        msg: dict[str, Any] = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        if not notify:
            msg["id"] = next(self._ids)

        reply = await self.bridge.http_request(
            url=self.url,
            method="POST",
            headers=dict(self.headers),
            body=json.dumps(msg).encode("utf-8"),
            timeout_sec=self.timeout_sec,
        )
        if reply.get("truncated"):
            raise MCPError(f"{method}: response truncated past protocol limit")
        for k, v in reply.get("headers", {}).items():
            if k.lower() == "mcp-session-id":
                self.headers["Mcp-Session-Id"] = str(v)
        if notify:
            return None
        body_text = reply["body"].decode("utf-8", errors="replace")
        if int(reply.get("status", 0)) >= 400:
            raise MCPError(f"{method}: HTTP {reply['status']}: {body_text[:300]}")
        for ans in self.parse_messages(body_text):
            if ans.get("id") == msg["id"]:
                if "error" in ans:
                    raise MCPError(f"{method}: {ans['error']}")
                res = ans.get("result")
                return res if isinstance(res, dict) else {"value": res}
        raise MCPError(f"{method}: no matching JSON-RPC reply in {body_text[:300]!r}")

    async def ensure_initialized(self) -> None:
        if self._initialized:
            return
        res = await self.rpc(
            "initialize",
            {
                "protocolVersion": self.PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "ple-coder", "version": "1.0"},
            },
        )
        ver = (res or {}).get("protocolVersion")
        self.headers["MCP-Protocol-Version"] = (
            ver if isinstance(ver, str) and ver else self.PROTOCOL_VERSION
        )
        await self.rpc("notifications/initialized", notify=True)
        self._initialized = True

    async def list_tools(self, max_pages: int = 50) -> list[dict[str, Any]]:
        await self.ensure_initialized()
        if self._cached_tools is not None:
            return self._cached_tools
        tools: list[dict[str, Any]] = []
        cursor: str | None = None
        for _ in range(max_pages):
            page = await self.rpc("tools/list", {"cursor": cursor} if cursor else {}) or {}
            found = page.get("tools") if isinstance(page.get("tools"), list) else []
            for t in found:
                if isinstance(t, dict) and isinstance(t.get("name"), str) and t["name"]:
                    tools.append(
                        {
                            "name": t["name"],
                            "description": str(t.get("description") or ""),
                            "inputSchema": (
                                t["inputSchema"] if isinstance(t.get("inputSchema"), dict) else {}
                            ),
                        }
                    )
            cursor = page.get("nextCursor")
            if not cursor:
                break
        self._cached_tools = tools
        return tools

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        await self.ensure_initialized()
        res = await self.rpc("tools/call", {"name": name, "arguments": arguments})
        return res or {}


class LocalWorkspaceBridge(TaskBridge):
    """Local filesystem implementation of TaskBridge for offline testing & Wake-Sleep runs."""

    def __init__(self, workdir: str | Path, timeout_sec: int = 60) -> None:
        self.workdir = Path(workdir).resolve()
        self.timeout_sec = timeout_sec

    def _resolve(self, path: str) -> Path:
        candidate = Path(path)
        if not candidate.is_absolute():
            candidate = (self.workdir / candidate).resolve()
        else:
            candidate = candidate.resolve()
        # Prevent escaping the workspace root during local tests.
        if self.workdir not in candidate.parents and candidate != self.workdir:
            raise PermissionError(f"Path {candidate} escapes workspace {self.workdir}")
        return candidate

    async def run_command(self, command: str) -> ExecResult:
        proc = subprocess.run(
            command,
            shell=True,
            cwd=str(self.workdir),
            capture_output=True,
            text=True,
            timeout=self.timeout_sec,
        )
        return ExecResult(
            exit_code=proc.returncode,
            stdout=proc.stdout,
            stderr=proc.stderr,
        )

    async def read_file(self, path: str) -> bytes:
        return self._resolve(path).read_bytes()

    async def write_file(self, path: str, content: bytes) -> None:
        target = self._resolve(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
