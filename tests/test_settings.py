"""Unit tests for core.settings module."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from core.settings import SettingsManager, UserSettings


class TestSettingsManager(unittest.TestCase):
    """Test suite for UserSettings and SettingsManager."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.settings_path = Path(self.temp_dir.name) / "test_settings.json"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_default_settings(self) -> None:
        manager = SettingsManager(self.settings_path)
        settings = manager.load()
        self.assertIsInstance(settings, UserSettings)
        self.assertEqual(settings.theme, "system")

    def test_update_settings(self) -> None:
        manager = SettingsManager(self.settings_path)
        manager.load()
        manager.update(theme="dark", overwrite_existing_pdf=True)
        self.assertEqual(manager.settings.theme, "dark")
        self.assertTrue(manager.settings.overwrite_existing_pdf)

    def test_reset_to_defaults(self) -> None:
        manager = SettingsManager(self.settings_path)
        manager.load()
        manager.update(theme="dark")
        manager.reset_to_defaults()
        self.assertEqual(manager.settings.theme, "system")


if __name__ == "__main__":
    unittest.main()
