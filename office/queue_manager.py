"""Multithreaded document conversion queue manager with progress tracking and recovery."""

from __future__ import annotations

import concurrent.futures
import math
import time
import uuid
from pathlib import Path
from threading import Event, Lock
from typing import Callable, Final, Optional, Union

from core.logger import get_logger
from core.utils import PathUtils
from office.base import ConversionResult
from office.queue_models import (
    ProgressInfo,
    QueueItem,
    QueueItemStatus,
    QueueSummary,
)
from office.unified_converter import UnifiedConverter

logger = get_logger(__name__)

# COM Thread Safety
try:
    import pythoncom  # type: ignore[import-not-found]
except ImportError:
    pythoncom = None  # type: ignore[assignment]


class ConversionQueueManager:
    """Thread-safe batch conversion queue orchestrator."""

    DEFAULT_MAX_WORKERS: Final[int] = 4

    def __init__(
        self,
        converter: Optional[UnifiedConverter] = None,
        skip_existing: bool = False,
        overwrite: bool = True,
        max_retries: int = 1,
        max_workers: int = DEFAULT_MAX_WORKERS,
    ) -> None:
        self.converter: UnifiedConverter = converter or UnifiedConverter()
        self.skip_existing: bool = skip_existing
        self.overwrite: bool = overwrite
        self.max_retries: int = max_retries
        self.max_workers: int = max_workers

        self._items: list[QueueItem] = []
        self._items_by_id: dict[str, QueueItem] = {}
        self._lock: Lock = Lock()
        self._cancel_event: Event = Event()

        self._is_running: bool = False
        self._start_time: Optional[float] = None
        self._end_time: Optional[float] = None

        # Callbacks
        self.on_progress: Optional[Callable[[ProgressInfo], None]] = None
        self.on_item_complete: Optional[Callable[[QueueItem], None]] = None
        self.on_complete: Optional[Callable[[QueueSummary], None]] = None

    @property
    def items(self) -> list[QueueItem]:
        """Get copy of all current queue items."""
        with self._lock:
            return list(self._items)

    @property
    def is_running(self) -> bool:
        """Check if queue processing is actively running."""
        with self._lock:
            return self._is_running

    def add_file(
        self,
        file: Union[str, Path],
        output_path: Optional[Union[str, Path]] = None,
    ) -> QueueItem:
        """Add a single file conversion job to the queue."""
        source = PathUtils.sanitize_path(file)
        target: Path
        if output_path:
            target = PathUtils.sanitize_path(output_path)
        else:
            target = source.with_suffix(".pdf")

        item_id = str(uuid.uuid4())
        item = QueueItem(
            id=item_id,
            source_path=source,
            target_path=target,
            max_retries=self.max_retries,
        )

        with self._lock:
            self._items.append(item)
            self._items_by_id[item_id] = item

        logger.debug(f"Added item to queue: '{source.name}' -> '{target.name}' [ID: {item_id}]")
        return item

    def add_files(
        self,
        files: list[Union[str, Path]],
        output_dir: Optional[Union[str, Path]] = None,
    ) -> list[QueueItem]:
        """Add multiple files to the conversion queue."""
        added_items: list[QueueItem] = []
        out_directory: Optional[Path] = (
            PathUtils.sanitize_path(output_dir) if output_dir else None
        )

        for src_file in files:
            source_path = PathUtils.sanitize_path(src_file)
            target_pdf: Optional[Path] = None
            if out_directory:
                target_pdf = out_directory / source_path.with_suffix(".pdf").name

            item = self.add_file(source_path, target_pdf)
            added_items.append(item)

        logger.info(f"Added batch of {len(added_items)} files to conversion queue.")
        return added_items

    def cancel_item(self, item_id: str) -> bool:
        """Cancel a specific pending item in the queue."""
        with self._lock:
            item = self._items_by_id.get(item_id)
            if item and item.status == QueueItemStatus.PENDING:
                item.status = QueueItemStatus.CANCELLED
                item.error_message = "Cancelled by user"
                logger.info(f"Cancelled queue item '{item.source_path.name}' [ID: {item_id}]")
                return True
        return False

    def cancel_all(self) -> None:
        """Cancel all pending items and signal active tasks to halt."""
        logger.info("Cancelling conversion queue...")
        self._cancel_event.set()

        with self._lock:
            for item in self._items:
                if item.status == QueueItemStatus.PENDING:
                    item.status = QueueItemStatus.CANCELLED
                    item.error_message = "Batch cancelled by user"

        self._emit_progress()

    def cancel(self) -> None:
        """Alias for cancel_all()."""
        self.cancel_all()

    def retry_failed(self) -> list[QueueItem]:
        """Reset all failed items to PENDING state and return them."""
        retried: list[QueueItem] = []
        with self._lock:
            for item in self._items:
                if item.status == QueueItemStatus.FAILED:
                    item.status = QueueItemStatus.PENDING
                    item.error_message = None
                    item.result = None
                    item.retry_count = 0
                    retried.append(item)

        logger.info(f"Reset {len(retried)} failed queue items for retry.")
        return retried

    def clear(self) -> None:
        """Clear all items from the queue (only when not running)."""
        with self._lock:
            if self._is_running:
                raise RuntimeError("Cannot clear queue while processing is running.")
            self._items.clear()
            self._items_by_id.clear()
            self._start_time = None
            self._end_time = None
            self._cancel_event.clear()

    def calculate_progress(self) -> ProgressInfo:
        """Calculate current queue progress and ETA snapshot."""
        with self._lock:
            total = len(self._items)
            completed = sum(1 for i in self._items if i.status == QueueItemStatus.COMPLETED)
            failed = sum(1 for i in self._items if i.status == QueueItemStatus.FAILED)
            skipped = sum(1 for i in self._items if i.status == QueueItemStatus.SKIPPED)
            cancelled = sum(1 for i in self._items if i.status == QueueItemStatus.CANCELLED)

            processed = completed + failed + skipped + cancelled
            percentage = (processed / total * 100.0) if total > 0 else 0.0

            elapsed = 0.0
            if self._start_time is not None:
                current_t = self._end_time or time.perf_counter()
                elapsed = max(0.0, current_t - self._start_time)

            eta = 0.0
            remaining = total - processed
            if processed > 0 and remaining > 0 and elapsed > 0:
                avg_time_per_item = elapsed / processed
                effective_workers = max(1, self.max_workers)
                eta = (avg_time_per_item * remaining) / effective_workers

            current_active_file: Optional[Path] = None
            for item in self._items:
                if item.status == QueueItemStatus.IN_PROGRESS:
                    current_active_file = item.source_path
                    break

            return ProgressInfo(
                total_items=total,
                processed_items=processed,
                completed_items=completed,
                failed_items=failed,
                skipped_items=skipped,
                cancelled_items=cancelled,
                percentage=percentage,
                elapsed_seconds=elapsed,
                eta_seconds=eta,
                current_file=current_active_file,
            )

    def start(self, max_workers: Optional[int] = None, block: bool = True) -> QueueSummary:
        """Start batch processing of queued items.

        Args:
            max_workers: Number of concurrent worker threads.
            block: If True, blocks until all queue items are processed.
        """
        if max_workers:
            self.max_workers = max_workers

        with self._lock:
            if self._is_running:
                raise RuntimeError("ConversionQueueManager is already running.")
            self._is_running = True
            self._cancel_event.clear()
            self._start_time = time.perf_counter()
            self._end_time = None

        logger.info(
            f"Starting queue execution for {len(self._items)} items using {self.max_workers} worker threads..."
        )

        if block:
            return self._run_queue_internal()
        else:
            # Asynchronous execution in separate thread
            executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
            future = executor.submit(self._run_queue_internal)
            executor.shutdown(wait=False)
            return self.get_summary()

    def get_summary(self) -> QueueSummary:
        """Get summary snapshot of queue execution."""
        progress = self.calculate_progress()
        with self._lock:
            results = [i.result for i in self._items if i.result is not None]
            items_copy = list(self._items)

        return QueueSummary(
            total_items=progress.total_items,
            completed_items=progress.completed_items,
            failed_items=progress.failed_items,
            skipped_items=progress.skipped_items,
            cancelled_items=progress.cancelled_items,
            total_elapsed_seconds=progress.elapsed_seconds,
            results=results,
            items=items_copy,
        )

    # Private Queue Processing Mechanics
    def _run_queue_internal(self) -> QueueSummary:
        """Internal worker loop managing thread pool and task distribution."""
        try:
            pending_items = [
                item for item in self.items if item.status == QueueItemStatus.PENDING
            ]

            with concurrent.futures.ThreadPoolExecutor(
                max_workers=self.max_workers
            ) as executor:
                futures = {
                    executor.submit(self._process_single_item, item): item
                    for item in pending_items
                }

                for future in concurrent.futures.as_completed(futures):
                    if self._cancel_event.is_set():
                        break
                    try:
                        future.result()
                    except Exception as exc:
                        logger.error(f"Unexpected worker thread exception: {exc}")

        finally:
            with self._lock:
                self._is_running = False
                self._end_time = time.perf_counter()

            summary = self.get_summary()
            logger.info(
                f"Queue processing completed in {summary.total_elapsed_seconds:.2f}s. "
                f"Completed: {summary.completed_items}, Failed: {summary.failed_items}, "
                f"Skipped: {summary.skipped_items}, Cancelled: {summary.cancelled_items}"
            )

            if self.on_complete:
                try:
                    self.on_complete(summary)
                except Exception as exc:
                    logger.error(f"Error in on_complete callback: {exc}")

        return summary

    def _process_single_item(self, item: QueueItem) -> None:
        """Process a single queue item within a worker thread."""
        if self._cancel_event.is_set():
            with self._lock:
                item.status = QueueItemStatus.CANCELLED
                item.error_message = "Cancelled prior to execution"
            self._emit_progress()
            return

        # Check skip_existing rule
        if self.skip_existing and item.target_path.exists() and item.target_path.stat().st_size > 0:
            with self._lock:
                item.status = QueueItemStatus.SKIPPED
                item.error_message = "Target PDF already exists (skip_existing=True)"
                logger.info(f"Skipping existing PDF: '{item.target_path.name}'")
            self._emit_item_complete(item)
            self._emit_progress()
            return

        with self._lock:
            item.status = QueueItemStatus.IN_PROGRESS
            item.start_time = time.perf_counter()

        self._emit_progress()

        # Initialize COM for worker thread
        if pythoncom:
            try:
                pythoncom.CoInitialize()
            except Exception as exc:
                logger.debug(f"CoInitialize warning on thread: {exc}")

        try:
            attempts = 0
            res: Optional[ConversionResult] = None

            while attempts <= item.max_retries and not self._cancel_event.is_set():
                attempts += 1
                item.retry_count = attempts - 1

                res = self.converter.convert(
                    file=item.source_path,
                    output_path=item.target_path,
                )

                if res.success:
                    break
                elif attempts <= item.max_retries:
                    logger.warning(
                        f"Attempt {attempts}/{item.max_retries + 1} failed for '{item.source_path.name}'. Retrying..."
                    )
                    time.sleep(0.5)

            with self._lock:
                item.end_time = time.perf_counter()
                item.result = res

                if res and res.success:
                    item.status = QueueItemStatus.COMPLETED
                else:
                    item.status = QueueItemStatus.FAILED
                    item.error_message = res.error_message if res else "Unknown conversion error"

        except Exception as exc:
            with self._lock:
                item.end_time = time.perf_counter()
                item.status = QueueItemStatus.FAILED
                item.error_message = f"Uncaught exception: {exc}"
            logger.error(f"Worker thread error processing '{item.source_path.name}': {exc}", exc_info=True)

        finally:
            if pythoncom:
                try:
                    pythoncom.CoUninitialize()
                except Exception:
                    pass

            self._emit_item_complete(item)
            self._emit_progress()

    def _emit_progress(self) -> None:
        """Trigger on_progress callback if registered."""
        if self.on_progress:
            try:
                progress = self.calculate_progress()
                self.on_progress(progress)
            except Exception as exc:
                logger.error(f"Error in on_progress callback: {exc}")

    def _emit_item_complete(self, item: QueueItem) -> None:
        """Trigger on_item_complete callback if registered."""
        if self.on_item_complete:
            try:
                self.on_item_complete(item)
            except Exception as exc:
                logger.error(f"Error in on_item_complete callback: {exc}")
