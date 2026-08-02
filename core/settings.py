"""Settings manager for user preferences and persistent application state."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from core.constants import AppConstants
from core.exceptions import SettingsError
from core.logger import get_logger

logger = get_logger(__name__)


@dataclass
class UserSettings:
    """User preference settings model."""

    theme: str = "system"
    overwrite_existing_pdf: bool = False
    open_pdf_after_conversion: bool = True
    default_output_directory: str = ""
    preferred_converter: str = "office"  # 'office' or 'libreoffice'
    remember_window_position: bool = True
    window_x: int = -1
    window_y: int = -1

    def to_dict(self) -> dict[str, Any]:
        """Serialize settings to dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> UserSettings:
        """Instantiate settings from dictionary with fallback validation."""
        valid_keys = {f.name for f in cls.__dataclass_fields__.values()}  # type: ignore[attr-defined]
        filtered = {k: v for k, v in data.items() if k in valid_keys}
        return cls(**filtered)


class SettingsManager:
    """Thread-safe manager for reading and writing user settings."""

    def __init__(self, settings_path: Path | None = None) -> None:
        self.settings_path: Path = settings_path or AppConstants.DEFAULT_SETTINGS_PATH
        self._settings: UserSettings = UserSettings()

    @property
    def settings(self) -> UserSettings:
        """Access current user settings."""
        return self._settings

    def load(self) -> UserSettings:
        """Load user settings from persistent disk storage."""
        if self.settings_path.exists():
            try:
                with open(self.settings_path, "r", encoding="utf-8") as file:
                    data = json.load(file)
                    self._settings = UserSettings.from_dict(data)
                logger.info(f"Loaded settings from '{self.settings_path}'")
            except Exception as exc:
                logger.warning(
                    f"Failed to read settings from '{self.settings_path}': {exc}. Resetting to defaults."
                )
                self._settings = UserSettings()
        else:
            logger.info("No existing settings file found. Initializing default settings.")
            self._settings = UserSettings()
            self.save()

        return self._settings

    def save(self) -> None:
        """Persist current settings to disk."""
        try:
            self.settings_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.settings_path, "w", encoding="utf-8") as file:
                json.dump(self._settings.to_dict(), file, indent=4)
            logger.info(f"Saved settings to '{self.settings_path}'")
        except Exception as exc:
            raise SettingsError(
                f"Failed to write settings file '{self.settings_path}': {exc}"
            ) from exc

    def update(self, **kwargs: Any) -> None:
        """Update individual settings fields and auto-save."""
        for key, value in kwargs.items():
            if hasattr(self._settings, key):
                setattr(self._settings, key, value)
            else:
                raise SettingsError(f"Invalid setting field: '{key}'")
        self.save()

    def reset_to_defaults(self) -> None:
        """Reset all user settings to default values."""
        self._settings = UserSettings()
        self.save()
        logger.info("Settings reset to defaults.")
