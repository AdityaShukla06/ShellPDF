"""GUI Application Controller (MVC Pattern).

Handles all business logic, queue management, logging streams, and OS operations.
GUI components consume this controller exclusively.
"""

from __future__ import annotations

import logging
import os
import subprocess
import sys
from pathlib import Path
from typing import Callable, Final, Optional, Union

from app.application import ApplicationContext
from core.constants import AppConstants
from core.logger import get_logger
from core.utils import PathUtils, SystemUtils
from office.queue_manager import ConversionQueueManager
from office.queue_models import (
    ProgressInfo,
    QueueItem,
    QueueItemStatus,
    QueueSummary,
)
from office.unified_converter import UnifiedConverter

from core.history import ConversionHistoryManager, HistoryItem

logger = get_logger(__name__)


class GUILogHandler(logging.Handler):
    """Custom logging handler streaming formatted log events to GUI callback."""

    def __init__(self, callback: Callable[[str], None]) -> None:
        super().__init__()
        self.callback: Callable[[str], None] = callback

    def emit(self, record: logging.LogRecord) -> None:
        try:
            msg = self.format(record)
            self.callback(msg)
        except Exception:
            self.handleError(record)


class AppController:
    """Controller mediating between GUI presentation and backend conversion services."""

    SUPPORTED_EXTENSIONS: Final[tuple[str, ...]] = (
        AppConstants.WORD_EXTENSIONS
        + AppConstants.EXCEL_EXTENSIONS
        + AppConstants.POWERPOINT_EXTENSIONS
        + AppConstants.LIBREOFFICE_EXTENSIONS
        + (".docm", ".xlsm", ".pps", ".ppsx")
    )

    def __init__(self, context: Optional[ApplicationContext] = None) -> None:
        self.context: Optional[ApplicationContext] = context
        self.converter: UnifiedConverter = UnifiedConverter()
        self.history_manager: ConversionHistoryManager = ConversionHistoryManager()
        self.history_manager.load()

        # Load queue settings from context if available
        skip_existing = False
        overwrite = True
        if context and context.settings:
            skip_existing = not context.settings.overwrite_existing_pdf
            overwrite = context.settings.overwrite_existing_pdf

        self.queue_manager: ConversionQueueManager = ConversionQueueManager(
            converter=self.converter,
            skip_existing=skip_existing,
            overwrite=overwrite,
        )

        self._error_logs: list[str] = []
        self.on_progress_ui: Optional[Callable[[ProgressInfo], None]] = None
        self.on_item_complete_ui: Optional[Callable[[QueueItem], None]] = None
        self.on_complete_ui: Optional[Callable[[QueueSummary], None]] = None
        self.on_log_ui: Optional[Callable[[str], None]] = None

        self._setup_queue_callbacks()

    def attach_log_stream(self, log_callback: Callable[[str], None]) -> None:
        """Attach a GUI log streaming callback to the root application logger."""
        self.on_log_ui = log_callback
        handler = GUILogHandler(self._handle_log_record)
        handler.setFormatter(
            logging.Formatter(
                fmt="[%(asctime)s] [%(levelname)s] %(message)s",
                datefmt="%H:%M:%S",
            )
        )
        root_logger = logging.getLogger()
        root_logger.addHandler(handler)

    def _handle_log_record(self, formatted_msg: str) -> None:
        if "ERROR" in formatted_msg or "CRITICAL" in formatted_msg:
            self._error_logs.append(formatted_msg)

        if self.on_log_ui:
            try:
                self.on_log_ui(formatted_msg)
            except Exception:
                pass

    def _setup_queue_callbacks(self) -> None:
        self.queue_manager.on_progress = self._handle_queue_progress
        self.queue_manager.on_item_complete = self._handle_queue_item_complete
        self.queue_manager.on_complete = self._handle_queue_complete

    def _handle_queue_progress(self, progress: ProgressInfo) -> None:
        if self.on_progress_ui:
            self.on_progress_ui(progress)

    def _handle_queue_item_complete(self, item: QueueItem) -> None:
        # Record in persistent history
        try:
            self.history_manager.add_entry(
                source_path=item.source_path,
                output_path=item.target_path,
                status=item.status.value,
                engine_used=item.result.office_app_used if item.result else "",
                execution_time_seconds=item.result.execution_time_seconds if item.result else 0.0,
                file_size_bytes=item.result.file_size_bytes if item.result else 0,
            )
        except Exception as exc:
            logger.debug(f"History recording error: {exc}")

        if self.on_item_complete_ui:
            self.on_item_complete_ui(item)

    def _handle_queue_complete(self, summary: QueueSummary) -> None:
        if self.on_complete_ui:
            self.on_complete_ui(summary)

    # Queue Operations
    def add_files(self, file_paths: list[Union[str, Path]]) -> list[QueueItem]:
        """Add specified file paths to the conversion queue."""
        valid_paths = [
            PathUtils.sanitize_path(p)
            for p in file_paths
            if Path(p).suffix.lower() in self.SUPPORTED_EXTENSIONS
        ]
        items = self.queue_manager.add_files(valid_paths)
        logger.info(f"Controller added {len(items)} items to queue.")
        return items

    def add_directory(self, dir_path: Union[str, Path]) -> list[QueueItem]:
        """Scan directory recursively for supported documents and add to queue."""
        sanitized_dir = PathUtils.sanitize_path(dir_path)
        if not sanitized_dir.is_dir():
            logger.warning(f"Invalid directory path: '{sanitized_dir}'")
            return []

        found_files: list[Path] = []
        for root, _, files in os.walk(sanitized_dir):
            for file_name in files:
                f_path = Path(root) / file_name
                if f_path.suffix.lower() in self.SUPPORTED_EXTENSIONS:
                    found_files.append(f_path)

        items = self.add_files(found_files)
        logger.info(f"Directory scan added {len(items)} files from '{sanitized_dir.name}'")
        return items

    def start_conversion(self, max_workers: Optional[int] = None) -> None:
        """Start asynchronous conversion processing."""
        if not self.queue_manager.items:
            logger.warning("Cannot start conversion: Queue is empty.")
            return

        self.queue_manager.start(max_workers=max_workers, block=False)
        logger.info("Conversion queue started in background threads.")

    def cancel_conversion(self) -> None:
        """Cancel active queue execution."""
        self.queue_manager.cancel_all()
        logger.info("Controller issued conversion cancellation.")

    def retry_failed(self) -> list[QueueItem]:
        """Reset failed items and re-trigger queue execution."""
        retried = self.queue_manager.retry_failed()
        if retried:
            self.start_conversion()
        return retried

    def clear_queue(self) -> None:
        """Clear all queue items."""
        if not self.queue_manager.is_running:
            self.queue_manager.clear()
            self._error_logs.clear()
            logger.info("Cleared conversion queue.")

    # OS & Utility Actions
    def open_output_folder(self, target_dir: Optional[Union[str, Path]] = None) -> bool:
        """Open output directory in Windows Explorer or OS File Manager."""
        path_to_open: Path
        if target_dir:
            path_to_open = PathUtils.sanitize_path(target_dir)
        elif self.queue_manager.items:
            path_to_open = self.queue_manager.items[0].target_path.parent
        else:
            path_to_open = AppConstants.USER_APPDATA_DIR

        PathUtils.ensure_directory_exists(path_to_open)

        try:
            if SystemUtils.is_windows():
                os.startfile(str(path_to_open))  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.run(["open", str(path_to_open)], check=False)
            else:
                subprocess.run(["xdg-open", str(path_to_open)], check=False)
            logger.info(f"Opened output folder: '{path_to_open}'")
            return True
        except Exception as exc:
            logger.error(f"Failed to open output folder '{path_to_open}': {exc}")
            return False

    def copy_errors_to_clipboard(self) -> str:
        """Retrieve aggregated error logs as string."""
        if not self._error_logs:
            return "No errors logged during session."

        error_text = "\n".join(self._error_logs)
        logger.info(f"Copied {len(self._error_logs)} error logs to clipboard.")
        return error_text

    def get_engines_status(self) -> dict[str, bool]:
        """Get status of MS Office and LibreOffice engines."""
        return self.converter.get_available_engines()
