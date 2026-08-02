"""Unit tests for office.unified_converter module."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

from libreoffice.libreoffice_manager import LibreOfficeManager
from office.base import ConversionResult
from office.office_manager import OfficeManager
from office.unified_converter import UnifiedConverter


class TestUnifiedConverter(unittest.TestCase):
    """Test suite for UnifiedConverter auto-selection and fallback mechanism."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_auto_select_ms_office_primary(self) -> None:
        mock_office = MagicMock(spec=OfficeManager)
        mock_office.is_available.return_value = True
        mock_office.is_extension_supported.return_value = True
        mock_office.convert.return_value = ConversionResult(
            success=True,
            source_path=Path("doc.docx"),
            output_path=Path("doc.pdf"),
            office_app_used="Word",
        )

        mock_libre = MagicMock(spec=LibreOfficeManager)

        converter = UnifiedConverter(
            office_manager=mock_office,
            libreoffice_manager=mock_libre,
        )

        res = converter.convert("doc.docx")
        self.assertTrue(res.success)
        self.assertEqual(res.office_app_used, "Word")
        mock_office.convert.assert_called_once()
        mock_libre.convert.assert_not_called()

    def test_automatic_fallback_to_libreoffice_when_office_fails(self) -> None:
        mock_office = MagicMock(spec=OfficeManager)
        mock_office.is_available.return_value = True
        mock_office.is_extension_supported.return_value = True
        # Primary fails
        mock_office.convert.return_value = ConversionResult(
            success=False,
            source_path=Path("doc.docx"),
            error_message="COM Automation Crash",
        )

        mock_libre = MagicMock(spec=LibreOfficeManager)
        mock_libre.is_available.return_value = True
        mock_libre.is_extension_supported.return_value = True
        # Fallback succeeds
        mock_libre.convert.return_value = ConversionResult(
            success=True,
            source_path=Path("doc.docx"),
            output_path=Path("doc.pdf"),
            office_app_used="LibreOffice",
        )

        converter = UnifiedConverter(
            office_manager=mock_office,
            libreoffice_manager=mock_libre,
        )

        res = converter.convert("doc.docx")
        self.assertTrue(res.success)
        self.assertEqual(res.office_app_used, "LibreOffice")
        mock_office.convert.assert_called_once()
        mock_libre.convert.assert_called_once()


if __name__ == "__main__":
    unittest.main()
