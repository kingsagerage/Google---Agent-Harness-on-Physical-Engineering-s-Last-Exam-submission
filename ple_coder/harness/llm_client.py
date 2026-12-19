"""Pluggable LLM client interface for PLE-Coder.

Supports:
- `GeminiLLMClient`: Direct Google Gemini Generative Language REST API (zero external deps).
- `OpenAICompatibleLLMClient`: Vertex AI / OpenAI-compatible proxy gateways.
- `ScriptedMockLLMClient`: Deterministic scripted model for offline tests & simulations.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import time
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Sequence


from ple_coder.harness.flexible_dispatch import model_supports_reasoning_effort


def get_env_var(name: str, default: str = "") -> str:
    """Read env var from process environment, falling back to Windows HKCU\\Environment if unset."""
    val = os.environ.get(name)
    if val:
        return val
    if os.name == "nt":
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
                reg_val, _ = winreg.QueryValueEx(key, name)
                if isinstance(reg_val, str) and reg_val:
                    return reg_val
        except OSError:
            pass
    return default


@dataclass(frozen=True)
class AgentAction:
    action: str  # tree_inspect | leaf_run | crystallize_leaf | run_command | read_file | write_file | finish
    args: dict[str, Any]
    thought: str = ""


def parse_action_json(raw_text: str) -> AgentAction:
    """Parse an LLM JSON action response, tolerating thinking blocks, markdown fences, and control chars."""
    cleaned = re.sub(r"<thought>.*?</thought>", "", raw_text, flags=re.DOTALL | re.IGNORECASE).strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, flags=re.DOTALL)
    if fence:
        cleaned = fence.group(1)
    else:
        first_brace = cleaned.find("{")
        last_brace = cleaned.rfind("}")
        if first_brace != -1 and last_brace > first_brace:
            cleaned = cleaned[first_brace : last_brace + 1]

    try:
        parsed = json.loads(cleaned, strict=False)
    except json.JSONDecodeError:
        # Escape raw control chars outside JSON escapes and retry
        repaired = re.sub(r"[\x00-\x1f]", lambda m: f"\\u{ord(m.group(0)):04x}", cleaned)
        parsed = json.loads(repaired, strict=False)

    return AgentAction(
        action=str(parsed["action"]),
        args=dict(parsed.get("args", {})),
        thought=str(parsed.get("thought", "")),
    )


class QuotaExhaustedError(RuntimeError):
    """Raised when an LLM endpoint reports a non-recoverable daily/hard quota exhaustion."""


def _is_daily_quota_error(err_body: str) -> bool:
    """Detect non-recoverable daily/zero quota exhaustion vs transient per-minute rate limits."""
    low = err_body.lower()
    if any(tok in low for tok in ("perminute", "per_minute", "requests per minute")):
        return False
    if any(tok in low for tok in ("perday", "per_day", "requests per day", "daily limit", "limit: 0")):
        return True
    return False


def _parse_retry_delay_sec(err_body: str, default_sec: float) -> float:
    """Extract server-suggested retry wait seconds from JSON retryDelay or 'Please retry in Xms/Xs'."""
    m = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', err_body)
    if m:
        return max(1.0, float(m.group(1)) + 1.5)
    m2 = re.search(r"Please retry in\s+(\d+(?:\.\d+)?)\s*(ms|s)\b", err_body, flags=re.IGNORECASE)
    if m2:
        val = float(m2.group(1))
        unit = m2.group(2).lower()
        return max(1.5, (val / 1000.0 if unit == "ms" else val) + 1.5)
    return default_sec


class LLMClient(ABC):
    """Frozen foundation model interface (no weight updates permitted under PLE rules)."""

    model: str = "unknown"
    last_usage: dict[str, Any] | None = None

    @abstractmethod
    async def next_action(self, messages: list[dict[str, str]]) -> AgentAction:
        """Given conversation history, return the next structured tool action."""

    async def next_actions(
        self,
        messages: list[dict[str, Any]],
        max_batch: int = 6,
        reasoning_effort: str | None = None,
    ) -> list[AgentAction]:
        """Theorems 93 & 104: Return 1..max_batch actions emitted in a single LLM turn."""
        return [await self.next_action(messages)]


class FallbackLLMClient(LLMClient):
    """Stateful fallback wrapper that switches to the next model upon daily QuotaExhaustedError."""

    def __init__(self, clients: Sequence[LLMClient], verbose: bool = True) -> None:
        if not clients:
            raise ValueError("FallbackLLMClient requires at least one client")
        self._clients = list(clients)
        self._idx = 0
        self.verbose = verbose
        self.models_used: list[str] = []

    @property
    def active_client(self) -> LLMClient:
        return self._clients[self._idx]

    @property
    def model(self) -> str:  # type: ignore[override]
        return getattr(self.active_client, "model", f"client-{self._idx}")

    async def next_action(self, messages: list[dict[str, str]]) -> AgentAction:
        acts = await self.next_actions(messages, max_batch=1)
        return acts[0]

    async def next_actions(
        self,
        messages: list[dict[str, Any]],
        max_batch: int = 6,
        reasoning_effort: str | None = None,
    ) -> list[AgentAction]:
        last_err: Exception | None = None
        while self._idx < len(self._clients):
            client = self._clients[self._idx]
            cur_name = getattr(client, "model", f"client-{self._idx}")
            try:
                actions = await client.next_actions(
                    messages,
                    max_batch=max_batch,
                    reasoning_effort=reasoning_effort,
                )
                self.last_usage = getattr(client, "last_usage", None)
                if cur_name not in self.models_used:
                    self.models_used.append(cur_name)
                return actions
            except (QuotaExhaustedError, TimeoutError, RuntimeError) as exc:
                if isinstance(exc, RuntimeError) and not isinstance(exc, QuotaExhaustedError):
                    msg = str(exc)
                    if not any(code in msg for code in ("HTTP 503", "HTTP 429", "HTTP 500", "HTTP 404")):
                        raise
                last_err = exc
                if self._idx + 1 < len(self._clients):
                    next_name = getattr(self._clients[self._idx + 1], "model", f"client-{self._idx + 1}")
                    if self.verbose:
                        print(
                            f"  [FALLBACK] {cur_name} unavailable ({type(exc).__name__}) -> switching to {next_name}",
                            flush=True,
                        )
                    self._idx += 1
                    continue
                raise
        raise QuotaExhaustedError(f"All fallback LLM clients exhausted: {last_err}")


class ScriptedMockLLMClient(LLMClient):
    """Deterministic scripted model for offline unit testing and Wake-Sleep verification."""

    def __init__(self, actions: Sequence[AgentAction]) -> None:
        self._actions = list(actions)
        self._cursor = 0

    async def next_action(self, messages: list[dict[str, str]]) -> AgentAction:
        if self._cursor >= len(self._actions):
            return AgentAction(action="finish", args={"summary": "Completed scripted run."})
        act = self._actions[self._cursor]
        self._cursor += 1
        return act


class GeminiLLMClient(LLMClient):
    """Zero-dependency HTTP adapter for Google Gemini `generateContent` REST endpoints."""

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-3.1-flash-lite",
        endpoint: str = "https://generativelanguage.googleapis.com/v1beta",
        temperature: float = 0.0,
        timeout_sec: int = 90,
        min_request_interval_sec: float = 1.5,
        thinking_level: str | None = None,
    ) -> None:
        if not api_key:
            raise ValueError("GeminiLLMClient requires a non-empty api_key")
        self.api_key = api_key
        self.model = model.removeprefix("google-cloud/").removeprefix("models/")
        self.endpoint = endpoint.rstrip("/")
        self.temperature = temperature
        self.timeout_sec = timeout_sec
        self.min_request_interval_sec = min_request_interval_sec
        self.thinking_level = thinking_level
        self._last_call_ts = 0.0

    def _build_request_body(
        self,
        messages: list[dict[str, Any]],
        reasoning_effort: str | None = None,
    ) -> dict[str, Any]:
        system_parts: list[dict[str, str]] = []
        contents: list[dict[str, Any]] = []
        for msg in messages:
            role = msg["role"]
            content = msg["content"]
            if role == "system":
                system_parts.append({"text": str(content)})
            else:
                g_role = "model" if role == "assistant" else "user"
                if isinstance(content, list):
                    parts: list[dict[str, Any]] = []
                    for blk in content:
                        if not isinstance(blk, dict):
                            continue
                        if blk.get("type") == "text":
                            parts.append({"text": str(blk.get("text", ""))})
                        elif blk.get("type") == "image_url":
                            url_str = str((blk.get("image_url") or {}).get("url") or "")
                            if url_str.startswith("data:") and ";base64," in url_str:
                                header, b64_data = url_str.split(";base64,", 1)
                                mime = header.removeprefix("data:") or "image/png"
                                parts.append({"inlineData": {"mimeType": mime, "data": b64_data}})
                    contents.append({"role": g_role, "parts": parts or [{"text": ""}]})
                else:
                    contents.append({"role": g_role, "parts": [{"text": str(content)}]})

        gen_cfg: dict[str, Any] = {
            "temperature": self.temperature,
            "responseMimeType": "application/json",
        }
        eff = reasoning_effort or self.thinking_level
        if eff and eff.lower() in ("low", "medium", "high"):
            gen_cfg["thinkingConfig"] = {"thinkingLevel": eff.lower()}

        body: dict[str, Any] = {
            "contents": contents,
            "generationConfig": gen_cfg,
        }
        if system_parts:
            body["systemInstruction"] = {"parts": system_parts}
        return body

    def _sync_call(
        self,
        messages: list[dict[str, Any]],
        reasoning_effort: str | None = None,
    ) -> AgentAction:
        url = f"{self.endpoint}/models/{self.model}:generateContent?key={self.api_key}"
        payload = json.dumps(self._build_request_body(messages, reasoning_effort=reasoning_effort)).encode("utf-8")
        last_err: Exception | None = None
        for attempt in range(6):
            elapsed = time.monotonic() - self._last_call_ts
            if self._last_call_ts > 0.0 and elapsed < self.min_request_interval_sec:
                time.sleep(self.min_request_interval_sec - elapsed)
            self._last_call_ts = time.monotonic()

            req = urllib.request.Request(
                url,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                um = body.get("usageMetadata") or {}
                if um:
                    self.last_usage = {
                        "model": self.model,
                        "input_tokens": int(um.get("promptTokenCount") or 0),
                        "output_tokens": int(um.get("candidatesTokenCount") or 0),
                        "cache_read_tokens": int(um.get("cachedContentTokenCount") or 0),
                    }
                parts = body["candidates"][0]["content"]["parts"]
                non_thought = [p["text"] for p in parts if "text" in p and not p.get("thought")]
                text = non_thought[-1] if non_thought else parts[-1]["text"]
                return parse_action_json(text)
            except urllib.error.HTTPError as exc:
                err_body = exc.read().decode("utf-8", errors="replace")[:2500]
                if exc.code == 429 and _is_daily_quota_error(err_body):
                    raise QuotaExhaustedError(
                        f"Gemini daily quota exhausted (HTTP 429) for model={self.model}: {err_body[:400]}"
                    ) from exc
                last_err = RuntimeError(f"Gemini HTTP {exc.code} for model={self.model}: {err_body[:500]}")
                backoff_schedule = (3.0, 6.0, 12.0, 20.0, 30.0)
                if exc.code in (429, 500, 503) and attempt < len(backoff_schedule):
                    wait_s = _parse_retry_delay_sec(err_body, backoff_schedule[attempt])
                    time.sleep(wait_s)
                    continue
                raise last_err from exc
            except (json.JSONDecodeError, KeyError, ValueError):
                raise
            except Exception as exc:
                last_err = exc
                if attempt < 2:
                    time.sleep(2.0 * (attempt + 1))
                    continue
                raise
        raise RuntimeError(f"Gemini request failed after retries: {last_err}")

    async def next_action(self, messages: list[dict[str, str]]) -> AgentAction:
        return await asyncio.to_thread(self._sync_call, messages)

    async def next_actions(
        self,
        messages: list[dict[str, Any]],
        max_batch: int = 6,
        reasoning_effort: str | None = None,
    ) -> list[AgentAction]:
        return [await asyncio.to_thread(self._sync_call, messages, reasoning_effort)]


PLE_CODER_OPENAI_TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "tree_inspect",
            "description": "Inspect a Skill Tree branch or leaf to discover verified deterministic code leaves and their input contracts.",
            "parameters": {
                "type": "object",
                "properties": {"node_id": {"type": "string", "description": "Branch or leaf ID (e.g. 'shared', 'domains', 'domains.structural', 'verify')."}},
                "required": ["node_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "leaf_run",
            "description": "Execute a verified deterministic Skill Tree Python leaf with typed arguments.",
            "parameters": {
                "type": "object",
                "properties": {
                    "leaf_id": {"type": "string", "description": "Full leaf ID (e.g. 'domains.structural.steel_deck_design')."},
                    "leaf_args": {"type": "object", "description": "Arguments matching the leaf's input contract."},
                },
                "required": ["leaf_id", "leaf_args"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "crystallize_leaf",
            "description": "Create and mount a task-local verified Python leaf when a new engineering formula will be evaluated repeatedly.",
            "parameters": {
                "type": "object",
                "properties": {
                    "leaf_id": {"type": "string"},
                    "title": {"type": "string"},
                    "summary": {"type": "string"},
                    "code": {"type": "string"},
                    "contract": {"type": "object"},
                    "verification_tests": {"type": "array", "items": {"type": "object"}},
                    "expected_calls": {"type": "integer"},
                },
                "required": ["leaf_id", "code", "verification_tests"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Run a shell command inside the task container.",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string"}},
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a file inside the task container (PDF/XLSX/DOCX are auto-extracted to text).",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write UTF-8 text content to a file inside the task container.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "inspect_visual",
            "description": (
                "Visually inspect an engineering drawing, PDF page, DXF plan, or PNG/JPG image via multimodal vision. "
                "Supports optional normalized crop=[x0,y0,x1,y1] in [0,1] for 3x DPI zoom into title blocks, revision dates, "
                "schedules, or floor-plan device symbols."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to .pdf, .dxf, .png, .jpg, .webp, or .tif file inside the container."},
                    "page": {"type": "integer", "description": "1-indexed PDF page number (default 1)."},
                    "crop": {
                        "type": "array",
                        "items": {"type": "number"},
                        "description": "Optional normalized [x0, y0, x1, y1] bounding box in [0, 1] (e.g. [0.65, 0.70, 1.0, 1.0] for bottom-right title/revision block).",
                    },
                    "tile": {
                        "type": "string",
                        "description": "Optional overlapping grid shorthand: '2x2:1'..'2x2:4', '3x3:1'..'3x3:9', or 'title_block' (Theorem 78 Nyquist zoom for dense drawings).",
                    },
                    "max_dim": {"type": "integer", "description": "Max output pixel dimension (default 1536, max 2048)."},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "provenance_search",
            "description": (
                "Search both the workspace files (.md/.txt/.csv/.json/.docx/.xlsx) AND all read-only MCP channels "
                "(mail, chat, RFIs, registers, drive) simultaneously for an entity ID, RFI number, drawing tag, or keyword "
                "to trace 1-hop/2-hop cross-channel provenance overrides and revision conflicts."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Entity ID, RFI/Item number, drawing sheet tag, or keyword to trace across all channels."},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "mcp_list_tools",
            "description": "List available tools on a task MCP server.",
            "parameters": {
                "type": "object",
                "properties": {
                    "server": {"type": "string"},
                    "query": {"type": "string"},
                },
                "required": ["server"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "mcp_call",
            "description": "Invoke a tool on a task MCP server.",
            "parameters": {
                "type": "object",
                "properties": {
                    "server": {"type": "string"},
                    "tool": {"type": "string"},
                    "arguments": {"type": "object"},
                },
                "required": ["server", "tool"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "finish",
            "description": "Complete the task after all deliverables are computed, populated, verified, and packaged.",
            "parameters": {
                "type": "object",
                "properties": {"summary": {"type": "string"}},
                "required": ["summary"],
            },
        },
    },
]


def parse_openai_message_to_actions(
    message: dict[str, Any],
    max_batch: int = 6,
) -> list[AgentAction]:
    """Theorems 41 & 93: Parse 1..max_batch native OpenAI tool_calls, falling back to JSON text."""
    tool_calls = message.get("tool_calls")
    if isinstance(tool_calls, list) and tool_calls:
        thought_raw = message.get("content")
        thought = str(thought_raw).strip() if isinstance(thought_raw, str) else ""
        cap = max(1, int(max_batch))
        parsed_actions: list[AgentAction] = []
        for idx, tc in enumerate(tool_calls[:cap]):
            fn = tc.get("function") if isinstance(tc, dict) else None
            if not (isinstance(fn, dict) and fn.get("name")):
                continue
            raw_args = fn.get("arguments", {})
            if isinstance(raw_args, dict):
                parsed_args = raw_args
            elif isinstance(raw_args, str) and raw_args.strip():
                try:
                    parsed_args = json.loads(raw_args, strict=False)
                except json.JSONDecodeError:
                    repaired = re.sub(r"[\x00-\x1f]", lambda m: f"\\u{ord(m.group(0)):04x}", raw_args)
                    parsed_args = json.loads(repaired, strict=False)
            else:
                parsed_args = {}
            parsed_actions.append(
                AgentAction(
                    action=str(fn["name"]),
                    args=dict(parsed_args) if isinstance(parsed_args, dict) else {},
                    thought=thought if idx == 0 else "",
                )
            )
        if parsed_actions:
            return parsed_actions
    content = message.get("content")
    if isinstance(content, list):
        content = "\n".join(str(blk.get("text", "")) for blk in content if isinstance(blk, dict))
    return [parse_action_json(str(content or ""))]


def parse_openai_message_to_action(message: dict[str, Any]) -> AgentAction:
    """Theorem 41: Parse native OpenAI tool_calls first, falling back seamlessly to JSON text."""
    return parse_openai_message_to_actions(message, max_batch=1)[0]


def _apply_claude_cache_breakpoints(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Theorem 42: Attach ephemeral cache_control breakpoints on system prompt and newest message."""
    out: list[dict[str, Any]] = []
    n = len(messages)
    for idx, msg in enumerate(messages):
        content = msg.get("content", "")
        if (idx == 0 or idx == n - 1) and isinstance(content, str):
            out.append(
                {
                    **msg,
                    "content": [
                        {
                            "type": "text",
                            "text": content,
                            "cache_control": {"type": "ephemeral"},
                        }
                    ],
                }
            )
        elif (idx == 0 or idx == n - 1) and isinstance(content, list):
            new_blocks = [dict(b) if isinstance(b, dict) else b for b in content]
            for b in reversed(new_blocks):
                if isinstance(b, dict) and b.get("type") == "text":
                    b["cache_control"] = {"type": "ephemeral"}
                    break
            out.append({**msg, "content": new_blocks})
        else:
            out.append(dict(msg))
    return out


