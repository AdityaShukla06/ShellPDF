"""Microsoft Office COM Automation Manager implementation."""

from __future__ import annotations

import time
import threading
from pathlib import Path
from typing import Final, Optional, Union

from core.constants import AppConstants
from core.exceptions import ConversionError, OfficeAutomationError
from core.logger import get_logger
from core.utils import PathUtils, SystemUtils, WindowsUtils
from office.base import BaseOfficeConverter, ConversionResult

logger = get_logger(__name__)

# COM imports with fallback for non-Windows or environments without pywin32
try:
    import pythoncom  # type: ignore[import-not-found]
    import win32com.client  # type: ignore[import-not-found]

    HAS_PYWIN32 = True
except ImportError:
    pythoncom = None  # type: ignore[assignment]
    win32com = None  # type: ignore[assignment]
    HAS_PYWIN32 = False


# COM Fixed Format Constants
WD_EXPORT_FORMAT_PDF: Final[int] = 17  # Word wdExportFormatPDF
PP_SAVE_AS_PDF: Final[int] = 32  # PowerPoint ppSaveAsPDF
XL_TYPE_PDF: Final[int] = 0  # Excel xlTypePDF


class OfficeManager(BaseOfficeConverter):
    """Reusable Microsoft Office COM automation conversion manager."""

    WORD_EXTENSIONS: Final[tuple[str, ...]] = AppConstants.WORD_EXTENSIONS + (".docm",)
    POWERPOINT_EXTENSIONS: Final[tuple[str, ...]] = AppConstants.POWERPOINT_EXTENSIONS + (
        ".pps",
        ".ppsx",
    )
    EXCEL_EXTENSIONS: Final[tuple[str, ...]] = AppConstants.EXCEL_EXTENSIONS + (".xlsm",)

    ALL_SUPPORTED_EXTENSIONS: Final[tuple[str, ...]] = (
        WORD_EXTENSIONS + POWERPOINT_EXTENSIONS + EXCEL_EXTENSIONS
    )

    def __init__(self) -> None:
        super().__init__(name="OfficeManager")
        self._office_detection_cache: Optional[dict[str, bool]] = None

    def detect_office_installation(self) -> dict[str, bool]:
        """Detect which MS Office applications are registered on the system."""
        if self._office_detection_cache is not None:
            return self._office_detection_cache

        detection: dict[str, bool] = {
            "word": False,
            "excel": False,
            "powerpoint": False,
            "available": False,
        }

        if not SystemUtils.is_windows():
            logger.warning("Non-Windows OS detected. Office COM detection skipped.")
            self._office_detection_cache = detection
            return detection

        # 1. Fast Windows Registry check
        try:
            import winreg
            for app_key, prog_id in [
                ("word", "Word.Application"),
                ("excel", "Excel.Application"),
                ("powerpoint", "PowerPoint.Application"),
            ]:
                try:
                    key = winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, prog_id)
                    winreg.CloseKey(key)
                    detection[app_key] = True
                except OSError:
                    detection[app_key] = False
        except Exception as exc:
            logger.debug(f"Registry detection error: {exc}")

        # 2. Fallback COM Dispatch check if registry check fails and pywin32 available
        if not any([detection["word"], detection["excel"], detection["powerpoint"]]) and HAS_PYWIN32:
            for app_key, prog_id in [
                ("word", "Word.Application"),
                ("excel", "Excel.Application"),
                ("powerpoint", "PowerPoint.Application"),
            ]:
                try:
                    if pythoncom:
                        pythoncom.CoInitialize()
                    com_app = win32com.client.Dispatch(prog_id)
                    detection[app_key] = True
                    del com_app
                except Exception as exc:
                    logger.debug(f"COM detection failed for '{prog_id}': {exc}")
                finally:
                    if pythoncom:
                        pythoncom.CoUninitialize()

        detection["available"] = any([detection["word"], detection["excel"], detection["powerpoint"]])
        self._office_detection_cache = detection
        logger.info(f"Office COM Detection Result: {detection}")
        return detection

    def is_available(self) -> bool:
        """Check if at least one MS Office COM application is available."""
        return self.detect_office_installation()["available"]

    def is_extension_supported(self, file_path: Union[str, Path]) -> bool:
        """Check if file extension is supported by OfficeManager."""
        ext = Path(file_path).suffix.lower()
        return ext in self.ALL_SUPPORTED_EXTENSIONS

    def convert(
        self,
        file: Union[str, Path],
        output_path: Optional[Union[str, Path]] = None,
    ) -> ConversionResult:
        """Convert a single MS Office document (Word, PowerPoint, Excel) to PDF."""
        start_time = time.perf_counter()
        source = PathUtils.sanitize_path(file)

        # 1. Validate Source File
        try:
            self.validate_source_file(source)
        except Exception as exc:
            logger.error(f"Source file validation failed for '{source}': {exc}")
            return ConversionResult(
                success=False,
                source_path=source,
                error_message=str(exc),
                execution_time_seconds=time.perf_counter() - start_time,
            )

        # 2. Determine Output Path
        target_output: Path
        if output_path is None:
            target_output = source.with_suffix(".pdf")
        else:
            target_output = PathUtils.sanitize_path(output_path)

        PathUtils.ensure_directory_exists(target_output.parent)

        # 3. Check OS & COM Requirements
        if not SystemUtils.is_windows() or not HAS_PYWIN32:
            msg = "Office COM conversion is only supported on Windows OS with pywin32 installed."
            logger.error(msg)
            return ConversionResult(
                success=False,
                source_path=source,
                output_path=target_output,
                error_message=msg,
                execution_time_seconds=time.perf_counter() - start_time,
            )

        # 4. Route conversion by file extension
        ext = source.suffix.lower()
        try:
            if ext in self.WORD_EXTENSIONS:
                self._convert_word(source, target_output)
                app_used = "Word"
            elif ext in self.POWERPOINT_EXTENSIONS:
                self._convert_powerpoint(source, target_output)
                app_used = "PowerPoint"
            elif ext in self.EXCEL_EXTENSIONS:
                self._convert_excel(source, target_output)
                app_used = "Excel"
            else:
                msg = f"Unsupported file extension: '{ext}'"
                logger.error(msg)
                return ConversionResult(
                    success=False,
                    source_path=source,
                    output_path=target_output,
                    error_message=msg,
                    execution_time_seconds=time.perf_counter() - start_time,
                )

            elapsed = time.perf_counter() - start_time
            file_size = target_output.stat().st_size if target_output.exists() else 0
            logger.info(
                f"Successfully converted '{source.name}' -> '{target_output.name}' using {app_used} in {elapsed:.2f}s ({file_size} bytes)"
            )

            return ConversionResult(
                success=True,
                source_path=source,
                output_path=target_output,
                execution_time_seconds=elapsed,
                file_size_bytes=file_size,
                office_app_used=app_used,
            )

        except Exception as exc:
            elapsed = time.perf_counter() - start_time
            error_msg = f"COM conversion failed for '{source.name}': {exc}"
            logger.error(error_msg, exc_info=True)
            return ConversionResult(
                success=False,
                source_path=source,
                output_path=target_output,
                error_message=error_msg,
                execution_time_seconds=elapsed,
            )

    def convert_to_pdf(
        self,
        source_path: Path,
        output_path: Optional[Path] = None,
    ) -> ConversionResult:
        """Fulfill BaseOfficeConverter abstract contract."""
        return self.convert(source_path, output_path)

    def convert_multiple(
        self,
        files: list[Union[str, Path]],
        output_dir: Optional[Union[str, Path]] = None,
    ) -> list[ConversionResult]:
        """Convert a list of Office documents to PDF."""
        logger.info(f"Starting batch conversion of {len(files)} files...")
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
            f"Batch conversion completed: {successful_count}/{len(files)} succeeded."
        )
        return results

    # Private COM Conversion Handlers
    def _convert_word(self, source_path: Path, output_path: Path) -> None:
        """Convert Word document (.doc, .docx, .docm) to PDF via Word.Application."""
        logger.debug(f"Opening Word COM automation for '{source_path.name}'")
        if pythoncom:
            pythoncom.CoInitialize()

        word_app = None
        doc = None
        try:
            word_app = win32com.client.DispatchEx("Word.Application")
            word_app.Visible = False
            word_app.DisplayAlerts = 0  # wdAlertsNone
            try:
                # msoAutomationSecurityForceDisable = 3
                word_app.AutomationSecurity = 3
            except Exception:
                pass

            doc = word_app.Documents.Open(
                FileName=str(source_path),
                ReadOnly=True,
                ConfirmConversions=False,
                AddToRecentFiles=False,
            )

            # ExportAsFixedFormat(OutputFileName, ExportFormat=17)
            doc.ExportAsFixedFormat(
                OutputFileName=str(output_path),
                ExportFormat=WD_EXPORT_FORMAT_PDF,
            )
        finally:
            if doc is not None:
                try:
                    doc.Close(SaveChanges=0)  # wdDoNotSaveChanges
                except Exception as exc:
                    logger.debug(f"Word doc.Close error: {exc}")
            if word_app is not None:
                try:
                    word_app.Quit()
                except Exception as exc:
                    logger.debug(f"Word app.Quit error: {exc}")
            if pythoncom:
                pythoncom.CoUninitialize()

    _ppt_lock: Final[threading.Lock] = threading.Lock()

    def _convert_powerpoint(self, source_path: Path, output_path: Path) -> None:
        """Convert PowerPoint presentation (.ppt, .pptx, .pps, .ppsx) to PDF via PowerPoint.Application."""
        logger.debug(f"Opening PowerPoint COM automation for '{source_path.name}'")
        with self._ppt_lock:
            if pythoncom:
                pythoncom.CoInitialize()

            ppt_app = None
            presentation = None
            try:
                ppt_app = win32com.client.DispatchEx("PowerPoint.Application")
                try:
                    # ppAlertsNone = 1
                    ppt_app.DisplayAlerts = 1
                except Exception:
                    pass

                # PowerPoint requires WithWindow=False when opening headless
                presentation = ppt_app.Presentations.Open(
                    FileName=str(source_path),
                    ReadOnly=True,
                    WithWindow=False,
                )

                # SaveAs(FileName, FileFormat=32)
                presentation.SaveAs(
                    FileName=str(output_path),
                    FileFormat=PP_SAVE_AS_PDF,
                )
            finally:
                if presentation is not None:
                    try:
                        presentation.Close()
                    except Exception as exc:
                        logger.debug(f"PowerPoint presentation.Close error: {exc}")
                if ppt_app is not None:
                    try:
                        ppt_app.Quit()
                    except Exception as exc:
                        logger.debug(f"PowerPoint app.Quit error: {exc}")
                if pythoncom:
                    pythoncom.CoUninitialize()

    def _convert_excel(self, source_path: Path, output_path: Path) -> None:
        """Convert Excel spreadsheet (.xls, .xlsx, .xlsm) to PDF via Excel.Application."""
        logger.debug(f"Opening Excel COM automation for '{source_path.name}'")
        if pythoncom:
            pythoncom.CoInitialize()

        excel_app = None
        workbook = None
        try:
            excel_app = win32com.client.DispatchEx("Excel.Application")
            excel_app.Visible = False
            excel_app.DisplayAlerts = False
            excel_app.ScreenUpdating = False
            excel_app.EnableEvents = False

            workbook = excel_app.Workbooks.Open(
                Filename=str(source_path),
                ReadOnly=True,
            )

            # ExportAsFixedFormat(Type=0, Filename=...)
            workbook.ExportAsFixedFormat(
                Type=XL_TYPE_PDF,
                Filename=str(output_path),
            )
        finally:
            if workbook is not None:
                try:
                    workbook.Close(SaveChanges=False)
                except Exception as exc:
                    logger.debug(f"Excel workbook.Close error: {exc}")
            if excel_app is not None:
                try:
                    excel_app.Quit()
                except Exception as exc:
                    logger.debug(f"Excel app.Quit error: {exc}")
            if pythoncom:
                pythoncom.CoUninitialize()
