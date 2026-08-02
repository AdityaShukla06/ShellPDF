"""Data models and enums for the document conversion queue system."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, unique
from pathlib import Path
from typing import Optional

from office.base import ConversionResult


@unique
class QueueItemStatus(str, Enum):
    """Status enumeration for individual queue items."""

    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    SKIPPED = "SKIPPED"


@dataclass
class QueueItem:
    """Represents a single document conversion task within the queue."""

    id: str
    source_path: Path
    target_path: Path
    status: QueueItemStatus = QueueItemStatus.PENDING
    retry_count: int = 0
    max_retries: int = 1
    error_message: Optional[str] = None
    result: Optional[ConversionResult] = None
    start_time: Optional[float] = None
    end_time: Optional[float] = None

    @property
    def is_finished(self) -> bool:
        """Check if item has reached a terminal state."""
        return self.status in (
            QueueItemStatus.COMPLETED,
            QueueItemStatus.FAILED,
            QueueItemStatus.CANCELLED,
            QueueItemStatus.SKIPPED,
        )


@dataclass(frozen=True, slots=True)
class ProgressInfo:
    """Emitted progress update snapshot during queue processing."""

    total_items: int
    processed_items: int
    completed_items: int
    failed_items: int
    skipped_items: int
    cancelled_items: int
    percentage: float
    elapsed_seconds: float
    eta_seconds: float
    current_file: Optional[Path] = None


@dataclass(frozen=True, slots=True)
class QueueSummary:
    """Summary snapshot generated upon batch queue completion."""

    total_items: int
    completed_items: int
    failed_items: int
    skipped_items: int
    cancelled_items: int
    total_elapsed_seconds: float
    results: list[ConversionResult] = field(default_factory=list)
    items: list[QueueItem] = field(default_factory=list)
