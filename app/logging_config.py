from __future__ import annotations

import logging
import sys
import traceback
from pathlib import Path
from typing import Any

import structlog


SENSITIVE_FIELDS = frozenset({"password", "token", "api_key", "authorization", "secret"})
_configured = False


def redact_sensitive_fields(
    logger: Any,
    method_name: str,
    event_dict: dict[str, Any],
) -> dict[str, Any]:
    for key in tuple(event_dict):
        if str(key).casefold() in SENSITIVE_FIELDS:
            event_dict[key] = "***"
    return event_dict


def safe_exception_fields(
    logger: Any,
    method_name: str,
    event_dict: dict[str, Any],
) -> dict[str, Any]:
    exception_info = event_dict.pop("exc_info", None)
    if not exception_info:
        return event_dict

    if exception_info is True:
        exception_info = sys.exc_info()
    if not isinstance(exception_info, tuple) or exception_info[0] is None:
        return event_dict

    exception_type, _, exception_traceback = exception_info
    event_dict.setdefault("error_type", exception_type.__name__)
    event_dict["stack_trace"] = [
        {
            "file": Path(frame.filename).name,
            "line": frame.lineno,
            "function": frame.name,
        }
        for frame in traceback.extract_tb(exception_traceback)
    ]
    return event_dict


def configure_logging() -> None:
    global _configured
    if _configured:
        return

    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", key="timestamp"),
        safe_exception_fields,
        redact_sensitive_fields,
    ]
    formatter = structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=shared_processors,
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            structlog.processors.JSONRenderer(),
        ],
    )

    application_logger = logging.getLogger("netpulse")
    application_logger.setLevel(logging.INFO)
    application_logger.propagate = False
    if not any(getattr(handler, "_netpulse_json_handler", False) for handler in application_logger.handlers):
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(formatter)
        handler._netpulse_json_handler = True  # type: ignore[attr-defined]
        application_logger.addHandler(handler)

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", key="timestamp"),
            safe_exception_fields,
            redact_sensitive_fields,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    _configured = True