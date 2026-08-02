"""Microsoft Office converter interface, managers, queue system, and unified engine package."""

from __future__ import annotations

from office.base import BaseOfficeConverter, ConversionResult, IOfficeConverter
from office.office_manager import OfficeManager
from office.queue_manager import ConversionQueueManager
from office.queue_models import (
    ProgressInfo,
    QueueItem,
    QueueItemStatus,
    QueueSummary,
)
from office.unified_converter import UnifiedConverter

__all__: list[str] = [
    "IOfficeConverter",
    "BaseOfficeConverter",
    "ConversionResult",
    "OfficeManager",
    "UnifiedConverter",
    "ConversionQueueManager",
    "QueueItem",
    "QueueItemStatus",
    "ProgressInfo",
    "QueueSummary",
]
