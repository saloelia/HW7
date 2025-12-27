"""
JSON Lines logger for structured logging.
All logs are in JSONL format (one JSON object per line).
"""

import json
from pathlib import Path
from datetime import datetime
from typing import Optional, Any


# Default paths
DEFAULT_LOG_ROOT = Path(__file__).parent.parent / "logs"


class JsonLogger:
    """
    Structured logger that outputs JSON Lines format.
    Each log entry is a single JSON object on its own line.
    """

    def __init__(self, component: str, league_id: Optional[str] = None, log_root: Optional[Path] = None):
        """
        Initialize the JSON logger.

        Args:
            component: Name of the component (e.g., 'league_manager', 'referee:REF01', 'player:P01')
            league_id: Optional league ID for league-specific logs
            log_root: Root directory for log files
        """
        self.component = component
        self.league_id = league_id
        self.log_root = log_root or DEFAULT_LOG_ROOT

        # Determine log directory
        if league_id:
            subdir = self.log_root / "league" / league_id
        elif component.startswith("referee:") or component.startswith("player:"):
            subdir = self.log_root / "agents"
        else:
            subdir = self.log_root / "system"

        subdir.mkdir(parents=True, exist_ok=True)

        # Clean component name for filename
        safe_component = component.replace(":", "_").replace("/", "_")
        self.log_file = subdir / f"{safe_component}.log.jsonl"

    def log(self, event_type: str, level: str = "INFO", **details: Any) -> None:
        """
        Write a log entry.

        Args:
            event_type: Type of event (e.g., 'MESSAGE_SENT', 'GAME_ERROR')
            level: Log level (DEBUG, INFO, WARNING, ERROR)
            **details: Additional key-value pairs to include in the log
        """
        entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "component": self.component,
            "event_type": event_type,
            "level": level,
        }

        if self.league_id:
            entry["league_id"] = self.league_id

        entry.update(details)

        with self.log_file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def debug(self, event_type: str, **details: Any) -> None:
        """Log a DEBUG level message."""
        self.log(event_type, level="DEBUG", **details)

    def info(self, event_type: str, **details: Any) -> None:
        """Log an INFO level message."""
        self.log(event_type, level="INFO", **details)

    def warning(self, event_type: str, **details: Any) -> None:
        """Log a WARNING level message."""
        self.log(event_type, level="WARNING", **details)

    def error(self, event_type: str, **details: Any) -> None:
        """Log an ERROR level message."""
        self.log(event_type, level="ERROR", **details)

    def log_message_sent(self, message_type: str, recipient: str, **details: Any) -> None:
        """Log an outgoing message."""
        self.debug("MESSAGE_SENT", message_type=message_type, recipient=recipient, **details)

    def log_message_received(self, message_type: str, sender: str, **details: Any) -> None:
        """Log an incoming message."""
        self.debug("MESSAGE_RECEIVED", message_type=message_type, sender=sender, **details)

    def log_state_change(self, old_state: str, new_state: str, **details: Any) -> None:
        """Log a state transition."""
        self.info("STATE_CHANGE", old_state=old_state, new_state=new_state, **details)

    def log_error_response(self, error_code: str, error_description: str, **details: Any) -> None:
        """Log an error response."""
        self.error("ERROR_RESPONSE", error_code=error_code, error_description=error_description, **details)
