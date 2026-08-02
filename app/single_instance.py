"""Single Instance Application Manager & IPC Payload Forwarder."""

from __future__ import annotations

import ctypes
import json
import socket
import sys
import threading
import time
from pathlib import Path
from typing import Callable, Optional

from core.constants import AppConstants
from core.logger import get_logger

logger = get_logger(__name__)

MUTEX_NAME = "Local\\ShellPDF_SingleInstance_Mutex_v1"
ERROR_ALREADY_EXISTS = 183


class SingleInstanceIPC:
    """Manages single application instance enforcement and IPC file path forwarding."""

    PORT_FILE: Path = AppConstants.USER_APPDATA_DIR / "ipc.port"

    def __init__(self, on_files_received: Optional[Callable[[list[Path]], None]] = None) -> None:
        self.on_files_received: Optional[Callable[[list[Path]], None]] = on_files_received
        self._server_socket: Optional[socket.socket] = None
        self._is_listening: bool = False
        self._listen_thread: Optional[threading.Thread] = None
        self._pending_files: list[Path] = []
        self._batch_timer: Optional[threading.Timer] = None
        self._lock: threading.Lock = threading.Lock()
        self._mutex_handle: Optional[int] = None

    def acquire_mutex(self) -> bool:
        """Attempt to acquire system-wide Win32 Named Mutex.

        Returns True if this process is the PRIMARY instance.
        Returns False if another instance is already running (SECONDARY instance).
        """
        if sys.platform == "win32":
            try:
                kernel32 = ctypes.windll.kernel32
                mutex_handle = kernel32.CreateMutexW(None, True, MUTEX_NAME)
                last_error = kernel32.GetLastError()

                if last_error == ERROR_ALREADY_EXISTS:
                    logger.info("Secondary application instance detected via Win32 Named Mutex.")
                    if mutex_handle:
                        kernel32.CloseHandle(mutex_handle)
                    return False

                self._mutex_handle = mutex_handle
                logger.info("Primary application instance acquired Win32 Named Mutex lock.")
                return True
            except Exception as exc:
                logger.warning(f"Failed to acquire Win32 Named Mutex: {exc}")
                return True
        return True

    def release_mutex(self) -> None:
        """Release Win32 Named Mutex handle."""
        if sys.platform == "win32" and self._mutex_handle:
            try:
                ctypes.windll.kernel32.CloseHandle(self._mutex_handle)
                self._mutex_handle = None
            except Exception:
                pass

    def try_forward_to_existing_instance(self, files: list[Path], timeout_sec: float = 3.0) -> bool:
        """Attempt to send file list to an already running primary application instance.

        Polls for the port file up to timeout_sec seconds to handle rapid concurrent Explorer invocations.
        Returns True if files were forwarded or if secondary process should exit.
        """
        file_strs = [str(f.resolve()) for f in files if f.exists()]
        payload = json.dumps({"files": file_strs}).encode("utf-8")

        start_time = time.time()
        while time.time() - start_time < timeout_sec:
            if self.PORT_FILE.exists():
                try:
                    port = int(self.PORT_FILE.read_text(encoding="utf-8").strip())
                    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    client.settimeout(2.0)
                    client.connect(("127.0.0.1", port))
                    client.sendall(payload)
                    client.close()
                    logger.info(f"Successfully forwarded {len(file_strs)} files to primary instance.")
                    return True
                except (OSError, ConnectionRefusedError, ValueError) as exc:
                    logger.debug(f"IPC connection attempt failed: {exc}. Retrying...")
                    time.sleep(0.05)
            else:
                time.sleep(0.05)

        logger.warning("Timed out waiting for primary instance IPC socket. Terminating secondary process.")
        return True

    def start_server(self) -> bool:
        """Start local IPC server listening for file paths from secondary instances."""
        try:
            self._server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._server_socket.bind(("127.0.0.1", 0))  # Bind to ephemeral port
            self._server_socket.listen(20)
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
        with self._lock:
            if self._batch_timer:
                self._batch_timer.cancel()
                self._batch_timer = None
        if self._server_socket:
            try:
                self._server_socket.close()
            except Exception:
                pass
        self._cleanup_port_file()
        self.release_mutex()

    def _cleanup_port_file(self) -> None:
        if self.PORT_FILE.exists():
            try:
                self.PORT_FILE.unlink()
            except Exception:
                pass

    def _enqueue_files_buffered(self, file_paths: list[Path]) -> None:
        with self._lock:
            for p in file_paths:
                if p not in self._pending_files:
                    self._pending_files.append(p)

            if self._batch_timer:
                self._batch_timer.cancel()

            self._batch_timer = threading.Timer(0.15, self._flush_pending_files)
            self._batch_timer.start()

    def _flush_pending_files(self) -> None:
        with self._lock:
            files_to_dispatch = list(self._pending_files)
            self._pending_files.clear()
            self._batch_timer = None

        if files_to_dispatch and self.on_files_received:
            logger.info(f"Dispatching batched {len(files_to_dispatch)} IPC files to GUI queue.")
            self.on_files_received(files_to_dispatch)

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
                    if file_paths:
                        self._enqueue_files_buffered(file_paths)
            except Exception:
                if not self._is_listening:
                    break
                time.sleep(0.05)
