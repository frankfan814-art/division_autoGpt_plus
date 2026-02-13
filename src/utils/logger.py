"""结构化日志配置。"""

import json
import logging
from datetime import datetime, timezone
from typing import Any


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "logger": record.name,
        }
        if hasattr(record, "trace_id"):
            payload["traceId"] = getattr(record, "trace_id")
        elif hasattr(record, "request_id"):
            payload["traceId"] = getattr(record, "request_id")
        if hasattr(record, "engine_id"):
            payload["engineId"] = getattr(record, "engine_id")
        if hasattr(record, "chapter_number"):
            payload["chapterNumber"] = getattr(record, "chapter_number")
        if hasattr(record, "model"):
            payload["model"] = getattr(record, "model")
        if hasattr(record, "input_tokens"):
            payload["input_tokens"] = getattr(record, "input_tokens")
        if hasattr(record, "output_tokens"):
            payload["output_tokens"] = getattr(record, "output_tokens")
        if hasattr(record, "cost_yuan"):
            payload["cost_yuan"] = getattr(record, "cost_yuan")
        return json.dumps(payload, ensure_ascii=False)


def setup_logging(level: int = logging.INFO) -> None:
    logger = logging.getLogger()
    logger.setLevel(level)
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logger.handlers = [handler]
