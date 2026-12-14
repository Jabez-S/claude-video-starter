"""Ask Claude for text: through the Claude Code CLI (`claude -p`) or the Anthropic API.

engine="cli"  uses your local Claude Code login (subscription or API key), no extra setup.
engine="api"  uses the `anthropic` Python SDK (`ant auth login` or ANTHROPIC_API_KEY).
engine="auto" picks the CLI when `claude` is on PATH, else the API.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile

API_MODEL = os.getenv("CLAUDE_MODEL", "claude-opus-5-5")
# Models that accept server-side refusal fallbacks (the request is retried on a fallback model).
_FALLBACK_MODELS = {"claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5", "claude-fable-5-2", "claude-fable-5-1"}


class LLMError(RuntimeError):
    pass


def pick_engine(engine: str = "auto") -> str:
    if engine != "auto":
        return engine
    return "cli" if shutil.which("claude") else "api"


def ask(prompt: str, system: str, engine: str = "auto", model: str | None = None) -> str:
    """One prompt in, Claude's text answer out."""
    if pick_engine(engine) == "cli":
        return _cli(prompt, system, model)
    return _api(prompt, system, model)


def ask_json(prompt: str, system: str, engine: str = "auto", model: str | None = None) -> dict:
    """Ask for a JSON object; if the answer does not parse, ask once more."""
    text = ask(prompt, system, engine, model)
    try:
        return parse_json(text)
    except ValueError:
        print("   the answer was not valid JSON, asking once more")
        retry = prompt + "\n\nYour last answer was not valid JSON. Answer with ONLY the JSON object."
        return parse_json(ask(retry, system, engine, model))


def parse_json(text: str) -> dict:
    """The first {...} object in a reply, tolerating a code fence or a sentence around it."""
    t = re.sub(r"^```(?:json)?\s*|\s*```\s*$", "", text.strip())
    start, end = t.find("{"), t.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in the answer")
    data = json.loads(t[start:end + 1])
    if not isinstance(data, dict):
        raise ValueError("the answer is not a JSON object")
    return data


# ---- Claude Code CLI ---------------------------------------------------------------------

def _cli_env() -> dict:
    # Started from inside a Claude Code session, the child must not inherit that session's
    # variables (CLAUDECODE, CLAUDE_CODE_*). Keep only where the login lives.
    return {k: v for k, v in os.environ.items()
            if not k.upper().startswith("CLAUDE") or k.upper() == "CLAUDE_CONFIG_DIR"}


def _cli(prompt: str, system: str, model: str | None) -> str:
    exe = shutil.which("claude")
    if not exe:
        raise LLMError("Claude Code CLI not found. Install it (https://claude.com/claude-code) "
                       "or use --engine api.")
    # No tools: Claude only writes. The prompt goes through stdin (long, and safe from shell quoting).
    cmd = [exe, "-p", "--output-format", "json", "--tools", "", "--strict-mcp-config",
           "--no-session-persistence", "--append-system-prompt", system]
    if model:
        cmd += ["--model", model]
    # An empty working folder, so no CLAUDE.md or project files end up in the context.
    with tempfile.TemporaryDirectory(prefix="videomaker-") as cwd:
        run = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8",
                             env=_cli_env(), cwd=cwd, timeout=900)
    try:
        data = json.loads(run.stdout)
    except json.JSONDecodeError:
        tail = (run.stderr or run.stdout or "").strip()[-800:]
        raise LLMError(f"claude -p failed (exit {run.returncode}): {tail}") from None
    if data.get("is_error"):
        raise LLMError(f"claude -p returned an error: {data.get('result')}")
    cost = data.get("total_cost_usd")
    if isinstance(cost, (int, float)):
        print(f"   Claude Code: ${cost:.3f} (API-equivalent; a subscription is not billed per run)")
    return data.get("result") or ""


# ---- Anthropic API -----------------------------------------------------------------------

def _api(prompt: str, system: str, model: str | None) -> str:
    try:
        import anthropic
    except ImportError:
        raise LLMError("The API engine needs the SDK: pip install anthropic") from None
    model = model or API_MODEL
    client = anthropic.Anthropic()   # ant auth login, or ANTHROPIC_API_KEY
    extra = {}
    if model in _FALLBACK_MODELS:
        extra = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}
    # Streaming: long answers would otherwise risk an HTTP timeout.
    with client.beta.messages.stream(
        model=model,
        max_tokens=32000,
        system=system,
        messages=[{"role": "user", "content": prompt}],
        output_config={"effort": "high"},
        **extra,
    ) as stream:
        msg = stream.get_final_message()
    if msg.stop_reason == "refusal":
        raise LLMError("Claude declined this request.")
    if msg.stop_reason == "max_tokens":
        raise LLMError("The answer was cut off (max_tokens). Try fewer beats.")
    print(f"   API: {msg.usage.input_tokens} tokens in, {msg.usage.output_tokens} out ({msg.model})")
    return "".join(b.text for b in msg.content if b.type == "text")
