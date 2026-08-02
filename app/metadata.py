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
    description="Production-grade Windows application for Office to PDF document conversion.",
    author="ShellPDF Engineering Team",
    copyright="Copyright (c) 2026 ShellPDF. All rights reserved.",
    app_id="com.shellpdf.app",
    executable_name="ShellPDF.exe",
    minimum_python_version=(3, 13),
)
