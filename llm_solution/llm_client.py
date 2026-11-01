"""Model calls. AnthropicClient calls the Claude API and DeepSeekClient the
DeepSeek API. ClaudeCLIClient runs Claude through the local `claude -p`
command instead, for running without an API key. Another provider only needs
a class with the same `call` method returning an LLMResponse."""

import json
import os
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass

import anthropic

from .schemas import REPO_ROOT


class CallFailed(Exception):
    """The call produced no model output (spend limit, network or API error).
    This is not a planner result, so the run must not be recorded."""


@dataclass
class LLMResponse:
    text: str
    structured: dict | None  # set when a JSON Schema was enforced
    model: str
    latency_s: float
    input_tokens: int
    output_tokens: int
    error: str | None = None
    turns: int | None = None  # claude CLI turns; above 2 means hidden structured output retries
    cache_read_tokens: int = 0  # part of input_tokens served from the prompt cache (billed at 0.1x)
    cache_write_tokens: int = 0  # part of input_tokens written to the prompt cache (billed at 1.25x or 2x)

    def to_dict(self) -> dict:
        return asdict(self)


class ClaudeCLIClient:
    """Calls Claude through the Claude Code CLI in print mode.

    Tools, MCP servers, settings, hooks and session history are all disabled,
    and the process runs in an empty temporary directory, so the planner sees
    only the prompt and cannot read the answer keys or run code.
    """

    def __init__(self, model: str = "claude-opus-5-5", effort: str | None = None, timeout_s: int = 1800):
        self.model = model
        self.effort = effort  # low, medium, high, xhigh, max; None keeps the model default
        self.timeout_s = timeout_s

    def call(self, system: str, user: str, json_schema: dict | None = None,
             cache_prefix: str | None = None) -> LLMResponse:
        cmd = ["claude", "-p", "--model", self.model, "--output-format", "json",
               "--tools", "", "--setting-sources", "", "--strict-mcp-config",
               "--no-session-persistence", "--system-prompt", system]
        if self.effort is not None:
            cmd += ["--effort", self.effort]
        if json_schema is not None:
            cmd += ["--json-schema", json.dumps(json_schema)]
        start = time.monotonic()
        with tempfile.TemporaryDirectory() as cwd:
            try:
                proc = subprocess.run(cmd, input=user, capture_output=True, text=True,
                                      cwd=cwd, timeout=self.timeout_s)
            except subprocess.TimeoutExpired:
                return LLMResponse("", None, self.model, time.monotonic() - start, 0, 0,
                                   error=f"timeout after {self.timeout_s}s")
        latency = time.monotonic() - start
        try:
            out = json.loads(proc.stdout)
        except json.JSONDecodeError:
            raise CallFailed(f"exit {proc.returncode}: {(proc.stderr or proc.stdout)[:500]}")
        if out.get("is_error"):
            raise CallFailed(str(out.get("result"))[:500])
        usage = out.get("usage", {})
        models = list(out.get("modelUsage", {}))
        return LLMResponse(
            text=out.get("result") or "",
            structured=out.get("structured_output"),
            model=models[0] if models else self.model,
            latency_s=latency,
            input_tokens=usage.get("input_tokens", 0) + usage.get("cache_creation_input_tokens", 0)
            + usage.get("cache_read_input_tokens", 0),
            output_tokens=usage.get("output_tokens", 0),
            turns=out.get("num_turns"),
        )


def env_value(name: str) -> str:
    """Read a secret from the environment, falling back to the repo's .env file."""
    if os.environ.get(name):
        return os.environ[name]
    env_file = REPO_ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            key, sep, value = line.partition("=")
            if sep and key.strip() == name:
                return value.strip().strip("\"'")
    raise KeyError(f"{name} is not set in the environment or in .env")


class DeepSeekClient:
    """Calls the DeepSeek chat completions API (OpenAI compatible).

    DeepSeek's JSON mode guarantees a JSON object but does not enforce a
    schema, so with a schema the reply is JSON shaped only by the prompt.
    """

    URL = "https://api.deepseek.com/chat/completions"

    def __init__(self, model: str = "deepseek-flash", effort: str | None = None, timeout_s: int = 1800):
        self.model = model
        self.effort = effort  # low, high, max; None keeps the API default (high)
        self.timeout_s = timeout_s
        self.key = env_value("DEEPSEEK_API_TOKEN")

    def call(self, system: str, user: str, json_schema: dict | None = None,
             cache_prefix: str | None = None) -> LLMResponse:
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "max_tokens": 393216,  # the model maximum, so long reasoning is never cut off
            "stream": False,
        }
        if self.effort is not None:
            body["reasoning_effort"] = self.effort
        if json_schema is not None:
            body["response_format"] = {"type": "json_object"}
        request = urllib.request.Request(self.URL, data=json.dumps(body).encode(), headers={
            "Content-Type": "application/json", "Authorization": f"Bearer {self.key}"})
        start = time.monotonic()
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_s) as resp:
                out = json.loads(resp.read())
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            if isinstance(e, TimeoutError) or isinstance(getattr(e, "reason", None), TimeoutError):
                return LLMResponse("", None, self.model, time.monotonic() - start, 0, 0,
                                   error=f"timeout after {self.timeout_s}s")
            raise CallFailed(e.read().decode()[:500] if isinstance(e, urllib.error.HTTPError) else str(e))
        latency = time.monotonic() - start
        choice = out["choices"][0]
        text = choice["message"].get("content") or ""
        structured = None
        if json_schema is not None:
            try:
                structured = json.loads(text)
            except json.JSONDecodeError:
                structured = None  # the parser reports it from the text
        usage = out.get("usage", {})
        return LLMResponse(
            text=text,
            structured=structured if isinstance(structured, dict) else None,
            model=out.get("model", self.model),
            latency_s=latency,
            input_tokens=usage.get("prompt_tokens", 0),
            output_tokens=usage.get("completion_tokens", 0),
            error="output cut off at max_tokens" if choice.get("finish_reason") == "length" else None,
        )


