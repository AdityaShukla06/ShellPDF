"""ShellPDF Application Package.

Production-grade Windows application foundation for Office document conversion.
"""

from __future__ import annotations

from app.application import Application
from app.metadata import APP_METADATA, AppMetadata

__all__: list[str] = [
    "Application",
    "AppMetadata",
    "APP_METADATA",
]
