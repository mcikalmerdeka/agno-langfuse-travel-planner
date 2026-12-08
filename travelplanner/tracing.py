"""Langfuse and OpenInference initialization."""

from __future__ import annotations

import logging
import os
from typing import Any

from langfuse import Langfuse
from openinference.instrumentation.agno import AgnoInstrumentor

from .config import (
    DEFAULT_LANGFUSE_BASE_URL,
    get_secret,
    has_langfuse_keys,
    load_environment,
    tracing_disabled,
)

logger = logging.getLogger(__name__)


def _build_client() -> Langfuse:
    """Build a client from environment or Streamlit secrets."""
    return Langfuse(
        public_key=get_secret("LANGFUSE_PUBLIC_KEY"),
        secret_key=get_secret("LANGFUSE_SECRET_KEY"),
        base_url=get_secret("LANGFUSE_BASE_URL") or DEFAULT_LANGFUSE_BASE_URL,
    )


def init_tracing() -> Any | None:
    """Initialize Langfuse tracing and instrument Agno, or return None safely."""
    if tracing_disabled():
        return None

    load_environment()
    if not has_langfuse_keys():
        return None
    if os.getenv("LANGFUSE_TRACING_ENABLED", "true").strip().lower() == "false":
        logger.info("Langfuse tracing is disabled by LANGFUSE_TRACING_ENABLED.")
        return None

    try:
        client = _build_client()
        if getattr(client, "_tracing_enabled", True) is False:
            logger.info("Langfuse tracing is disabled by the SDK configuration.")
            return None
        if not client.auth_check():
            logger.warning("Langfuse authentication failed; tracing is disabled.")
            return None
        AgnoInstrumentor().instrument()
        return client
    except Exception:  # noqa: BLE001 - tracing must never block the planner
        logger.exception("Langfuse initialization failed; tracing is disabled.")
        return None
