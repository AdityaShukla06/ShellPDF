"""Application metadata definition module."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final


@dataclass(frozen=True, slots=True)
class AppMetadata:
    """Immutable application metadata model."""

    name: str
    version: str
    description: str
    author: str
    copyright: str
    app_id: str
    executable_name: str
    minimum_python_version: tuple[int, int]


APP_METADATA: Final[AppMetadata] = AppMetadata(
    name="ShellPDF",
    version="1.0.0",
    description="Windows desktop application for Office and LibreOffice to PDF conversion.",
    author="Aditya",
    copyright="Copyright (c) 2026 Aditya",
    app_id="com.shellpdf.app",
    executable_name="ShellPDF.exe",
    minimum_python_version=(3, 13),
)
