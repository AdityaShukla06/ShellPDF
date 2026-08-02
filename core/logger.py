"""Production logging system with console and rotating file handlers."""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Final

from core.constants import AppConstants
from core.exceptions import LoggingError


class LoggerFactory:
    """Factory for creating and configuring application loggers."""

    _initialized: bool = False

    @classmethod
    def setup_logger(
        self,
        name: str = AppConstants.APP_NAME,
        log_dir: Path = AppConstants.LOG_DIR,
        level: str = AppConstants.DEFAULT_LOG_LEVEL,
        log_to_console: bool = True,
        log_to_file: bool = True,
    ) -> logging.Logger:
        """Configures and returns a thread-safe rotating logger instance."""
        logger: logging.Logger = logging.getLogger(name)

        if logger.handlers:
            return logger

        log_level = getattr(logging, level.upper(), logging.INFO)
        logger.setLevel(log_level)
        logger.propagate = False

        formatter: logging.Formatter = logging.Formatter(
            fmt="[%(asctime)s] [%(levelname)s] [%(name)s:%(filename)s:%(lineno)d] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        if log_to_console:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setFormatter(formatter)
            console_handler.setLevel(log_level)
            logger.addHandler(console_handler)

        if log_to_file:
            try:
                log_dir.mkdir(parents=True, exist_ok=True)
                file_path: Path = log_dir / AppConstants.LOG_FILE_NAME
                file_handler = RotatingFileHandler(
                    filename=file_path,
                    maxBytes=AppConstants.MAX_LOG_BYTES,
                    backupCount=AppConstants.LOG_BACKUP_COUNT,
                    encoding="utf-8",
                )
                file_handler.setFormatter(formatter)
                file_handler.setLevel(log_level)
                logger.addHandler(file_handler)
            except Exception as exc:
                raise LoggingError(
                    f"Failed to set up file log handler at '{log_dir}': {exc}"
                ) from exc

        LoggerFactory._initialized = True
        return logger

    @classmethod
    def close_logger(cls, name: str = AppConstants.APP_NAME) -> None:
        """Close and remove all handlers for the specified logger."""
        logger = logging.getLogger(name)
        handlers = logger.handlers[:]
        for handler in handlers:
            handler.close()
            logger.removeHandler(handler)


def get_logger(name: str = AppConstants.APP_NAME) -> logging.Logger:
    """Retrieve or create an application logger."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        return LoggerFactory.setup_logger(name=name)
    return logger
