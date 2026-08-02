"""Unit tests for office.queue_manager and office.queue_models."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

from office.base import ConversionResult
from office.queue_manager import ConversionQueueManager
from office.queue_models import (
    ProgressInfo,
    QueueItem,
    QueueItemStatus,
    QueueSummary,
)
from office.unified_converter import UnifiedConverter


class TestConversionQueueManager(unittest.TestCase):
    """Test suite for ConversionQueueManager."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.mock_converter = MagicMock(spec=UnifiedConverter)
        self.queue_manager = ConversionQueueManager(converter=self.mock_converter)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_add_files(self) -> None:
        files = [
            Path(self.temp_dir.name) / "doc1.docx",
            Path(self.temp_dir.name) / "doc2.xlsx",
        ]
        items = self.queue_manager.add_files(files)
        self.assertEqual(len(items), 2)
        self.assertEqual(len(self.queue_manager.items), 2)
        self.assertEqual(items[0].status, QueueItemStatus.PENDING)

    def test_skip_existing_pdf(self) -> None:
        src = Path(self.temp_dir.name) / "test.docx"
        src.write_text("dummy", encoding="utf-8")
        target_pdf = Path(self.temp_dir.name) / "test.pdf"
        target_pdf.write_bytes(b"%PDF-1.4 dummy pdf content")

        qm = ConversionQueueManager(
            converter=self.mock_converter,
            skip_existing=True,
        )
        item = qm.add_file(src, target_pdf)

        summary = qm.start(max_workers=1)
        self.assertEqual(summary.skipped_items, 1)
        self.assertEqual(qm.items[0].status, QueueItemStatus.SKIPPED)

    def test_cancel_pending_item(self) -> None:
        file1 = Path(self.temp_dir.name) / "f1.docx"
        item = self.queue_manager.add_file(file1)

        cancelled = self.queue_manager.cancel_item(item.id)
        self.assertTrue(cancelled)
        self.assertEqual(item.status, QueueItemStatus.CANCELLED)

    def test_cancel_all(self) -> None:
        files = [
            Path(self.temp_dir.name) / "f1.docx",
            Path(self.temp_dir.name) / "f2.docx",
        ]
        self.queue_manager.add_files(files)
        self.queue_manager.cancel_all()

        for item in self.queue_manager.items:
            self.assertEqual(item.status, QueueItemStatus.CANCELLED)

    def test_progress_and_completion_callbacks(self) -> None:
        src1 = Path(self.temp_dir.name) / "doc1.docx"
        src1.write_text("data1", encoding="utf-8")
        src2 = Path(self.temp_dir.name) / "doc2.docx"
        src2.write_text("data2", encoding="utf-8")

        self.mock_converter.convert.return_value = ConversionResult(
            success=True,
            source_path=src1,
            output_path=src1.with_suffix(".pdf"),
            office_app_used="Word",
        )

        progress_events: list[ProgressInfo] = []
        summary_results: list[QueueSummary] = []

        self.queue_manager.on_progress = lambda p: progress_events.append(p)
        self.queue_manager.on_complete = lambda s: summary_results.append(s)

        self.queue_manager.add_files([src1, src2])
        summary = self.queue_manager.start(max_workers=2)

        self.assertEqual(summary.completed_items, 2)
        self.assertEqual(summary.failed_items, 0)
        self.assertTrue(len(progress_events) > 0)
        self.assertEqual(len(summary_results), 1)

    def test_retry_failed_items(self) -> None:
        src = Path(self.temp_dir.name) / "fail.docx"
        src.write_text("fail", encoding="utf-8")

        self.mock_converter.convert.return_value = ConversionResult(
            success=False,
            source_path=src,
            error_message="Conversion failed",
        )

        item = self.queue_manager.add_file(src)
        summary = self.queue_manager.start(max_workers=1)

        self.assertEqual(summary.failed_items, 1)
        self.assertEqual(item.status, QueueItemStatus.FAILED)

        retried = self.queue_manager.retry_failed()
        self.assertEqual(len(retried), 1)
        self.assertEqual(item.status, QueueItemStatus.PENDING)


if __name__ == "__main__":
    unittest.main()
