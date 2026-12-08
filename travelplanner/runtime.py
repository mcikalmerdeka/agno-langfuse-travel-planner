"""Streamlit-cached process-wide resources."""

from __future__ import annotations

from typing import Any

import streamlit as st

from .tracing import init_tracing


@st.cache_resource
def get_langfuse() -> Any | None:
    """Create the Langfuse client once per process."""
    return init_tracing()
