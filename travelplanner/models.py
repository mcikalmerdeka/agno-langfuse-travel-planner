"""GPT-6 Luna model construction and reasoning-effort validation."""

from __future__ import annotations

from agno.models.openai import OpenAIResponses

from .config import DEFAULT_EFFORT, LLM_MAX_OUTPUT_TOKENS, get_secret

MODEL_ID = "gpt-6-luna"
MODEL_LABEL = "GPT-6 Luna"
EFFORT_LEVELS = ("None", "Low", "Medium", "High")


class MissingAPIKeyError(RuntimeError):
    """Raised when the selected provider's API key is not configured."""


def build_model(effort: str) -> OpenAIResponses:
    """Build one GPT-6 Luna model instance for the requested effort.

    The Responses API is required because gpt-6-luna rejects tool calls with a
    non-none reasoning effort on chat completions.
    """
    if not isinstance(effort, str):
        raise ValueError(
            f"Unsupported effort {effort!r}. Choose one of: {', '.join(EFFORT_LEVELS)}."
        )
    canonical = next((level for level in EFFORT_LEVELS if level.lower() == effort.lower()), None)
    if canonical is None:
        raise ValueError(
            f"Unsupported effort '{effort}'. Choose one of: {', '.join(EFFORT_LEVELS)}."
        )

    api_key = get_secret("OPENAI_API_KEY")
    if not api_key:
        raise MissingAPIKeyError(
            "OPENAI_API_KEY is not configured. Add it to your .env file or "
            "Streamlit secrets before running the planner."
        )

    return OpenAIResponses(
        id=MODEL_ID,
        api_key=api_key,
        reasoning_effort=canonical.lower(),
        max_output_tokens=LLM_MAX_OUTPUT_TOKENS,
    )


__all__ = [
    "MODEL_ID",
    "MODEL_LABEL",
    "EFFORT_LEVELS",
    "DEFAULT_EFFORT",
    "MissingAPIKeyError",
    "build_model",
]
