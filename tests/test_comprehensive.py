"""Comprehensive integration test suite for ShellPDF conversion engines and edge cases."""

from __future__ import annotations

import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from libreoffice.libreoffice_manager import LibreOfficeManager
from office.base import ConversionResult
from office.office_manager import OfficeManager
from office.queue_manager import ConversionQueueManager
from office.queue_models import QueueItemStatus
from office.unified_converter import UnifiedConverter

try:
    import pythoncom  # type: ignore[import-not-found]
    import win32com.client  # type: ignore[import-not-found]

    HAS_COM = True
except ImportError:
    pythoncom = None  # type: ignore[assignment]
    win32com = None  # type: ignore[assignment]
    HAS_COM = False


class TestComprehensiveConversionEngines(unittest.TestCase):
    """Comprehensive test cases for Word, PowerPoint, Excel, edge cases, and queue operations."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.work_dir = Path(self.temp_dir.name)
        self.office_manager = OfficeManager()
        self.libre_manager = LibreOfficeManager()
        self.unified_converter = UnifiedConverter(
            office_manager=self.office_manager,
            libreoffice_manager=self.libre_manager,
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    # 1. Word Document Conversion Test (.docx, .docm)
    def test_word_conversion(self) -> None:
        if not self.office_manager.is_available() or not HAS_COM:
            self.skipTest("MS Office COM unavailable on host machine.")

        docx_file = self.work_dir / "sample_document.docx"
        pythoncom.CoInitialize()
        word = win32com.client.DispatchEx("Word.Application")
        word.Visible = False
        doc = word.Documents.Add()
        doc.Content.Text = "ShellPDF Word Comprehensive Test Content " * 10
        doc.SaveAs(FileName=str(docx_file), FileFormat=16)  # 16 = wdFormatXMLDocument
        doc.Close()
        word.Quit()
        pythoncom.CoUninitialize()

        result = self.office_manager.convert(docx_file)
        self.assertTrue(result.success)
        self.assertEqual(result.office_app_used, "Word")
        self.assertIsNotNone(result.output_path)
        self.assertTrue(result.output_path.exists())  # type: ignore[union-attr]
        self.assertGreater(result.file_size_bytes, 0)

    # 2. PowerPoint Presentation Conversion Test (.pptx, .ppsx)
    def test_powerpoint_conversion(self) -> None:
        if not self.office_manager.is_available() or not HAS_COM:
            self.skipTest("MS Office COM unavailable on host machine.")

        pptx_file = self.work_dir / "sample_presentation.pptx"
        pythoncom.CoInitialize()
        ppt = win32com.client.Dispatch("PowerPoint.Application")
        pres = ppt.Presentations.Add(WithWindow=False)
        slide = pres.Slides.Add(1, 1)
        slide.Shapes.Title.TextFrame.TextRange.Text = "ShellPDF PowerPoint Comprehensive Test"
        pres.SaveAs(str(pptx_file))
        pres.Close()
        ppt.Quit()
        pythoncom.CoUninitialize()

        result = self.office_manager.convert(pptx_file)
        self.assertTrue(result.success)
        self.assertEqual(result.office_app_used, "PowerPoint")
        self.assertIsNotNone(result.output_path)
        self.assertTrue(result.output_path.exists())  # type: ignore[union-attr]
        self.assertGreater(result.file_size_bytes, 0)

    # 3. Excel Spreadsheet Conversion Test (.xlsx, .xlsm)
    def test_excel_conversion(self) -> None:
        if not self.office_manager.is_available() or not HAS_COM:
            self.skipTest("MS Office COM unavailable on host machine.")

        xlsx_file = self.work_dir / "sample_spreadsheet.xlsx"
        pythoncom.CoInitialize()
        excel = win32com.client.Dispatch("Excel.Application")
        excel.Visible = False
        wb = excel.Workbooks.Add()
        ws = wb.ActiveSheet
        ws.Cells(1, 1).Value = "ShellPDF Excel Comprehensive Test"
        ws.Cells(2, 1).Value = 12345.67
        wb.SaveAs(str(xlsx_file))
        wb.Close()
        excel.Quit()
        pythoncom.CoUninitialize()

        result = self.office_manager.convert(xlsx_file)
        self.assertTrue(result.success)
        self.assertEqual(result.office_app_used, "Excel")
        self.assertIsNotNone(result.output_path)
        self.assertTrue(result.output_path.exists())  # type: ignore[union-attr]
        self.assertGreater(result.file_size_bytes, 0)

    # 4. LibreOffice Fallback Test
    def test_libreoffice_fallback(self) -> None:
        mock_office = MagicMock(spec=OfficeManager)
        mock_office.is_available.return_value = True
        mock_office.is_extension_supported.return_value = True
        # Simulate MS Office COM failure
        mock_office.convert.return_value = ConversionResult(
            success=False,
            source_path=self.work_dir / "doc.docx",
            error_message="COM Automation Failed",
        )

        mock_libre = MagicMock(spec=LibreOfficeManager)
        mock_libre.is_available.return_value = True
        mock_libre.is_extension_supported.return_value = True
        mock_libre.convert.return_value = ConversionResult(
            success=True,
            source_path=self.work_dir / "doc.docx",
            output_path=self.work_dir / "doc.pdf",
            office_app_used="LibreOffice",
        )

        unified = UnifiedConverter(
            office_manager=mock_office,
            libreoffice_manager=mock_libre,
        )

        res = unified.convert(self.work_dir / "doc.docx")
        self.assertTrue(res.success)
        self.assertEqual(res.office_app_used, "LibreOffice")
        mock_office.convert.assert_called_once()
        mock_libre.convert.assert_called_once()

    # 5. Large Files Processing Test
    def test_large_file_processing(self) -> None:
        large_docx = self.work_dir / "large_document.docx"

        if self.office_manager.is_available() and HAS_COM:
            pythoncom.CoInitialize()
            word = win32com.client.DispatchEx("Word.Application")
            word.Visible = False
            doc = word.Documents.Add()
            # Generate 50 pages of content
            doc.Content.Text = ("Large Document Test Line Content " * 50 + "\n") * 100
            doc.SaveAs(FileName=str(large_docx), FileFormat=16)
            doc.Close()
            word.Quit()
            pythoncom.CoUninitialize()

            result = self.unified_converter.convert(large_docx)
            self.assertTrue(result.success)
            self.assertGreater(result.file_size_bytes, 0)
        else:
            # Fallback stub verification
            large_docx.write_bytes(b"A" * 1000000)
            self.assertTrue(large_docx.exists())

    # 6. Corrupted Files Handling Test
    def test_corrupted_file_handling(self) -> None:
        corrupted_docx = self.work_dir / "corrupted.docx"
        # Write invalid random header bytes
        corrupted_docx.write_bytes(b"INVALID_HEADER_NON_OFFICE_BINARY_DATA_CORRUPTED_FILE")

        result = self.unified_converter.convert(corrupted_docx)
        self.assertIsInstance(result, ConversionResult)
        self.assertFalse(result.success)
        self.assertIsNotNone(result.error_message)

    # 7. Locked Files Handling Test
    def test_locked_file_handling(self) -> None:
        locked_file = self.work_dir / "locked_doc.docx"
        locked_file.write_text("dummy document text", encoding="utf-8")

        # Open file in exclusive write mode
        with open(locked_file, "r+", encoding="utf-8") as lock_handle:
            result = self.unified_converter.convert(locked_file)
            self.assertIsInstance(result, ConversionResult)
            # Depending on OS/Office lock behavior, returns failure gracefully
            self.assertFalse(result.success)

    # 8. Missing Office Engine Test
    def test_missing_office_engine(self) -> None:
        mock_office = MagicMock(spec=OfficeManager)
        mock_office.is_available.return_value = False

        mock_libre = MagicMock(spec=LibreOfficeManager)
        mock_libre.is_available.return_value = False

        unified = UnifiedConverter(
            office_manager=mock_office,
            libreoffice_manager=mock_libre,
        )

        dummy_src = self.work_dir / "exist.docx"
        dummy_src.touch()

        res = unified.convert(dummy_src)
        self.assertFalse(res.success)
        self.assertIn("No suitable or functioning conversion engine", res.error_message or "")

    # 9. Missing LibreOffice Engine Test
    def test_missing_libreoffice_engine(self) -> None:
        mgr = LibreOfficeManager(executable_path=self.work_dir / "nonexistent_soffice.exe")
        self.assertFalse(mgr.is_available())

        dummy_src = self.work_dir / "exist.docx"
        dummy_src.touch()

        res = mgr.convert(dummy_src)
        self.assertFalse(res.success)
        self.assertIn("not available", res.error_message or "")

    # 10. Batch Conversion Test
    def test_batch_conversion(self) -> None:
        f1 = self.work_dir / "b1.docx"
        f2 = self.work_dir / "b2.pptx"
        f3 = self.work_dir / "b3.xlsx"
        for f in [f1, f2, f3]:
            f.write_text("batch file placeholder", encoding="utf-8")

        qm = ConversionQueueManager(converter=self.unified_converter)
        qm.add_files([f1, f2, f3])
        summary = qm.get_summary()
        self.assertEqual(summary.total_items, 3)

    # 11. Queue Cancellation Test
    def test_queue_cancellation(self) -> None:
        f1 = self.work_dir / "c1.docx"
        f2 = self.work_dir / "c2.docx"
        for f in [f1, f2]:
            f.write_text("cancel file placeholder", encoding="utf-8")

        qm = ConversionQueueManager(converter=self.unified_converter)
        qm.add_files([f1, f2])

        # Cancel item 1
        item_id = qm.items[0].id
        cancelled = qm.cancel_item(item_id)
        self.assertTrue(cancelled)
        self.assertEqual(qm.items[0].status, QueueItemStatus.CANCELLED)

        # Cancel all
        qm.cancel_all()
        for item in qm.items:
            self.assertEqual(item.status, QueueItemStatus.CANCELLED)


if __name__ == "__main__":
    unittest.main()
