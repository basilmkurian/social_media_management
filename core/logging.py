import json
import logging
from datetime import datetime, timezone


class JsonLogFormatter(logging.Formatter):
    """Structured JSON log formatter."""

    def format(self, record):
        log_data = {
            'ts': datetime.now(timezone.utc).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
        }
        if hasattr(record, 'extra_data') and isinstance(record.extra_data, dict):
            log_data.update(record.extra_data)
        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)
        return json.dumps(log_data)
