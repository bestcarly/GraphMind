


"""A logger that emits updates from the indexing engine to a local file."""

import json
import logging
from io import TextIOWrapper
from pathlib import Path
from typing import Any, Dict

from azathoth.callbacks.noop_workflow_callbacks import NoopWorkflowCallbacks

log = logging.getLogger(__name__)


class FileWorkflowCallbacks(NoopWorkflowCallbacks):
    """A logger that writes to a local file."""

    _out_stream: TextIOWrapper

    def __init__(self, directory: str):
        """Create a new file-based workflow logger."""
        Path(directory).mkdir(parents=True, exist_ok=True)
        self._out_stream = open(  # noqa: PTH123, SIM115
            Path(directory) / "logs.json", "a", encoding="utf-8", errors="strict"
        )

    def _safe_json_serialize(self, obj: Any) -> Any:
        """Safely serialize an object to JSON-compatible format.
        
        Args:
            obj: The object to serialize
            
        Returns:
            A JSON-serializable version of the object
        """
        if obj is None:
            return None
            
        try:
            # Try to serialize the object directly
            json.dumps(obj)
            return obj
        except (TypeError, ValueError):
            # If serialization fails, convert to string
            return str(obj)

    def error(
        self,
        message: str,
        cause: BaseException | None = None,
        stack: str | None = None,
        details: dict | None = None,
    ):
        """Handle when an error occurs."""
        # Safely serialize details
        safe_details = self._safe_json_serialize(details)
        
        # Prepare the log entry
        log_entry: Dict[str, Any] = {
            "type": "error",
            "data": message,
            "stack": stack,
            "source": str(cause) if cause else None,
            "details": safe_details,
        }
        
        # Write to file
        self._out_stream.write(
            json.dumps(log_entry, indent=4, ensure_ascii=False) + "\n"
        )
        
        # Log to console
        log_message = f"{message} details={safe_details}"
        log.info(log_message)

    def warning(self, message: str, details: dict | None = None):
        """Handle when a warning occurs."""
        # Safely serialize details
        safe_details = self._safe_json_serialize(details)
        
        # Write to file
        self._out_stream.write(
            json.dumps(
                {"type": "warning", "data": message, "details": safe_details},
                ensure_ascii=False,
            )
            + "\n"
        )
        _print_warning(message)

    def log(self, message: str, details: dict | None = None):
        """Handle when a log message is produced."""
        # Safely serialize details
        safe_details = self._safe_json_serialize(details)
        
        # Write to file
        self._out_stream.write(
            json.dumps(
                {"type": "log", "data": message, "details": safe_details},
                ensure_ascii=False,
            )
            + "\n"
        )

        # Log to console
        log_message = f"{message} details={safe_details}"
        log.info(log_message)


def _print_warning(skk):
    log.warning(skk)
