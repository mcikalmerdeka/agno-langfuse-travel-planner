"""Logging setup for the Streamlit app."""

from __future__ import annotations

import logging

from .config import LOGS_DIR

_CONFIGURED = False
_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
_NOISY_LOGGERS = ("fontTools",)


def quiet_noisy_loggers() -> None:
    """Keep third-party chatter out of INFO logs.

    fpdf2 subsets fonts through fontTools, which logs every table operation at
    INFO. That floods Cloud logs and hides application errors.
    """
    for name in _NOISY_LOGGERS:
        logging.getLogger(name).setLevel(logging.WARNING)


def setup_logging() -> None:
    """Configure console logging and a best-effort file log exactly once."""
    global _CONFIGURED

    if _CONFIGURED:
        return
    _CONFIGURED = True

    root = logging.getLogger()
    root.setLevel(logging.INFO)
    formatter = logging.Formatter(_FORMAT)

    if not any(isinstance(handler, logging.StreamHandler) for handler in root.handlers):
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        root.addHandler(stream_handler)

    try:
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(LOGS_DIR / "travelplanner.log", encoding="utf-8")
        file_handler.setFormatter(formatter)
        root.addHandler(file_handler)
    except OSError:
        # A read-only deployment should still log to the console.
        pass

    quiet_noisy_loggers()
