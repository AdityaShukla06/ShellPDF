"""Main application lifecycle and context orchestrator."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Final, Optional

from app.metadata import APP_METADATA, AppMetadata
from core.config import AppConfig, ConfigManager
from core.constants import AppConstants
from core.exceptions import ShellPDFError
from core.logger import LoggerFactory, get_logger
from core.settings import SettingsManager, UserSettings
from core.utils import SystemUtils

logger = get_logger(__name__)


class ApplicationContext:
    """Dependency injection container holding application state."""

    def __init__(
        self,
        metadata: AppMetadata,
        config: AppConfig,
        settings: UserSettings,
    ) -> None:
        self.metadata: Final[AppMetadata] = metadata
        self.config: Final[AppConfig] = config
        self.settings: Final[UserSettings] = settings


class Application:
    """Core ShellPDF application lifecycle manager."""

    def __init__(self, config_path: Optional[Path] = None) -> None:
        self._metadata: AppMetadata = APP_METADATA
        self._config_manager: ConfigManager = ConfigManager(config_path)
        self._settings_manager: SettingsManager = SettingsManager()
        self._context: Optional[ApplicationContext] = None

    @property
    def context(self) -> ApplicationContext:
        """Access initialized application context."""
        if self._context is None:
            raise ShellPDFError("Application context has not been initialized.")
        return self._context

    def initialize(self) -> None:
        """Initialize core subsystems (Logging, Config, Settings)."""
        # 1. Setup Logger
        LoggerFactory.setup_logger(
            name=self._metadata.name,
            level=AppConstants.DEFAULT_LOG_LEVEL,
        )
        logger.info(f"Initializing {self._metadata.name} v{self._metadata.version}")
        logger.info(f"Python Runtime: {SystemUtils.get_python_version()}")

        # 2. Load Config & Settings
        config = self._config_manager.load()
        settings = self._settings_manager.load()

        # 3. Construct Application Context
        self._context = ApplicationContext(
            metadata=self._metadata,
            config=config,
            settings=settings,
        )
        logger.info("Application initialization complete.")

    def run(self, headless: bool = False) -> int:
        """Run application event loop.

        Args:
            headless: If True, skips launching GUI window (useful for CLI/testing).
        """
        try:
            self.initialize()

            if headless:
                logger.info("Headless mode requested. Exiting without GUI.")
                return AppConstants.EXIT_SUCCESS

            # Launch GUI
            from gui.window import MainWindow

            window = MainWindow(title=self._metadata.name, context=self.context)
            return window.run()

        except Exception as exc:
            logger.critical(f"Fatal application error: {exc}", exc_info=True)
            return AppConstants.EXIT_ERROR
