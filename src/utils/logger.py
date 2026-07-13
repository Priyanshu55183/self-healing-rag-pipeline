"""
Structured logging with Rich formatting.
Windows-safe: uses UTF-8 encoding and strips emojis if needed.
"""

import io
import logging
import os
import sys
from typing import Optional

from rich.console import Console
from rich.logging import RichHandler


# Fix Windows console encoding - force UTF-8 to support unicode
if sys.platform == "win32":
    # Set environment variable for child processes
    os.environ["PYTHONIOENCODING"] = "utf-8"
    try:
        sys.stdout = io.TextIOWrapper(
            sys.stdout.buffer, encoding="utf-8", errors="replace"
        )
        sys.stderr = io.TextIOWrapper(
            sys.stderr.buffer, encoding="utf-8", errors="replace"
        )
    except Exception:
        pass  # Already wrapped or no buffer

# Shared console (force_terminal avoids legacy Windows renderer that can't handle unicode)
console = Console(force_terminal=True)

# Custom log format
LOG_FORMAT = "%(message)s"
DATE_FORMAT = "%H:%M:%S"


def get_logger(
    name: str, level: Optional[str] = None
) -> logging.Logger:
    """
    Create a structured logger with Rich formatting.

    Args:
        name: Logger name (typically __name__)
        level: Log level override (DEBUG, INFO, WARNING, ERROR)

    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)

    # Avoid adding duplicate handlers
    if logger.handlers:
        return logger

    log_level = getattr(logging, (level or "INFO").upper(), logging.INFO)
    logger.setLevel(log_level)

    # Rich handler for beautiful console output
    rich_handler = RichHandler(
        console=console,
        show_time=True,
        show_path=False,
        markup=True,
        rich_tracebacks=True,
        tracebacks_show_locals=False,
    )
    rich_handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT))
    logger.addHandler(rich_handler)

    return logger


def log_pipeline_step(logger: logging.Logger, step_name: str, details: dict):
    """
    Log a pipeline step with structured details.

    Args:
        logger: Logger instance
        step_name: Name of the pipeline step
        details: Key-value details to log
    """
    detail_str = " | ".join(f"{k}={v}" for k, v in details.items())
    logger.info(f"[bold cyan]>> {step_name}[/bold cyan] -> {detail_str}")


def log_healing_event(
    logger: logging.Logger, event_type: str, reason: str, attempt: int = 0
):
    """
    Log a self-healing event with visual emphasis.

    Args:
        logger: Logger instance
        event_type: Type of healing (query_rewrite, doc_filter, hallucination_fix)
        reason: Why healing was triggered
        attempt: Current retry attempt number
    """
    label_map = {
        "query_rewrite": "[REWRITE]",
        "doc_filter": "[FILTER]",
        "web_fallback": "[WEB]",
        "hallucination_fix": "[HALLUCINATION]",
        "answer_retry": "[RETRY]",
        "max_retries": "[MAX RETRIES]",
    }
    label = label_map.get(event_type, "[HEALING]")
    logger.warning(
        f"[bold yellow]{label} HEALING [{event_type}][/bold yellow] "
        f"Attempt {attempt} - {reason}"
    )
