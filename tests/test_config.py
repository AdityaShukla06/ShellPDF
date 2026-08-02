"""Unit tests for core.config module."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from core.config import AppConfig, ConfigManager


class TestConfigManager(unittest.TestCase):
    """Test suite for AppConfig and ConfigManager."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.config_path = Path(self.temp_dir.name) / "test_config.json"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_default_config_creation(self) -> None:
        manager = ConfigManager(self.config_path)
        config = manager.load()
        self.assertIsInstance(config, AppConfig)
        self.assertEqual(config.log_level, "INFO")
        self.assertTrue(self.config_path.exists())

    def test_save_and_load_config(self) -> None:
        manager = ConfigManager(self.config_path)
        config = manager.load()
        config.debug = True
        config.log_level = "DEBUG"
        manager.save()

        new_manager = ConfigManager(self.config_path)
        loaded_config = new_manager.load()
        self.assertTrue(loaded_config.debug)
        self.assertEqual(loaded_config.log_level, "DEBUG")


if __name__ == "__main__":
    unittest.main()
