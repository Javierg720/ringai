"""
Structured logging configuration for Sonus AI.
"""

import sys
import logging
import structlog
from typing import Optional


def setup_logging(log_level: str = "INFO", json_output: bool = False):
    """Configure structured logging for the application.

    Args:
        log_level: The log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        json_output: If True, output JSON format for production; if False, pretty console output
    """

    # Configure structlog processors
    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    if json_output:
        # JSON output for production
        processors = shared_processors + [structlog.processors.JSONRenderer()]
    else:
        # Pretty console output for development
        processors = shared_processors + [structlog.dev.ConsoleRenderer(colors=True)]

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, log_level.upper())
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.BoundLogger:
    """Get a structured logger instance.

    Args:
        name: The logger name (typically __name__ of the calling module)

    Returns:
        A structlog BoundLogger instance
    """
    return structlog.get_logger(name)


def bind_context(**kwargs):
    """Bind context variables for all subsequent log calls in the current context.

    This is useful for adding request-scoped context like call_sid, campaign_id, etc.
    The context will be included in all log messages until cleared.

    Example:
        bind_context(call_sid="abc123", campaign_id=42)
        logger.info("Processing call")  # Includes call_sid and campaign_id
    """
    structlog.contextvars.bind_contextvars(**kwargs)


def clear_context():
    """Clear all context variables.

    Call this at the end of a request/call to clean up context.
    """
    structlog.contextvars.clear_contextvars()


def unbind_context(*keys):
    """Remove specific keys from the context.

    Args:
        *keys: The keys to remove from context
    """
    structlog.contextvars.unbind_contextvars(*keys)


# Backwards compatibility - create a module-level logger for simple imports
# Usage: from utils.logging import logger
logger = structlog.get_logger("sonus")
