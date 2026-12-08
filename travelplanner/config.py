"""Application paths, constants, environment, and secret lookup."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOGS_DIR = PROJECT_ROOT / "logs"

DEFAULT_EFFORT = "Low"
MAX_PLAN_ITERATIONS = 2
LLM_MAX_OUTPUT_TOKENS = 8192
MAX_PLAN_HISTORY = 10
DEFAULT_LANGFUSE_BASE_URL = "https://cloud.langfuse.com"
TRACING_DISABLED_ENV = "TRAVELPLANNER_DISABLE_TRACING"

_TRUE_VALUES = {"1", "true", "yes", "on"}


def load_environment() -> None:
    """Load the project .env without overriding real environment variables."""
    load_dotenv(PROJECT_ROOT / ".env")


def get_secret(name: str) -> str | None:
    """Read a secret from the environment, then from Streamlit secrets."""
    value = os.getenv(name)
    if value:
        return value

    try:
        import streamlit as st

        secret = st.secrets[name]
    except Exception:  # noqa: BLE001 - Streamlit is optional outside the app
        return None
    return str(secret) if secret else None


def has_openai_key() -> bool:
    return bool(get_secret("OPENAI_API_KEY"))


def has_tavily_key() -> bool:
    return bool(get_secret("TAVILY_API_KEY"))


def has_langfuse_keys() -> bool:
    return bool(get_secret("LANGFUSE_PUBLIC_KEY") and get_secret("LANGFUSE_SECRET_KEY"))


def tracing_disabled() -> bool:
    return os.getenv(TRACING_DISABLED_ENV, "").strip().lower() in _TRUE_VALUES
