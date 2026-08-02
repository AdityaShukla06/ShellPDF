"""Error handling framework and custom exception hierarchy."""

from __future__ import annotations

from enum import Enum, unique
from typing import Any, Callable, TypeVar


@unique
class ErrorCode(str, Enum):
    """Standardized application error codes."""

    UNKNOWN = "ERR_UNKNOWN"
    CONFIG_LOAD = "ERR_CONFIG_LOAD"
    CONFIG_SAVE = "ERR_CONFIG_SAVE"
    SETTINGS_INVALID = "ERR_SETTINGS_INVALID"
    SETTINGS_SAVE = "ERR_SETTINGS_SAVE"
    LOGGER_INIT = "ERR_LOGGER_INIT"
    GUI_INIT = "ERR_GUI_INIT"
    REGISTRY_ACCESS = "ERR_REGISTRY_ACCESS"
    OFFICE_AUTOMATION = "ERR_OFFICE_AUTOMATION"
    LIBREOFFICE_NOT_FOUND = "ERR_LIBREOFFICE_NOT_FOUND"
    CONVERSION_FAILED = "ERR_CONVERSION_FAILED"


class ShellPDFError(Exception):
    """Base exception for all domain errors within ShellPDF."""

    def __init__(
        self,
        message: str,
        code: ErrorCode = ErrorCode.UNKNOWN,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message: str = message
        self.code: ErrorCode = code
        self.details: dict[str, Any] = details or {}

    def __str__(self) -> str:
        return f"[{self.code.value}] {self.message}"


class ConfigurationError(ShellPDFError):
    """Raised when configuration loading, parsing, or validation fails."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code=ErrorCode.CONFIG_LOAD, details=details)


class SettingsError(ShellPDFError):
    """Raised when application settings operations fail."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code=ErrorCode.SETTINGS_INVALID, details=details)


class LoggingError(ShellPDFError):
    """Raised when logging system initialization or output fails."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code=ErrorCode.LOGGER_INIT, details=details)


class GUIError(ShellPDFError):
    """Raised when user interface initialization or rendering fails."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code=ErrorCode.GUI_INIT, details=details)


class RegistryError(ShellPDFError):
    """Raised when Windows Registry read/write operations fail."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code=ErrorCode.REGISTRY_ACCESS, details=details)


class OfficeAutomationError(ShellPDFError):
    """Raised when Microsoft Office COM automation operations fail."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code=ErrorCode.OFFICE_AUTOMATION, details=details)


class ConversionError(ShellPDFError):
    """Raised when document conversion operations fail."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code=ErrorCode.CONVERSION_FAILED, details=details)


F = TypeVar("F", bound=Callable[..., Any])


def safe_execution(default_return: Any = None) -> Callable[[F], F]:
    """Decorator to safely execute functions and suppress unhandled exceptions."""

    def decorator(func: F) -> F:
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            try:
                return func(*args, **kwargs)
            except Exception:
                return default_return

        return wrapper  # type: ignore[return-value]

    return decorator
