"""Centralized logging configuration for the application.

Logging policy: never log patient names, medical report contents, uploaded
document contents, authentication credentials, API keys, passwords or other
sensitive personal information.
"""

import json
import logging
import logging.config
from datetime import datetime, timezone
from typing import Any

LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%dT%H:%M:%S"


class JsonFormatter(logging.Formatter):
    """Minimal JSON log formatter for production log aggregation."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload)


def configure_logging(log_level: str = "INFO", *, json_format: bool = False) -> None:
    """Configure application logging with a consistent format."""
    formatter: dict[str, Any]
    if json_format:
        formatter = {"()": JsonFormatter}
    else:
        formatter = {"format": LOG_FORMAT, "datefmt": DATE_FORMAT}

    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {"default": formatter},
            "handlers": {
                "default": {
                    "class": "logging.StreamHandler",
                    "formatter": "default",
                    "stream": "ext://sys.stdout",
                }
            },
            "root": {"handlers": ["default"], "level": log_level},
        }
    )


def get_logger(name: str) -> logging.Logger:
    """Return a reusable module logger."""
    return logging.getLogger(name)
