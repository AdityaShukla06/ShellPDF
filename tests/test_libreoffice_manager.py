"""Unit tests for libreoffice.libreoffice_manager module."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from libreoffice.libreoffice_manager import LibreOfficeManager
from office.base import ConversionResult


class TestLibreOfficeManager(unittest.TestCase):
    """Test suite for LibreOfficeManager."""

    def setUp(self) -> None:
        self.manager = LibreOfficeManager()
        self.temp_dir = tempfile.TemporaryDirectory()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_find_executable_returns_path_or_none(self) -> None:
        exe = self.manager.find_executable()
        if exe is not None:
            self.assertIsInstance(exe, Path)
            self.assertTrue(exe.exists())

    def test_is_extension_supported(self) -> None:
        for ext in ["doc", "docx", "xls", "xlsx", "ppt", "pptx", "odt", "ods", "odp"]:
            self.assertTrue(
                self.manager.is_extension_supported(f"test.{ext}"),
                f"Extension .{ext} should be supported by LibreOfficeManager",
            )
        self.assertFalse(self.manager.is_extension_supported("test.unknown"))

    def test_convert_nonexistent_file(self) -> None:
        fake_path = Path(self.temp_dir.name) / "missing.docx"
        result = self.manager.convert(fake_path)
        self.assertIsInstance(result, ConversionResult)
        self.assertFalse(result.success)
        self.assertIn("does not exist", result.error_message or "")


if __name__ == "__main__":
    unittest.main()
