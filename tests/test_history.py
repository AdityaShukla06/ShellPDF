"""Unit tests for core.history module."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from core.history import ConversionHistoryManager, HistoryItem


class TestConversionHistoryManager(unittest.TestCase):
    """Test suite for ConversionHistoryManager."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.history_path = Path(self.temp_dir.name) / "history.json"
        self.history_mgr = ConversionHistoryManager(self.history_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_add_entry_and_load(self) -> None:
        src = Path(self.temp_dir.name) / "doc.docx"
        out = Path(self.temp_dir.name) / "doc.pdf"

        item = self.history_mgr.add_entry(
            source_path=src,
            output_path=out,
            status="COMPLETED",
            engine_used="Word",
            execution_time_seconds=2.5,
            file_size_bytes=1024,
        )

        self.assertIsInstance(item, HistoryItem)
        self.assertEqual(len(self.history_mgr.history), 1)

        new_mgr = ConversionHistoryManager(self.history_path)
        loaded = new_mgr.load()
        self.assertEqual(len(loaded), 1)
        self.assertEqual(loaded[0].source_name, "doc.docx")
        self.assertEqual(loaded[0].engine_used, "Word")

    def test_clear_history(self) -> None:
        src = Path(self.temp_dir.name) / "doc.docx"
        self.history_mgr.add_entry(src, None, "COMPLETED")
        self.history_mgr.clear_history()
        self.assertEqual(len(self.history_mgr.history), 0)


if __name__ == "__main__":
    unittest.main()
