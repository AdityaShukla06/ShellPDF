"""Configuration system with JSON serialization and environment overrides."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from core.constants import AppConstants, Environment
from core.exceptions import ConfigurationError
from core.logger import get_logger

logger = get_logger(__name__)


@dataclass
class AppConfig:
    """Application configuration schema."""

    environment: str = Environment.PRODUCTION.value
    debug: bool = False
    log_level: str = AppConstants.DEFAULT_LOG_LEVEL
    auto_check_updates: bool = True
    temp_dir: str = ""
    custom_converter_flags: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert configuration to dictionary representation."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AppConfig:
        """Instantiate AppConfig from a dictionary with strict validation."""
        valid_keys = {f.name for f in cls.__dataclass_fields__.values()}  # type: ignore[attr-defined]
        filtered_data = {k: v for k, v in data.items() if k in valid_keys}
        return cls(**filtered_data)


class ConfigManager:
    """Manages loading, validating, and saving application configuration."""

    def __init__(self, config_path: Path | None = None) -> None:
        self.config_path: Path = config_path or AppConstants.DEFAULT_CONFIG_PATH
        self._config: AppConfig = AppConfig()

    @property
    def config(self) -> AppConfig:
        """Get the current application configuration."""
        return self._config

    def load(self) -> AppConfig:
        """Load configuration from file with environment variable overrides."""
        if self.config_path.exists():
            try:
                with open(self.config_path, "r", encoding="utf-8") as file:
                    data = json.load(file)
                    self._config = AppConfig.from_dict(data)
                logger.info(f"Loaded configuration from '{self.config_path}'")
            except Exception as exc:
                logger.warning(
                    f"Could not parse config file '{self.config_path}': {exc}. Using default configuration."
                )
                self._config = AppConfig()
        else:
            logger.info(f"Config file '{self.config_path}' not found. Initializing with defaults.")
            self._config = AppConfig()
            self.save()

        self._apply_env_overrides()
        return self._config

    def save(self) -> None:
        """Save the current configuration to disk."""
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, "w", encoding="utf-8") as file:
                json.dump(self._config.to_dict(), file, indent=4)
            logger.info(f"Configuration saved to '{self.config_path}'")
        except Exception as exc:
            raise ConfigurationError(
                f"Failed to save configuration to '{self.config_path}': {exc}"
            ) from exc

    def _apply_env_overrides(self) -> None:
        """Override configuration fields using ENVIRONMENT variables if present."""
        env_val = os.getenv("SHELLPDF_ENV")
        if env_val:
            self._config.environment = env_val

        debug_val = os.getenv("SHELLPDF_DEBUG")
        if debug_val is not None:
            self._config.debug = debug_val.lower() in ("1", "true", "yes")

        log_level_val = os.getenv("SHELLPDF_LOG_LEVEL")
        if log_level_val:
            self._config.log_level = log_level_val.upper()
