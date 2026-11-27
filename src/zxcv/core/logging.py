"""One-line JSON logs with secrets removed."""

import json
import logging
import sys
from datetime import datetime, timezone

SENSITIVE_KEYS = {"password", "investor", "token", "secret", "login"}


def mask_login(login: int | str) -> str:
    return "***" + str(login)[-3:]


def redact(fields: dict) -> dict:
    return {k: "***" if k.lower() in SENSITIVE_KEYS else v for k, v in fields.items()}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "time": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname,
            "event": record.getMessage(),
            **redact(getattr(record, "fields", {})),
        }
        if record.exc_info:
            entry["error"] = self.formatException(record.exc_info)
        return json.dumps(entry, default=str)


def setup_logging(level: str) -> None:
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level)
