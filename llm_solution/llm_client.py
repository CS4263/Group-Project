"""Model calls. ClaudeCLIClient runs the local `claude -p` command in place of a
paid API key, for testing. DeepSeekClient calls the DeepSeek API. Another
provider only needs a class with the same `call` method returning an LLMResponse."""

import json
import os
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass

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

    def call(self, system: str, user: str, json_schema: dict | None = None) -> LLMResponse:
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

    def call(self, system: str, user: str, json_schema: dict | None = None) -> LLMResponse:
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


def make_client(model: str, effort: str | None):
    if model.startswith("deepseek"):
        return DeepSeekClient(model, effort)
    return ClaudeCLIClient(model, effort)
