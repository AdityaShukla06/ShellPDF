"""Unit tests for registry.context_menu and CLI input resolution."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from main import resolve_file_inputs
from registry.context_menu import WindowsRegistryManager


class TestRegistryAndCLI(unittest.TestCase):
    """Test suite for WindowsRegistryManager and CLI file input resolution."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.reg_mgr = WindowsRegistryManager()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_generate_reg_and_bat_scripts(self) -> None:
        out_dir = Path(self.temp_dir.name) / "installer"
        reg_inst, reg_uninst = self.reg_mgr.generate_reg_scripts(out_dir)
        bat_inst, bat_uninst = self.reg_mgr.generate_bat_scripts(out_dir)

        self.assertTrue(reg_inst.exists())
        self.assertTrue(reg_uninst.exists())
        self.assertTrue(bat_inst.exists())
        self.assertTrue(bat_uninst.exists())

        reg_content = reg_inst.read_text(encoding="utf-8")
        self.assertIn("ShellPDF.ConvertToPDF", reg_content)
        self.assertIn("Convert to PDF with ShellPDF", reg_content)

    def test_resolve_file_inputs_single_file(self) -> None:
        f1 = Path(self.temp_dir.name) / "test1.docx"
        f1.touch()

        resolved = resolve_file_inputs([str(f1)])
        self.assertEqual(len(resolved), 1)
        self.assertEqual(resolved[0], f1.resolve())

    def test_resolve_file_inputs_directory(self) -> None:
        d = Path(self.temp_dir.name) / "folder"
        d.mkdir()
        (d / "a.docx").touch()
        (d / "b.pptx").touch()

        resolved = resolve_file_inputs([str(d)])
        self.assertEqual(len(resolved), 2)

    def test_resolve_file_inputs_wildcard(self) -> None:
        f1 = Path(self.temp_dir.name) / "sample1.pptx"
        f1.touch()
        f2 = Path(self.temp_dir.name) / "sample2.pptx"
        f2.touch()

        pattern = str(Path(self.temp_dir.name) / "*.pptx")
        resolved = resolve_file_inputs([pattern])
        self.assertEqual(len(resolved), 2)


if __name__ == "__main__":
    unittest.main()
