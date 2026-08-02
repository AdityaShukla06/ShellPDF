"""Unit tests for core.logger module."""

from __future__ import annotations

import logging
import tempfile
import unittest
from pathlib import Path

from core.logger import LoggerFactory


class TestLogger(unittest.TestCase):
    """Test suite for LoggerFactory."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.log_dir = Path(self.temp_dir.name) / "logs"

    def tearDown(self) -> None:
        LoggerFactory.close_logger("TestLogger")
        self.temp_dir.cleanup()

    def test_logger_setup(self) -> None:
        logger = LoggerFactory.setup_logger(
            name="TestLogger",
            log_dir=self.log_dir,
            level="DEBUG",
            log_to_console=False,
            log_to_file=True,
        )
        self.assertIsInstance(logger, logging.Logger)
        self.assertEqual(logger.level, logging.DEBUG)
        self.assertTrue(self.log_dir.exists())


if __name__ == "__main__":
    unittest.main()