def build_openai_request_body(
    model: str,
    messages: list[dict[str, Any]],
    use_native_tools: bool = False,
    reasoning_effort: str | None = None,
) -> dict[str, Any]:
    """Theorems 41-43 & 104: Build model-safe OpenAI-compatible request payload with Flexible Dispatch.

    - Claude models: omit temperature/top_p/response_format/reasoning_effort, set max_tokens=32000,
      inject ephemeral cache_control breakpoints, and attach native tool schemas.
    - Gemini 4 (Argon/Carbon/Neon/Hydrogen) / Gemini 3 / GPT-OSS: set temperature=0.0, omit
      thinkingBudget, apply phase-adaptive `reasoning_effort` ('low'|'medium'|'high') when supplied
      (defaulting Argon to 'high'), and use native tools or json_object.
    - Gemma / Llama / GLM: omit reasoning_effort to avoid HTTP 400.
    """
    low = model.lower()
    is_claude = "claude" in low
    if is_claude:
        return {
            "model": model,
            "messages": _apply_claude_cache_breakpoints(messages),
            "max_tokens": 32000,
            "tools": PLE_CODER_OPENAI_TOOLS,
            "tool_choice": "auto",
        }
    body: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": 0.0,
    }
    eff = (reasoning_effort or "").strip().lower()
    if eff in ("low", "medium", "high") and model_supports_reasoning_effort(model):
        body["reasoning_effort"] = eff
    elif "argon" in low:
        body["reasoning_effort"] = "high"
    if use_native_tools:
        body["tools"] = PLE_CODER_OPENAI_TOOLS
        body["tool_choice"] = "auto"
    else:
        body["response_format"] = {"type": "json_object"}
    return body


