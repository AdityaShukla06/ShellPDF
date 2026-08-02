"""Abstract interface and base class for LibreOffice converters (SOLID)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional, Protocol, runtime_checkable

from office.base import ConversionResult


@runtime_checkable
class ILibreOfficeConverter(Protocol):
    """Contract for LibreOffice CLI converter engines."""

    def find_executable(self) -> Optional[Path]:
        """Locate LibreOffice executable path on host system."""
        ...

    def is_available(self) -> bool:
        """Check if LibreOffice binary is available for execution."""
        ...

    def convert_to_pdf(
        self,
        source_path: Path,
        output_path: Optional[Path] = None,
    ) -> ConversionResult:
        """Convert document using LibreOffice headless command line interface."""
        ...


class BaseLibreOfficeConverter(ABC, ILibreOfficeConverter):
    """Abstract Base Class for LibreOffice conversion handling."""

    def __init__(self, executable_path: Optional[Path] = None) -> None:
        self.executable_path: Optional[Path] = executable_path or self.find_executable()

    @abstractmethod
    def find_executable(self) -> Optional[Path]:
        """Locate soffice.exe / libreoffice executable."""
        pass

    def is_available(self) -> bool:
        """Check availability of LibreOffice binary."""
        return self.executable_path is not None and self.executable_path.exists()

    @abstractmethod
    def convert_to_pdf(
        self,
        source_path: Path,
        output_path: Optional[Path] = None,
    ) -> ConversionResult:
        """Execute headless LibreOffice conversion."""
        pass

    def validate_source_file(self, source_path: Path) -> None:
        """Common validation helper for source files."""
        if not source_path.exists():
            raise FileNotFoundError(f"Source file does not exist: '{source_path}'")
        if not source_path.is_file():
            raise ValueError(f"Source path is not a file: '{source_path}'")