class AnthropicClient:
    """Calls the Claude Messages API with CLAUDE_API_TOKEN from the environment or .env.

    No tools are offered, so the planner sees only the prompt and cannot read
    the answer keys or run code. Responses are streamed so long thinking never
    hits an HTTP timeout; timeout_s caps the whole call, which the SDK's own
    per-read timeout cannot do.

    Prompt caching never changes what the model sees, only what the input costs.
    The system prompt is the same for every case, so it is cached for an hour.
    cache_prefix is the instance text that later calls on the same case repeat
    (review, retries); it is cached for five minutes, the cheaper write.
    """

    MAX_TOKENS = 128000  # the model maximum, so long thinking is never cut off

    def __init__(self, model: str = "claude-opus-5-5", effort: str | None = None, timeout_s: int = 1800):
        self.model = model
        self.effort = effort  # low, medium, high, xhigh, max; None keeps the model default
        self.timeout_s = timeout_s
        self.client = anthropic.Anthropic(api_key=env_value("CLAUDE_API_TOKEN"))

    def call(self, system: str, user: str, json_schema: dict | None = None,
             cache_prefix: str | None = None) -> LLMResponse:
        # The installed SDK predates the output_config parameter, so it goes through extra_body.
        output_config = {}
        if self.effort is not None:
            output_config["effort"] = self.effort
        if json_schema is not None:
            output_config["format"] = {"type": "json_schema", "schema": json_schema}
        system_blocks = [{"type": "text", "text": system, "cache_control": {"type": "ephemeral", "ttl": "1h"}}]
        content = [{"type": "text", "text": user}]
        if cache_prefix and user.startswith(cache_prefix) and len(user) > len(cache_prefix):
            content = [{"type": "text", "text": cache_prefix, "cache_control": {"type": "ephemeral"}},
                       {"type": "text", "text": user[len(cache_prefix):]}]
        start = time.monotonic()
        try:
            with self.client.messages.stream(
                model=self.model, max_tokens=self.MAX_TOKENS, system=system_blocks,
                messages=[{"role": "user", "content": content}],
                extra_body={"output_config": output_config} if output_config else None,
            ) as stream:
                for _ in stream:
                    if time.monotonic() - start > self.timeout_s:
                        return LLMResponse("", None, self.model, time.monotonic() - start, 0, 0,
                                           error=f"timeout after {self.timeout_s}s")
                message = stream.get_final_message()
        except anthropic.APITimeoutError:
            return LLMResponse("", None, self.model, time.monotonic() - start, 0, 0,
                               error=f"timeout after {self.timeout_s}s")
        except (anthropic.APIStatusError, anthropic.APIConnectionError) as e:
            raise CallFailed(f"{type(e).__name__}: {str(e)[:500]}")
        latency = time.monotonic() - start
        text = next((b.text for b in message.content if b.type == "text"), "")
        structured = None
        if json_schema is not None and message.stop_reason == "end_turn":
            try:
                structured = json.loads(text)
            except json.JSONDecodeError:
                structured = None  # the parser reports it from the text
        error = None
        if message.stop_reason == "max_tokens":
            error = "output cut off at max_tokens"
        elif message.stop_reason == "refusal":
            error = "refusal"
        usage = message.usage
        return LLMResponse(
            text=text,
            structured=structured if isinstance(structured, dict) else None,
            model=message.model,
            latency_s=latency,
            input_tokens=usage.input_tokens + (usage.cache_creation_input_tokens or 0)
            + (usage.cache_read_input_tokens or 0),
            output_tokens=usage.output_tokens,
            error=error,
            cache_read_tokens=usage.cache_read_input_tokens or 0,
            cache_write_tokens=usage.cache_creation_input_tokens or 0,
        )


def make_client(model: str, effort: str | None, client: str = "api"):
    """client "cli" runs Claude models through `claude -p` instead of the API."""
    if model.startswith("deepseek"):
        return DeepSeekClient(model, effort)
    if client == "cli":
        return ClaudeCLIClient(model, effort)
    return AnthropicClient(model, effort)
