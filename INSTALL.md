# ShellPDF Installation and Maintenance Guide

This document provides instructions for installing, running, building, updating, and uninstalling ShellPDF.

---

## Installation Methods

### Method 1: Windows Setup Installer (Recommended)
1. Download `ShellPDF-Setup-v1.0.0.exe` from the Releases page.
2. Run the executable to launch the Inno Setup wizard.
3. Follow the wizard prompts to choose the destination folder.
4. The installer will automatically:
   * Copy application files to `C:\Program Files\ShellPDF` (or per-user AppData).
   * Create Desktop and Start Menu shortcuts.
   * Register the **Convert to PDF with ShellPDF** right-click context menu in Windows Explorer.

### Method 2: Portable Package (No Installation)
1. Download `ShellPDF-v1.0.0-Portable.zip`.
2. Extract the archive to any folder on your machine.
3. Double-click `ShellPDF.exe` to run the application.

---

## Registering the Explorer Context Menu Manually

If using the portable version or source installation:

1. Open PowerShell or Command Prompt in the application directory.
2. Run:
   ```powershell
   ShellPDF.exe --register-context-menu
   ```
   *(Or double-click `installer/register_context_menu.bat`)*.

---

## Building from Source

### Prerequisites
* Windows 10 or Windows 11
* Python 3.13 or newer
* Microsoft Office or LibreOffice

### Step-by-Step Build Instructions

1. Clone the repository:
   ```powershell
   git clone https://github.com/ShellPDF/ShellPDF.git
   cd ShellPDF
   ```

2. Install required Python dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

3. Run the automated build script:
   ```powershell
   python release.py
   ```

4. Generated build artifacts:
   * Standalone binary payload: `dist/ShellPDF/ShellPDF.exe`
   * Portable release ZIP: `output/ShellPDF-v1.0.0-Portable.zip`
   * Inno Setup installer: `output/ShellPDF-Setup-v1.0.0.exe` (if Inno Setup 6 compiler `ISCC.exe` is installed).

---

## Updating ShellPDF

### Installer Update
1. Download the newest installer (`ShellPDF-Setup-vX.Y.Z.exe`).
2. Run the installer over your existing installation. Existing user preferences stored in `%APPDATA%\ShellPDF` will be preserved.

### Portable Update
1. Download the new portable ZIP archive.
2. Replace existing application files in your portable directory.

---

## Uninstalling ShellPDF

### Uninstalling Installer Version
1. Open Windows **Settings** > **Apps** > **Installed apps** (or Control Panel > Programs and Features).
2. Select **ShellPDF** and click **Uninstall**.
3. The uninstaller will:
   * Unregister the Explorer context menu keys.
   * Remove shortcuts and installed files.

### Unregistering Context Menu Manually
Before deleting a portable installation folder:
```powershell
ShellPDF.exe --unregister-context-menu
```
*(Or double-click `installer/unregister_context_menu.bat`)*.
