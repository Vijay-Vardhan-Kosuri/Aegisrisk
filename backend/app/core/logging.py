"""Structured logging configuration with correlation IDs and sensitive data masking."""

import contextvars
import logging
import sys
from typing import Any, Dict

import structlog

from app.core.config import settings

correlation_id_ctx: contextvars.ContextVar[str] = contextvars.ContextVar(
    "correlation_id", default="-"
)

SENSITIVE_KEYS = {
    "password",
    "hashed_password",
    "new_password",
    "current_password",
    "token",
    "access_token",
    "refresh_token",
    "reset_token",
    "secret",
    "secret_key",
    "authorization",
    "pan_number",
    "aadhaar_number",
    "tax_id",
    "ssn",
    "account_number",
    "bank_account_number",
}


def _mask_sensitive_dict(data: Any) -> Any:
    """Recursively mask sensitive fields in log event dictionaries."""
    if isinstance(data, dict):
        sanitized: Dict[str, Any] = {}
        for k, v in data.items():
            if str(k).lower() in SENSITIVE_KEYS:
                sanitized[k] = "***REDACTED***"
            else:
                sanitized[k] = _mask_sensitive_dict(v)
        return sanitized
    if isinstance(data, list):
        return [_mask_sensitive_dict(item) for item in data]
    return data


def add_correlation_id(
    logger: Any, method_name: str, event_dict: Dict[str, Any]
) -> Dict[str, Any]:
    """Attach the active request correlation ID to every log record."""
    event_dict["correlation_id"] = correlation_id_ctx.get("-")
    return event_dict


def redact_sensitive_fields(
    logger: Any, method_name: str, event_dict: Dict[str, Any]
) -> Dict[str, Any]:
    """Ensure sensitive PII/credentials are never written to logs."""
    return _mask_sensitive_dict(event_dict)


def configure_logging() -> None:
    """Configure structlog and stdlib logging."""
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    shared_processors = [
        structlog.contextvars.merge_contextvars,
        add_correlation_id,
        redact_sensitive_fields,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
    ]

    if settings.APP_ENV == "production":
        renderer = structlog.processors.JSONRenderer()
    else:
        renderer = structlog.dev.ConsoleRenderer(colors=False)

    structlog.configure(
        processors=shared_processors
        + [structlog.stdlib.ProcessorFormatter.wrap_for_formatter],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=shared_processors,
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(log_level)


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Return a structured logger bound to the given module name."""
    return structlog.get_logger(name)
