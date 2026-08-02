"""Unit tests for app.single_instance module."""

from __future__ import annotations

import tempfile
import time
import unittest
from pathlib import Path

from app.single_instance import SingleInstanceIPC


class TestSingleInstanceIPC(unittest.TestCase):
    """Test suite for SingleInstanceIPC server and client file payload forwarding."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.port_file = Path(self.temp_dir.name) / "ipc.port"
        SingleInstanceIPC.PORT_FILE = self.port_file

    def tearDown(self) -> None:
        SingleInstanceIPC.PORT_FILE = SingleInstanceIPC.PORT_FILE
        self.temp_dir.cleanup()

    def test_single_instance_forwarding(self) -> None:
        received_files: list[Path] = []

        def handle_files(files: list[Path]) -> None:
            received_files.extend(files)

        primary_ipc = SingleInstanceIPC(on_files_received=handle_files)
        started = primary_ipc.start_server()
        self.assertTrue(started)
        self.assertTrue(self.port_file.exists())

        test_file = Path(self.temp_dir.name) / "doc1.docx"
        test_file.touch()

        secondary_ipc = SingleInstanceIPC()
        forwarded = secondary_ipc.try_forward_to_existing_instance([test_file])
        self.assertTrue(forwarded)

        # Wait briefly for socket thread processing and batch debouncing
        time.sleep(0.35)
        self.assertEqual(len(received_files), 1)
        self.assertEqual(received_files[0], test_file.resolve())

        primary_ipc.stop_server()
        self.assertFalse(self.port_file.exists())

    def test_stale_port_file_cleanup(self) -> None:
        # Write dead port number to port file
        self.port_file.write_text("59999", encoding="utf-8")

        test_file = Path(self.temp_dir.name) / "doc2.docx"
        test_file.touch()
        secondary_ipc = SingleInstanceIPC()
        forwarded = secondary_ipc.try_forward_to_existing_instance([test_file], timeout_sec=0.2)
        self.assertTrue(forwarded)


if __name__ == "__main__":
    unittest.main()
