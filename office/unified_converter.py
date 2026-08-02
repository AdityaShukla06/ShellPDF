"""Unified document conversion engine with automatic backend selection and failure recovery."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Final, Optional, Union

from core.logger import get_logger
from core.utils import PathUtils
from office.base import BaseOfficeConverter, ConversionResult
from office.office_manager import OfficeManager

if TYPE_CHECKING:
    from libreoffice.libreoffice_manager import LibreOfficeManager

logger = get_logger(__name__)


class UnifiedConverter(BaseOfficeConverter):
    """Unified document converter with intelligent engine selection and failure recovery."""

    def __init__(
        self,
        office_manager: Optional[OfficeManager] = None,
        libreoffice_manager: Optional[LibreOfficeManager] = None,
    ) -> None:
        super().__init__(name="UnifiedConverter")
        self.office_manager: OfficeManager = office_manager or OfficeManager()

        if libreoffice_manager is None:
            from libreoffice.libreoffice_manager import LibreOfficeManager
            self.libreoffice_manager: LibreOfficeManager = LibreOfficeManager()
        else:
            self.libreoffice_manager = libreoffice_manager

    def is_available(self) -> bool:
        """Check if at least one conversion engine (MS Office or LibreOffice) is available."""
        return self.office_manager.is_available() or self.libreoffice_manager.is_available()

    def get_available_engines(self) -> dict[str, bool]:
        """Return status of all installed document conversion backends."""
        return {
            "ms_office": self.office_manager.is_available(),
            "libreoffice": self.libreoffice_manager.is_available(),
        }

    def convert(
        self,
        file: Union[str, Path],
        output_path: Optional[Union[str, Path]] = None,
    ) -> ConversionResult:
        """Convert document to PDF automatically selecting the best available engine.

        Implements failure recovery: If MS Office fails, automatically attempts fallback to LibreOffice.
        Never prompts the user.
        """
        source = PathUtils.sanitize_path(file)

        # 1. Try MS Office COM first if available
        if self.office_manager.is_available() and self.office_manager.is_extension_supported(source):
            logger.info(f"Attempting conversion for '{source.name}' via primary engine (MS Office COM)...")
            res = self.office_manager.convert(source, output_path)

            if res.success:
                return res

            # Primary engine failed -> Log warning & initiate failure recovery
            logger.warning(
                f"MS Office COM conversion failed for '{source.name}': {res.error_message}. Initiating automatic fallback to LibreOffice..."
            )

        # 2. Try LibreOffice CLI as secondary/fallback engine
        if self.libreoffice_manager.is_available() and self.libreoffice_manager.is_extension_supported(source):
            logger.info(f"Executing conversion for '{source.name}' via secondary engine (LibreOffice CLI)...")
            res_libre = self.libreoffice_manager.convert(source, output_path)
            return res_libre

        # 3. Neither engine succeeded / available
        engines = self.get_available_engines()
        error_msg = (
            f"No suitable or functioning conversion engine available for '{source.name}'. "
            f"Engine Availability: MS Office COM={engines['ms_office']}, LibreOffice={engines['libreoffice']}"
        )
        logger.error(error_msg)
        return ConversionResult(
            success=False,
            source_path=source,
            output_path=PathUtils.sanitize_path(output_path) if output_path else None,
            error_message=error_msg,
        )

    def convert_multiple(
        self,
        files: list[Union[str, Path]],
        output_dir: Optional[Union[str, Path]] = None,
    ) -> list[ConversionResult]:
        """Convert multiple files using auto-selecting unified engine."""
        logger.info(f"Starting unified batch conversion of {len(files)} files...")
        results: list[ConversionResult] = []

        out_directory: Optional[Path] = (
            PathUtils.sanitize_path(output_dir) if output_dir else None
        )
        if out_directory:
            PathUtils.ensure_directory_exists(out_directory)

        for src_file in files:
            source_path = PathUtils.sanitize_path(src_file)
            target_pdf: Optional[Path] = None
            if out_directory:
                target_pdf = out_directory / source_path.with_suffix(".pdf").name

            res = self.convert(source_path, target_pdf)
            results.append(res)

        successful_count = sum(1 for r in results if r.success)
        logger.info(
            f"Unified batch conversion completed: {successful_count}/{len(files)} succeeded."
        )
        return results
