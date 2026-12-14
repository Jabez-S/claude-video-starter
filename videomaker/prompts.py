"""The prompt text lives in prompts/*.md so it can be read, shared and edited without code.

Placeholders are $name (string.Template); anything else with a $ (like "$4.2B") is left alone.
"""
from __future__ import annotations

from pathlib import Path
from string import Template

DIR = Path(__file__).resolve().parent.parent / "prompts"


def load(name: str) -> str:
    return (DIR / f"{name}.md").read_text(encoding="utf-8").strip()


def fill(name: str, **values) -> str:
    return Template(load(name)).safe_substitute({k: str(v) for k, v in values.items()})


def system() -> str:
    # Passed on the command line to `claude -p`: one plain line, no shell metacharacters.
    return " ".join(load("system").split())
