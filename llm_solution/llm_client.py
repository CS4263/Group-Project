"""Model calls. ClaudeCLIClient runs the local `claude -p` command in place of a
paid API key, for testing. Another provider only needs a class with the same
`call` method returning an LLMResponse."""

import json
import subprocess
import tempfile
import time
from dataclasses import asdict, dataclass


@dataclass
class LLMResponse:
    text: str
    structured: dict | None  # set when a JSON Schema was enforced
    model: str
    latency_s: float
    input_tokens: int
    output_tokens: int
    error: str | None = None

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
            return LLMResponse("", None, self.model, latency, 0, 0,
                               error=f"exit {proc.returncode}: {(proc.stderr or proc.stdout)[:500]}")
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
            error=out.get("result") if out.get("is_error") else None,
        )
