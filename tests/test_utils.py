"""Unit tests for core.utils module."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from core.utils import PathUtils, SystemUtils, WindowsUtils


class TestUtils(unittest.TestCase):
    """Test suite for SystemUtils, PathUtils, and WindowsUtils."""

    def test_python_version(self) -> None:
        version = SystemUtils.get_python_version()
        self.assertIsInstance(version, str)
        self.assertTrue(version.startswith("3."))

    def test_path_sanitization_unicode_and_long_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            unicode_name = "测试_文檔_📄_sample.docx"
            p = Path(temp_dir) / unicode_name
            p.touch()

            sanitized = PathUtils.sanitize_path(p)
            self.assertTrue(sanitized.exists())
            self.assertEqual(sanitized.name, unicode_name)

            ext_path = PathUtils.to_extended_path(sanitized)
            self.assertIsInstance(ext_path, str)

    def test_windows_admin_check(self) -> None:
        is_admin = WindowsUtils.is_admin()
        self.assertIsInstance(is_admin, bool)


if __name__ == "__main__":
    unittest.main()
