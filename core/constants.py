"""Application constants module."""

from __future__ import annotations

import os
import sys
from enum import Enum, unique
from pathlib import Path
from typing import Final


@unique
class Environment(str, Enum):
    """Application runtime environment enumeration."""

    DEVELOPMENT = "development"
    TESTING = "testing"
    PRODUCTION = "production"


class AppConstants:
    """Centralized application constants."""

    APP_NAME: Final[str] = "ShellPDF"
    DEFAULT_WINDOW_TITLE: Final[str] = "ShellPDF"
    DEFAULT_WINDOW_WIDTH: Final[int] = 800
    DEFAULT_WINDOW_HEIGHT: Final[int] = 600
    MIN_WINDOW_WIDTH: Final[int] = 400
    MIN_WINDOW_HEIGHT: Final[int] = 300

    # Paths
    # Determine base directory depending on standard execution or PyInstaller frozen mode
    if getattr(sys, "frozen", False):
        BASE_DIR: Final[Path] = Path(sys.executable).resolve().parent
    else:
        BASE_DIR: Final[Path] = Path(__file__).resolve().parent.parent
    USER_APPDATA_DIR: Final[Path] = (
        Path(os.getenv("APPDATA", Path.home() / "AppData" / "Roaming")) / APP_NAME
    )
    DEFAULT_CONFIG_PATH: Final[Path] = USER_APPDATA_DIR / "config.json"
    DEFAULT_SETTINGS_PATH: Final[Path] = USER_APPDATA_DIR / "settings.json"
    LOG_DIR: Final[Path] = USER_APPDATA_DIR / "logs"
    LOG_FILE_NAME: Final[str] = "shellpdf.log"

    # Supported File Extensions for future phase
    WORD_EXTENSIONS: Final[tuple[str, ...]] = (".doc", ".docx")
    EXCEL_EXTENSIONS: Final[tuple[str, ...]] = (".xls", ".xlsx")
    POWERPOINT_EXTENSIONS: Final[tuple[str, ...]] = (".ppt", ".pptx")
    LIBREOFFICE_EXTENSIONS: Final[tuple[str, ...]] = (".odt", ".ods", ".odp", ".rtf")

    # Logging
    DEFAULT_LOG_LEVEL: Final[str] = "INFO"
    MAX_LOG_BYTES: Final[int] = 5 * 1024 * 1024  # 5 MB
    LOG_BACKUP_COUNT: Final[int] = 5

    # Exit codes
    EXIT_SUCCESS: Final[int] = 0
    EXIT_ERROR: Final[int] = 1
    EXIT_INVALID_ARGS: Final[int] = 2
