"""Claude client settings."""

from __future__ import annotations

import os
from functools import cache

import anthropic

MODEL = os.environ.get("ASSISTANT_MODEL", "claude-opus-5-5")
# If the model declines, the API reruns the request on a fallback model in the same call.
FALLBACK_BETA = "server-side-fallback-2026-07-01"


@cache
def client() -> anthropic.Anthropic:
    # Resolves ANTHROPIC_API_KEY, ANTHROPIC_AUTH_TOKEN or an `ant auth login` profile.
    return anthropic.Anthropic()


def llm_available() -> bool:
    mode = os.environ.get("ASSISTANT_MODE", "auto")
    if mode in ("llm", "offline"):
        return mode == "llm"
    return bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"))
