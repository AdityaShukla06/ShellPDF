"""Windows Explorer Shell context menu registry integration manager."""

from __future__ import annotations

import sys
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Final, Optional, Union

from core.constants import AppConstants
from core.exceptions import RegistryError
from core.logger import get_logger
from core.utils import PathUtils, SystemUtils, WindowsUtils

logger = get_logger(__name__)

try:
    import winreg
    HAS_WINREG = True
except ImportError:
    winreg = None  # type: ignore[assignment]
    HAS_WINREG = False


class IRegistryManager(ABC):
    """Abstract contract for Windows Registry shell handlers."""

    @abstractmethod
    def register_context_menu(self, executable_path: Optional[Union[str, Path]] = None) -> bool:
        """Register 'Convert to PDF' shell context menu entry."""
        pass

    @abstractmethod
    def unregister_context_menu(self) -> bool:
        """Unregister shell context menu entry."""
        pass

    @abstractmethod
    def is_context_menu_registered(self) -> bool:
        """Check if context menu entry currently exists in registry."""
        pass


class WindowsRegistryManager(IRegistryManager):
    """Manages Windows Explorer shell context menu integration for single and batch files."""

    CONTEXT_MENU_KEY_NAME: Final[str] = "ShellPDF.ConvertToPDF"
    MENU_TEXT: Final[str] = "Convert to PDF with ShellPDF"

    SUPPORTED_EXTENSIONS: Final[tuple[str, ...]] = (
        AppConstants.WORD_EXTENSIONS
        + AppConstants.EXCEL_EXTENSIONS
        + AppConstants.POWERPOINT_EXTENSIONS
        + AppConstants.LIBREOFFICE_EXTENSIONS
        + (".docm", ".xlsm", ".pps", ".ppsx")
    )

    def __init__(self, executable_path: Optional[Union[str, Path]] = None) -> None:
        self.executable_path: Optional[Path] = (
            PathUtils.sanitize_path(executable_path) if executable_path else None
        )

    def _resolve_executable(self, explicit_path: Optional[Union[str, Path]] = None) -> Path:
        if explicit_path:
            return PathUtils.sanitize_path(explicit_path)
        if self.executable_path:
            return self.executable_path

        # If frozen PyInstaller binary
        if getattr(sys, "frozen", False):
            return Path(sys.executable).resolve()

        # Default to sys.executable + main.py wrapper
        return Path(sys.executable).resolve()

    def register_context_menu(self, executable_path: Optional[Union[str, Path]] = None) -> bool:
        """Register context menu entries in Windows Registry (HKCU)."""
        if not SystemUtils.is_windows() or not HAS_WINREG:
            logger.warning("Registry context menu registration is only supported on Windows OS.")
            return False

        target_exe = self._resolve_executable(executable_path)
        main_py = AppConstants.BASE_DIR / "main.py"

        # Build command string
        command_str: str
        if getattr(sys, "frozen", False):
            command_str = f'"{target_exe}" "%1"'
        else:
            command_str = f'"{target_exe}" "{main_py}" "%1"'

        logger.info(f"Registering context menu for ShellPDF using command: {command_str}")

        try:
            # 1. Register under SystemFileAssociations for each supported extension
            for ext in self.SUPPORTED_EXTENSIONS:
                key_path = f"Software\\Classes\\SystemFileAssociations\\{ext}\\Shell\\{self.CONTEXT_MENU_KEY_NAME}"
                with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
                    winreg.SetValueEx(key, "", 0, winreg.REG_SZ, self.MENU_TEXT)
                    winreg.SetValueEx(key, "Icon", 0, winreg.REG_SZ, str(target_exe))

                cmd_key_path = f"{key_path}\\command"
                with winreg.CreateKey(winreg.HKEY_CURRENT_USER, cmd_key_path) as cmd_key:
                    winreg.SetValueEx(cmd_key, "", 0, winreg.REG_SZ, command_str)

            # 2. Register under All Files (*) for mixed file selections
            star_key_path = f"Software\\Classes\\*\\shell\\{self.CONTEXT_MENU_KEY_NAME}"
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, star_key_path) as star_key:
                winreg.SetValueEx(star_key, "", 0, winreg.REG_SZ, self.MENU_TEXT)
                winreg.SetValueEx(star_key, "Icon", 0, winreg.REG_SZ, str(target_exe))

            star_cmd_path = f"{star_key_path}\\command"
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, star_cmd_path) as star_cmd_key:
                winreg.SetValueEx(star_cmd_key, "", 0, winreg.REG_SZ, command_str)

            logger.info("Successfully registered Windows Explorer context menu for all Office formats.")
            return True

        except Exception as exc:
            msg = f"Failed to register Windows Registry context menu: {exc}"
            logger.error(msg, exc_info=True)
            raise RegistryError(msg) from exc

    def unregister_context_menu(self) -> bool:
        """Unregister context menu entries from Windows Registry."""
        if not SystemUtils.is_windows() or not HAS_WINREG:
            return False

        logger.info("Unregistering ShellPDF context menu entries from registry...")
        success = True

        for ext in self.SUPPORTED_EXTENSIONS:
            key_path = f"Software\\Classes\\SystemFileAssociations\\{ext}\\Shell\\{self.CONTEXT_MENU_KEY_NAME}"
            self._delete_registry_tree(winreg.HKEY_CURRENT_USER, key_path)

        star_key_path = f"Software\\Classes\\*\\shell\\{self.CONTEXT_MENU_KEY_NAME}"
        self._delete_registry_tree(winreg.HKEY_CURRENT_USER, star_key_path)

        logger.info("Context menu unregistration completed.")
        return success

    def is_context_menu_registered(self) -> bool:
        """Check if registry key exists for docx extension."""
        if not SystemUtils.is_windows() or not HAS_WINREG:
            return False

        check_path = f"Software\\Classes\\SystemFileAssociations\\.docx\\Shell\\{self.CONTEXT_MENU_KEY_NAME}"
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, check_path):
                return True
        except OSError:
            return False

    def _delete_registry_tree(self, root_key: int, key_path: str) -> None:
        """Recursively delete a registry key and all subkeys."""
        try:
            with winreg.OpenKey(root_key, key_path, 0, winreg.KEY_ALL_ACCESS) as key:
                while True:
                    try:
                        subkey_name = winreg.EnumKey(key, 0)
                        self._delete_registry_tree(root_key, f"{key_path}\\{subkey_name}")
                    except OSError:
                        break
            winreg.DeleteKey(root_key, key_path)
        except OSError:
            pass

    def generate_reg_scripts(self, output_dir: Union[str, Path]) -> tuple[Path, Path]:
        """Generate register_context_menu.reg and unregister_context_menu.reg files."""
        out_dir = PathUtils.sanitize_path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        target_exe = self._resolve_executable()
        main_py = AppConstants.BASE_DIR / "main.py"

        if getattr(sys, "frozen", False):
            cmd_escaped = str(target_exe).replace("\\", "\\\\") + ' \\"%1\\"'
        else:
            cmd_escaped = str(target_exe).replace("\\", "\\\\") + f' \\"{str(main_py).replace("\\", "\\\\")}\\" \\"%1\\"'

        reg_install_content = ["Windows Registry Editor Version 5.00\n"]
        reg_uninstall_content = ["Windows Registry Editor Version 5.00\n"]

        for ext in self.SUPPORTED_EXTENSIONS:
            key_base = f"HKEY_CURRENT_USER\\Software\\Classes\\SystemFileAssociations\\{ext}\\Shell\\{self.CONTEXT_MENU_KEY_NAME}"
            reg_install_content.append(f'[{key_base}]')
            reg_install_content.append(f'@="{self.MENU_TEXT}"')
            reg_install_content.append(f'[{key_base}\\command]')
            reg_install_content.append(f'@="{cmd_escaped}"\n')

            reg_uninstall_content.append(f'[-{key_base}]\n')

        star_base = f"HKEY_CURRENT_USER\\Software\\Classes\\*\\shell\\{self.CONTEXT_MENU_KEY_NAME}"
        reg_install_content.append(f'[{star_base}]')
        reg_install_content.append(f'@="{self.MENU_TEXT}"')
        reg_install_content.append(f'[{star_base}\\command]')
        reg_install_content.append(f'@="{cmd_escaped}"\n')
        reg_uninstall_content.append(f'[-{star_base}]\n')

        reg_install_path = out_dir / "register_context_menu.reg"
        reg_uninstall_path = out_dir / "unregister_context_menu.reg"

        reg_install_path.write_text("\n".join(reg_install_content), encoding="utf-8")
        reg_uninstall_path.write_text("\n".join(reg_uninstall_content), encoding="utf-8")

        logger.info(f"Generated registry scripts in '{out_dir}'")
        return reg_install_path, reg_uninstall_path

    def generate_bat_scripts(self, output_dir: Union[str, Path]) -> tuple[Path, Path]:
        """Generate register_context_menu.bat and unregister_context_menu.bat files."""
        out_dir = PathUtils.sanitize_path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        self.generate_reg_scripts(out_dir)

        bat_install_content = """@echo off
echo Registering ShellPDF Context Menu...
set "EXE_PATH=%~dp0ShellPDF.exe"
if not exist "%EXE_PATH%" set "EXE_PATH=%~dp0..\\ShellPDF.exe"
if not exist "%EXE_PATH%" set "EXE_PATH=%~dp0..\\dist\\ShellPDF\\ShellPDF.exe"

if exist "%EXE_PATH%" (
    "%EXE_PATH%" --register-context-menu
) else (
    python "%~dp0..\\main.py" --register-context-menu
)

if %errorlevel% equ 0 (
    echo Successfully registered ShellPDF context menu!
) else (
    echo Failed to register context menu.
)
pause
"""

        bat_uninstall_content = """@echo off
echo Unregistering ShellPDF Context Menu...
set "EXE_PATH=%~dp0ShellPDF.exe"
if not exist "%EXE_PATH%" set "EXE_PATH=%~dp0..\\ShellPDF.exe"
if not exist "%EXE_PATH%" set "EXE_PATH=%~dp0..\\dist\\ShellPDF\\ShellPDF.exe"

if exist "%EXE_PATH%" (
    "%EXE_PATH%" --unregister-context-menu
) else (
    python "%~dp0..\\main.py" --unregister-context-menu
)

if %errorlevel% equ 0 (
    echo Successfully unregistered ShellPDF context menu!
) else (
    echo Failed to unregister context menu.
)
pause
"""

        bat_install_path = out_dir / "register_context_menu.bat"
        bat_uninstall_path = out_dir / "unregister_context_menu.bat"

        bat_install_path.write_text(bat_install_content, encoding="utf-8")
        bat_uninstall_path.write_text(bat_uninstall_content, encoding="utf-8")

        logger.info(f"Generated batch scripts in '{out_dir}'")
        return bat_install_path, bat_uninstall_path
