"""Abstract interface and base class for Microsoft Office converters (SOLID)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Protocol, Union, runtime_checkable


@dataclass(frozen=True, slots=True)
class ConversionResult:
    """Immutable result structure for document conversion operations."""

    success: bool
    source_path: Path
    output_path: Optional[Path] = None
    error_message: Optional[str] = None
    execution_time_seconds: float = 0.0
    file_size_bytes: int = 0
    office_app_used: str = ""


@runtime_checkable
class IOfficeConverter(Protocol):
    """Interface Segregation Principle: Contract for Office conversion implementations."""

    def is_available(self) -> bool:
        """Check if Microsoft Office is installed and available via COM automation."""
        ...

    def convert(
        self,
        file: Union[str, Path],
        output_path: Optional[Union[str, Path]] = None,
    ) -> ConversionResult:
        """Convert a single Office document to PDF."""
        ...

    def convert_multiple(
        self,
        files: list[Union[str, Path]],
        output_dir: Optional[Union[str, Path]] = None,
    ) -> list[ConversionResult]:
        """Convert multiple Office documents to PDF."""
        ...


class BaseOfficeConverter(ABC, IOfficeConverter):
    """Abstract Base Class providing common converter behavior (Open/Closed Principle)."""

    def __init__(self, name: str = "BaseOfficeConverter") -> None:
        self.name: str = name

    @abstractmethod
    def is_available(self) -> bool:
        """Check availability of underlying Office suite automation engine."""
        pass

    @abstractmethod
    def convert(
        self,
        file: Union[str, Path],
        output_path: Optional[Union[str, Path]] = None,
    ) -> ConversionResult:
        """Perform conversion of source document to target PDF path."""
        pass

    @abstractmethod
    def convert_multiple(
        self,
        files: list[Union[str, Path]],
        output_dir: Optional[Union[str, Path]] = None,
    ) -> list[ConversionResult]:
        """Perform batch conversion of multiple source documents."""
        pass

    def validate_source_file(self, source_path: Path) -> None:
        """Common validation helper for source files."""
        if not source_path.exists():
            raise FileNotFoundError(f"Source file does not exist: '{source_path}'")
        if not source_path.is_file():
            raise ValueError(f"Source path is not a file: '{source_path}'")
