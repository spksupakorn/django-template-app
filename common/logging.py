"""Structured (JSON) logging configuration.

Zero external dependencies — uses the stdlib ``json`` module to emit one JSON
object per log line, which Cloud Logging (Cloud Run) and most log aggregators
parse cleanly. Log level is env-tunable via ``LOG_LEVEL`` (default ``INFO``).

Wire it into ``config/settings/base.py``::

    from common.logging import LOGGING
    LOGGING = LOGGING

See spec §20 (scale-readiness: structured logging — applied now).
"""

import json
import logging
import os

_LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

# Standard LogRecord attributes — everything else on a record is treated as
# user-provided "extra" data and included in the JSON payload.
_RESERVED = {
    "args", "asctime", "created", "exc_info", "exc_text", "filename",
    "funcName", "levelname", "levelno", "lineno", "message", "module",
    "msecs", "msg", "name", "pathname", "process", "processName",
    "relativeCreated", "stack_info", "thread", "threadName", "taskName",
}


class JsonFormatter(logging.Formatter):
    """Emit each log record as a single JSON line."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        # Capture structured extras: log.info("...", extra={"user_id": 1})
        for key, value in record.__dict__.items():
            if key not in _RESERVED and not key.startswith("_"):
                payload[key] = value
        return json.dumps(payload, default=str)


LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {"()": "common.logging.JsonFormatter"},
        "verbose": {
            "format": "[{asctime}] {levelname} {name}: {message}",
            "style": "{",
        },
    },
    "handlers": {
        # StreamHandler writes to stdout by default → captured by Cloud Run /
        # Cloud Logging and any container log driver.
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "json",
            "level": _LOG_LEVEL,
        },
    },
    "root": {"handlers": ["console"], "level": _LOG_LEVEL},
    "loggers": {
        "django": {"handlers": ["console"], "level": _LOG_LEVEL, "propagate": False},
        # 5xx on request handling are worth surfacing as ERROR.
        "django.request": {"handlers": ["console"], "level": "ERROR", "propagate": False},
        "common": {"handlers": ["console"], "level": _LOG_LEVEL, "propagate": False},
    },
}
