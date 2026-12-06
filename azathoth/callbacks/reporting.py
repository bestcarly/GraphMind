"""A module containing the pipeline reporter factory."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from azathoth.callbacks.console_workflow_callbacks import ConsoleWorkflowCallbacks
from azathoth.callbacks.file_workflow_callbacks import FileWorkflowCallbacks
from azathoth.config.enums import ReportingType
from azathoth.config.models.reporting_config import ReportingConfig

if TYPE_CHECKING:
    from azathoth.callbacks.workflow_callbacks import WorkflowCallbacks


def create_pipeline_reporter(
    config: ReportingConfig | None, root_dir: str | None
) -> WorkflowCallbacks:
    """Create a logger for the given pipeline config."""
    config = config or ReportingConfig(base_dir="logs", type=ReportingType.file)
    match config.type:
        case ReportingType.file:
            return FileWorkflowCallbacks(
                str(Path(root_dir or "") / (config.base_dir or ""))
            )
        case ReportingType.console:
            return ConsoleWorkflowCallbacks()
        case _:
            return FileWorkflowCallbacks(
                str(Path(root_dir or "") / (config.base_dir or ""))
            )
