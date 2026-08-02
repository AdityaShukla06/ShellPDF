"""Unit tests for gui.controller module."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from gui.controller import AppController
from office.queue_models import QueueItemStatus


class TestAppController(unittest.TestCase):
    """Test suite for AppController."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.controller = AppController()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_add_files(self) -> None:
        file1 = Path(self.temp_dir.name) / "test1.docx"
        file1.touch()
        file2 = Path(self.temp_dir.name) / "test2.xlsx"
        file2.touch()

        items = self.controller.add_files([file1, file2])
        self.assertEqual(len(items), 2)
        self.assertEqual(len(self.controller.queue_manager.items), 2)

    def test_add_directory(self) -> None:
        dir_path = Path(self.temp_dir.name) / "docs"
        dir_path.mkdir()
        (dir_path / "doc1.docx").touch()
        (dir_path / "doc2.pptx").touch()
        (dir_path / "ignore.txt").touch()

        items = self.controller.add_directory(dir_path)
        self.assertEqual(len(items), 2)

    def test_copy_errors_empty(self) -> None:
        msg = self.controller.copy_errors_to_clipboard()
        self.assertIn("No errors logged", msg)

    def test_get_engines_status(self) -> None:
        status = self.controller.get_engines_status()
        self.assertIsInstance(status, dict)
        self.assertIn("ms_office", status)
        self.assertIn("libreoffice", status)


if __name__ == "__main__":
    unittest.main()