class OpenAICompatibleLLMClient(LLMClient):
    """Minimal zero-dependency HTTP adapter for OpenAI-compatible / Vertex proxy endpoints."""

    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str = "",
        timeout_sec: int = 600,
        use_native_tools: bool | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.timeout_sec = timeout_sec
        if use_native_tools is None:
            env_flag = get_env_var("PLE_CODER_NATIVE_TOOLS", "1").strip().lower()
            self.use_native_tools = env_flag in ("1", "true", "yes") or ("claude" in model.lower())
        else:
            self.use_native_tools = bool(use_native_tools)
        env_tpm = get_env_var("PLE_CODER_TPM_LIMIT", "").strip()
        if env_tpm.isdigit():
            self.tpm_limit = int(env_tpm)
        elif "gemma" in model.lower():
            self.tpm_limit = 13_500  # Stay safely under Gemma 4 free-tier 16,000 TPM ceiling
        else:
            self.tpm_limit = 0
        self._recent_token_events: list[tuple[float, int]] = []
        self._reasoning_effort_rejected = False

    def _pace_for_tpm(self, est_tokens: int) -> None:
        """Sliding-window 62s token-bucket pacer for tight-TPM models (e.g. Gemma 4 16k TPM)."""
        if self.tpm_limit <= 0:
            return
        while True:
            now = time.monotonic()
            self._recent_token_events = [(t, n) for (t, n) in self._recent_token_events if (now - t) < 62.0]
            used = sum(n for _, n in self._recent_token_events)
            if not self._recent_token_events or (used + est_tokens) <= self.tpm_limit:
                self._recent_token_events.append((now, est_tokens))
                return
            oldest_t = self._recent_token_events[0][0]
            wait_s = max(1.0, 62.5 - (now - oldest_t))
            time.sleep(min(wait_s, 63.0))

    def _estimate_request_tokens(self, messages: list[dict[str, Any]], payload_bytes: int) -> int:
        """Estimate request tokens accurately even when ephemeral base64 image_url blocks are attached."""
        img_count = 0
        b64_bytes = 0
        for m in messages:
            c = m.get("content")
            if isinstance(c, list):
                for blk in c:
                    if isinstance(blk, dict) and blk.get("type") == "image_url":
                        img_count += 1
                        url_str = str((blk.get("image_url") or {}).get("url") or "")
                        b64_bytes += len(url_str)
        text_bytes = max(0, payload_bytes - b64_bytes)
        return max(500, text_bytes // 4 + 300 + img_count * 1200)

    def _sync_call_actions(
        self,
        messages: list[dict[str, Any]],
        max_batch: int = 6,
        reasoning_effort: str | None = None,
    ) -> list[AgentAction]:
        active_effort = None if self._reasoning_effort_rejected else reasoning_effort
        req_body = build_openai_request_body(
            model=self.model,
            messages=messages,
            use_native_tools=self.use_native_tools,
            reasoning_effort=active_effort,
        )
        payload = json.dumps(req_body).encode("utf-8")
        self._pace_for_tpm(self._estimate_request_tokens(messages, len(payload)))
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        url = f"{self.base_url}/chat/completions"
        # Theorem 31: 201s cumulative backoff covers full 60s sliding TPM windows + transient 503 demand spikes
        backoff_schedule = (5.0, 12.0, 22.0, 35.0, 62.0, 65.0)
        last_err: Exception | None = None
        for attempt in range(len(backoff_schedule) + 1):
            req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                u = body.get("usage") or {}
                if u:
                    p_det = u.get("prompt_tokens_details") or {}
                    real_in = int(u.get("prompt_tokens") or u.get("input_tokens") or 0)
                    self.last_usage = {
                        "model": str(body.get("model") or self.model),
                        "input_tokens": real_in,
                        "output_tokens": int(u.get("completion_tokens") or u.get("output_tokens") or 0),
                        "cache_read_tokens": int(
                            p_det.get("cached_tokens")
                            or u.get("cache_read_input_tokens")
                            or u.get("cache_read_tokens")
                            or 0
                        ),
                    }
                    if self._recent_token_events and real_in > 0:
                        ts0, est0 = self._recent_token_events[-1]
                        self._recent_token_events[-1] = (ts0, max(est0, real_in))
                msg = body["choices"][0]["message"]
                return parse_openai_message_to_actions(msg, max_batch=max_batch)
            except urllib.error.HTTPError as exc:
                err_body = exc.read().decode("utf-8", errors="replace")[:2500]
                if (
                    exc.code == 400
                    and "reasoning_effort" in req_body
                    and any(k in err_body.lower() for k in ("reasoning_effort", "thinking", "unsupported", "unknown"))
                ):
                    # Self-healing fallback: strip reasoning_effort cleanly and never crash on HTTP 400
                    self._reasoning_effort_rejected = True
                    req_body.pop("reasoning_effort", None)
                    payload = json.dumps(req_body).encode("utf-8")
                    continue
                if exc.code == 429 and _is_daily_quota_error(err_body):
                    raise QuotaExhaustedError(
                        f"OpenAI-compat daily quota exhausted (HTTP 429) for model={self.model}: {err_body[:400]}"
                    ) from exc
                last_err = RuntimeError(f"OpenAI-compat HTTP {exc.code} for model={self.model}: {err_body[:800]}")
                if exc.code in (429, 500, 502, 503, 504) and attempt < len(backoff_schedule):
                    # On TPM exhaustion, enforce escalating window wait even if server reports short ms jitter
                    wait_s = max(
                        backoff_schedule[attempt],
                        _parse_retry_delay_sec(err_body, backoff_schedule[attempt]),
                    )
                    time.sleep(wait_s)
                    continue
                raise last_err from exc
            except (json.JSONDecodeError, KeyError, ValueError):
                raise
            except Exception as exc:
                last_err = exc
                if attempt < 2:
                    time.sleep(2.0 * (attempt + 1))
                    continue
                raise
        raise RuntimeError(f"OpenAI-compat request failed after retries: {last_err}")

    def _sync_call(self, messages: list[dict[str, Any]]) -> AgentAction:
        return self._sync_call_actions(messages, max_batch=1)[0]

    async def next_action(self, messages: list[dict[str, str]]) -> AgentAction:
        return await asyncio.to_thread(self._sync_call, messages)

    async def next_actions(
        self,
        messages: list[dict[str, Any]],
        max_batch: int = 6,
        reasoning_effort: str | None = None,
    ) -> list[AgentAction]:
        return await asyncio.to_thread(self._sync_call_actions, messages, max_batch, reasoning_effort)


def build_llm_client_from_env(model_override: str | None = None) -> LLMClient:
    """Instantiate the appropriate LLM backend from official PLE container or local env vars."""
    base_url = (
        get_env_var("MODEL_BASE_URL")
        or get_env_var("OPENAI_BASE_URL")
        or get_env_var("PLE_MODEL_BASE_URL")
    )
    model = (
        model_override
        or get_env_var("MODEL_NAME")
        or get_env_var("PLE_MODEL_NAME", "gemini-3.8-flash")
    )
    api_key = (
        get_env_var("MODEL_API_KEY")
        or get_env_var("OPENAI_API_KEY")
        or get_env_var("PLE_MODEL_API_KEY")
    )
    gemini_key = get_env_var("GEMINI_API_KEY") or get_env_var("GOOGLE_API_KEY")
    gemini_base = get_env_var("GOOGLE_GEMINI_BASE_URL")

    if base_url:
        return OpenAICompatibleLLMClient(base_url=base_url, model=model, api_key=api_key)
    if gemini_key:
        endpoint = (
            f"{gemini_base.rstrip('/')}/v1beta"
            if gemini_base
            else "https://generativelanguage.googleapis.com/v1beta"
        )
        return GeminiLLMClient(api_key=gemini_key, model=model, endpoint=endpoint)
    return ScriptedMockLLMClient(
        [
            AgentAction(action="tree_inspect", args={"node_id": "root"}),
            AgentAction(
                action="finish",
                args={"summary": "No MODEL_BASE_URL or GEMINI_API_KEY set; executed dry-run trunk inspection."},
            ),
        ]
    )
