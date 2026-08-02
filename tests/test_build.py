"""Unit tests for build.py pipeline helpers."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from build import ensure_icons, generate_installer_scripts


class TestBuildPipeline(unittest.TestCase):
    """Test suite for build pipeline utility functions."""

    def test_ensure_icons_exists(self) -> None:
        icon_path = ensure_icons()
        self.assertIsInstance(icon_path, Path)
        self.assertTrue(icon_path.exists())

    def test_generate_installer_scripts(self) -> None:
        generate_installer_scripts()
        bat_file = Path("installer/register_context_menu.bat")
        self.assertTrue(bat_file.exists())


if __name__ == "__main__":
    unittest.main()
