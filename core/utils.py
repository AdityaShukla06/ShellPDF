"""Cross-platform and Windows specific helper utility module."""

from __future__ import annotations

import os
import platform
import sys
from pathlib import Path
from typing import Final

from core.logger import get_logger

logger = get_logger(__name__)

IS_WINDOWS: Final[bool] = platform.system().lower() == "windows"


class SystemUtils:
    """System and environment utility methods."""

    @staticmethod
    def is_windows() -> bool:
        """Check whether current OS is Windows."""
        return IS_WINDOWS

    @staticmethod
    def get_python_version() -> str:
        """Get human-readable Python version string."""
        return f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"

    @staticmethod
    def is_python_313_or_higher() -> bool:
        """Verify Python runtime version compatibility."""
        return sys.version_info >= (3, 13)


class PathUtils:
    """Cross-platform path manipulation and file system utilities."""

    @staticmethod
    def sanitize_path(path_input: Union[str, Path]) -> Path:
        """Sanitize, normalize, and resolve path input supporting Unicode filenames."""
        if isinstance(path_input, bytes):
            path_input = path_input.decode("utf-8", errors="replace")
        str_path = str(path_input).strip('"\'')
        p = Path(str_path)
        try:
            return p.resolve()
        except Exception:
            return p.absolute()

    @staticmethod
    def to_extended_path(path_obj: Path) -> str:
        """Convert path to Windows extended-length path format (\\\\?\\) for long paths (>240 chars)."""
        abs_str = str(path_obj.resolve())
        if IS_WINDOWS and len(abs_str) > 240 and not abs_str.startswith("\\\\?\\"):
            return "\\\\?\\" + abs_str
        return abs_str

    @staticmethod
    def ensure_directory_exists(dir_path: Path) -> Path:
        """Ensure specified directory exists on disk."""
        dir_path.mkdir(parents=True, exist_ok=True)
        return dir_path

    @staticmethod
    def is_supported_file(file_path: Path, supported_extensions: tuple[str, ...]) -> bool:
        """Check if file extension matches supported extension list."""
        return file_path.suffix.lower() in supported_extensions


class WindowsUtils:
    """Windows-specific operating system interactions."""

    @staticmethod
    def enable_high_dpi_awareness() -> None:
        """Enable Per-Monitor V2 High DPI Awareness on Windows."""
        if not IS_WINDOWS:
            return
        try:
            import ctypes
            # Try Per-Monitor V2 (Windows 10 1607+)
            ctypes.windll.shcore.SetProcessDpiAwareness(2)  # type: ignore[attr-defined]
            logger.info("High DPI Per-Monitor V2 Awareness enabled.")
        except Exception:
            try:
                import ctypes
                # Fallback System DPI Awareness
                ctypes.windll.user32.SetProcessDPIAware()  # type: ignore[attr-defined]
                logger.info("High DPI System Awareness enabled.")
            except Exception as exc:
                logger.debug(f"Could not enable High DPI awareness: {exc}")

    @staticmethod
    def is_admin() -> bool:
        """Check whether application process is running with administrative privileges."""
        if not IS_WINDOWS:
            return False
        try:
            import ctypes
            return ctypes.windll.shell32.IsUserAnAdmin() != 0  # type: ignore[attr-defined]
        except Exception as exc:
            logger.debug(f"Could not check admin status: {exc}")
            return False
