"""LibreOffice converter interface and manager package."""

from __future__ import annotations

from libreoffice.base import BaseLibreOfficeConverter, ILibreOfficeConverter
from libreoffice.libreoffice_manager import LibreOfficeManager

__all__: list[str] = [
    "ILibreOfficeConverter",
    "BaseLibreOfficeConverter",
    "LibreOfficeManager",
]
