from __future__ import annotations
import json
import time
import logging

log = logging.getLogger("activity")


class ActivityLogger:
    def log(self, event_type: str, **fields) -> None:
        if "password" in fields:
            fields["password"] = "***"
        entry = {"t": round(time.time(), 3), "event": event_type, **fields}
        log.info(json.dumps(entry, ensure_ascii=False))
