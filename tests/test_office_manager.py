"""Unit tests for office.office_manager module."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from office.base import ConversionResult
from office.office_manager import OfficeManager


class TestOfficeManager(unittest.TestCase):
    """Test suite for OfficeManager conversion engine."""

    def setUp(self) -> None:
        self.manager = OfficeManager()
        self.temp_dir = tempfile.TemporaryDirectory()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_office_detection(self) -> None:
        detection = self.manager.detect_office_installation()
        self.assertIsInstance(detection, dict)
        self.assertIn("word", detection)
        self.assertIn("excel", detection)
        self.assertIn("powerpoint", detection)
        self.assertIn("available", detection)

    def test_is_extension_supported(self) -> None:
        supported = [
            "doc", "docx", "docm",
            "ppt", "pptx", "pps", "ppsx",
            "xls", "xlsx", "xlsm",
        ]
        for ext in supported:
            self.assertTrue(
                self.manager.is_extension_supported(f"sample.{ext}"),
                f"Extension .{ext} should be supported",
            )

        unsupported = ["txt", "pdf", "jpg", "png", "zip"]
        for ext in unsupported:
            self.assertFalse(
                self.manager.is_extension_supported(f"sample.{ext}"),
                f"Extension .{ext} should not be supported",
            )

    def test_convert_nonexistent_file(self) -> None:
        fake_path = Path(self.temp_dir.name) / "nonexistent.docx"
        result = self.manager.convert(fake_path)
        self.assertIsInstance(result, ConversionResult)
        self.assertFalse(result.success)
        self.assertIn("does not exist", result.error_message or "")

    def test_convert_unsupported_file(self) -> None:
        dummy_txt = Path(self.temp_dir.name) / "test.txt"
        dummy_txt.write_text("Hello World", encoding="utf-8")
        result = self.manager.convert(dummy_txt)
        self.assertIsInstance(result, ConversionResult)
        self.assertFalse(result.success)
        self.assertIn("Unsupported file extension", result.error_message or "")

    def test_convert_multiple_handles_failures_gracefully(self) -> None:
        files = [
            Path(self.temp_dir.name) / "file1.docx",
            Path(self.temp_dir.name) / "file2.pptx",
        ]
        results = self.manager.convert_multiple(files)
        self.assertEqual(len(results), 2)
        for res in results:
            self.assertFalse(res.success)


if __name__ == "__main__":
    unittest.main()
