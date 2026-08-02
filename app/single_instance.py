"""Single Instance Application Manager & IPC Payload Forwarder."""

from __future__ import annotations

import json
import socket
import threading
import time
from pathlib import Path
from typing import Callable, Optional

from core.constants import AppConstants
from core.logger import get_logger

logger = get_logger(__name__)


class SingleInstanceIPC:
    """Manages single application instance enforcement and IPC file path forwarding."""

    PORT_FILE: Path = AppConstants.USER_APPDATA_DIR / "ipc.port"

    def __init__(self, on_files_received: Optional[Callable[[list[Path]], None]] = None) -> None:
        self.on_files_received: Optional[Callable[[list[Path]], None]] = on_files_received
        self._server_socket: Optional[socket.socket] = None
        self._is_listening: bool = False
        self._listen_thread: Optional[threading.Thread] = None

    def try_forward_to_existing_instance(self, files: list[Path]) -> bool:
        """Attempt to send file list to an already running primary application instance.

        Returns True if files were successfully forwarded to a running instance, False otherwise.
        """
        if not self.PORT_FILE.exists():
            return False

        try:
            port = int(self.PORT_FILE.read_text(encoding="utf-8").strip())
        except Exception:
            return False

        file_strs = [str(f.resolve()) for f in files]
        payload = json.dumps({"files": file_strs}).encode("utf-8")

        try:
            client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client.settimeout(2.0)
            client.connect(("127.0.0.1", port))
            client.sendall(payload)
            client.close()
            logger.info(f"Forwarded {len(files)} file inputs to running primary ShellPDF instance.")
            return True
        except (OSError, ConnectionRefusedError):
            logger.debug("Existing IPC server port unresponsive. Assuming stale port file.")
            self._cleanup_port_file()
            return False

    def start_server(self) -> bool:
        """Start local IPC server listening for file paths from secondary instances."""
        try:
            self._server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._server_socket.bind(("127.0.0.1", 0))  # Bind to ephemeral port
            self._server_socket.listen(5)
            port = self._server_socket.getsockname()[1]

            AppConstants.USER_APPDATA_DIR.mkdir(parents=True, exist_ok=True)
            self.PORT_FILE.write_text(str(port), encoding="utf-8")

            self._is_listening = True
            self._listen_thread = threading.Thread(target=self._listen_loop, daemon=True)
            self._listen_thread.start()

            logger.info(f"SingleInstanceIPC server listening on 127.0.0.1:{port}")
            return True
        except Exception as exc:
            logger.error(f"Failed to start SingleInstanceIPC server: {exc}")
            return False

    def stop_server(self) -> None:
        """Stop IPC server and remove lock port file."""
        self._is_listening = False
        if self._server_socket:
            try:
                self._server_socket.close()
            except Exception:
                pass
        self._cleanup_port_file()

    def _cleanup_port_file(self) -> None:
        if self.PORT_FILE.exists():
            try:
                self.PORT_FILE.unlink()
            except Exception:
                pass

    def _listen_loop(self) -> None:
        while self._is_listening and self._server_socket:
            try:
                conn, _ = self._server_socket.accept()
                data = b""
                conn.settimeout(2.0)
                while True:
                    chunk = conn.recv(4096)
                    if not chunk:
                        break
                    data += chunk
                conn.close()

                if data:
                    parsed = json.loads(data.decode("utf-8"))
                    file_strs = parsed.get("files", [])
                    file_paths = [Path(p) for p in file_strs if p]
                    if file_paths and self.on_files_received:
                        logger.info(f"IPC server received {len(file_paths)} files from secondary instance.")
                        self.on_files_received(file_paths)
            except Exception:
                if not self._is_listening:
                    break
                time.sleep(0.1)
