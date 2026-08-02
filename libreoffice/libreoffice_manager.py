"""LibreOffice CLI conversion manager implementation."""

from __future__ import annotations

import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Final, Optional, Union

from core.constants import AppConstants
from core.exceptions import ConversionError
from core.logger import get_logger
from core.utils import PathUtils, SystemUtils
from libreoffice.base import BaseLibreOfficeConverter
from office.base import ConversionResult

logger = get_logger(__name__)


class LibreOfficeManager(BaseLibreOfficeConverter):
    """LibreOffice headless CLI document conversion manager."""

    DEFAULT_TIMEOUT_SECONDS: Final[int] = 60

    ALL_SUPPORTED_EXTENSIONS: Final[tuple[str, ...]] = (
        AppConstants.WORD_EXTENSIONS
        + AppConstants.EXCEL_EXTENSIONS
        + AppConstants.POWERPOINT_EXTENSIONS
        + AppConstants.LIBREOFFICE_EXTENSIONS
        + (".docm", ".xlsm", ".pps", ".ppsx")
    )

    def __init__(self, executable_path: Optional[Union[str, Path]] = None) -> None:
        exec_p = Path(executable_path) if executable_path else None
        super().__init__(executable_path=exec_p)

    def find_executable(self) -> Optional[Path]:
        """Locate soffice.exe / libreoffice executable across PATH, Registry, and standard install dirs."""
        # 1. Check system PATH
        which_soffice = shutil.which("soffice") or shutil.which("libreoffice")
        if which_soffice and Path(which_soffice).exists():
            found = Path(which_soffice).resolve()
            logger.info(f"Found LibreOffice binary in PATH: '{found}'")
            return found

        if not SystemUtils.is_windows():
            return None

        # 2. Check standard Windows Installation directories
        candidate_paths = [
            Path(r"C:\Program Files\LibreOffice\program\soffice.exe"),
            Path(r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"),
            Path(os.getenv("LOCALAPPDATA", "")) / "Programs" / "LibreOffice" / "program" / "soffice.exe",
        ]

        for path in candidate_paths:
            if path.exists():
                logger.info(f"Found LibreOffice binary at candidate path: '{path}'")
                return path

        # 3. Check Windows Registry
        try:
            import winreg

            registry_keys = [
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\LibreOffice\UNO\InstallPath"),
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\LibreOffice\UNO\InstallPath"),
            ]
            for root_key, subkey in registry_keys:
                try:
                    with winreg.OpenKey(root_key, subkey) as key:
                        install_path, _ = winreg.QueryValueEx(key, "")
                        if install_path:
                            exe = Path(install_path) / "soffice.exe"
                            if exe.exists():
                                logger.info(f"Found LibreOffice binary via Registry: '{exe}'")
                                return exe
                except OSError:
                    continue
        except Exception as exc:
            logger.debug(f"LibreOffice registry scan failed: {exc}")

        logger.info("LibreOffice executable ('soffice.exe') was not found on this system.")
        return None

    def is_extension_supported(self, file_path: Union[str, Path]) -> bool:
        """Check if file extension is supported by LibreOffice."""
        ext = Path(file_path).suffix.lower()
        return ext in self.ALL_SUPPORTED_EXTENSIONS

    def convert(
        self,
        file: Union[str, Path],
        output_path: Optional[Union[str, Path]] = None,
        timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
    ) -> ConversionResult:
        """Convert a document to PDF using LibreOffice headless CLI."""
        start_time = time.perf_counter()
        source = PathUtils.sanitize_path(file)

        # 1. Validate source file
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

        # 2. Check LibreOffice binary availability
        if not self.is_available() or self.executable_path is None:
            msg = "LibreOffice executable ('soffice.exe') is not available on this system."
            logger.error(msg)
            return ConversionResult(
                success=False,
                source_path=source,
                error_message=msg,
                execution_time_seconds=time.perf_counter() - start_time,
            )

        # 3. Determine output path
        target_output: Path
        if output_path is None:
            target_output = source.with_suffix(".pdf")
        else:
            target_output = PathUtils.sanitize_path(output_path)

        out_dir = target_output.parent
        PathUtils.ensure_directory_exists(out_dir)

        # 4. Construct CLI command: soffice --headless --convert-to pdf "<source>" --outdir "<out_dir>"
        cmd = [
            str(self.executable_path),
            "--headless",
            "--convert-to",
            "pdf",
            str(source),
            "--outdir",
            str(out_dir),
        ]

        logger.debug(f"Executing LibreOffice CLI: {' '.join(cmd)}")

        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                check=False,
            )

            elapsed = time.perf_counter() - start_time

            if proc.returncode != 0:
                error_msg = f"LibreOffice process failed (code {proc.returncode}): {proc.stderr.strip() or proc.stdout.strip()}"
                logger.error(error_msg)
                return ConversionResult(
                    success=False,
                    source_path=source,
                    output_path=target_output,
                    error_message=error_msg,
                    execution_time_seconds=elapsed,
                )

            # LibreOffice outputs file with <source.stem>.pdf in out_dir
            default_generated_pdf = out_dir / f"{source.stem}.pdf"

            if default_generated_pdf.exists() and default_generated_pdf != target_output:
                if target_output.exists():
                    target_output.unlink()
                default_generated_pdf.rename(target_output)

            if not target_output.exists():
                error_msg = f"LibreOffice conversion finished but output PDF file was not created at '{target_output}'"
                logger.error(error_msg)
                return ConversionResult(
                    success=False,
                    source_path=source,
                    output_path=target_output,
                    error_message=error_msg,
                    execution_time_seconds=elapsed,
                )

            file_size = target_output.stat().st_size
            logger.info(
                f"Successfully converted '{source.name}' -> '{target_output.name}' using LibreOffice in {elapsed:.2f}s ({file_size} bytes)"
            )

            return ConversionResult(
                success=True,
                source_path=source,
                output_path=target_output,
                execution_time_seconds=elapsed,
                file_size_bytes=file_size,
                office_app_used="LibreOffice",
            )

        except subprocess.TimeoutExpired:
            elapsed = time.perf_counter() - start_time
            error_msg = f"LibreOffice conversion timed out after {timeout_seconds} seconds for '{source.name}'"
            logger.error(error_msg)
            return ConversionResult(
                success=False,
                source_path=source,
                output_path=target_output,
                error_message=error_msg,
                execution_time_seconds=elapsed,
            )
        except Exception as exc:
            elapsed = time.perf_counter() - start_time
            error_msg = f"LibreOffice conversion error for '{source.name}': {exc}"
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
        """Fulfill BaseLibreOfficeConverter abstract contract."""
        return self.convert(source_path, output_path)

    def convert_multiple(
        self,
        files: list[Union[str, Path]],
        output_dir: Optional[Union[str, Path]] = None,
        timeout_per_file: int = DEFAULT_TIMEOUT_SECONDS,
    ) -> list[ConversionResult]:
        """Convert multiple files using LibreOffice."""
        logger.info(f"Starting LibreOffice batch conversion of {len(files)} files...")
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

            res = self.convert(source_path, target_pdf, timeout_seconds=timeout_per_file)
            results.append(res)

        successful_count = sum(1 for r in results if r.success)
        logger.info(
            f"LibreOffice batch conversion completed: {successful_count}/{len(files)} succeeded."
        )
        return results
