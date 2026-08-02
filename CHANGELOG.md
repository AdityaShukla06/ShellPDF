# Changelog

All notable changes to the ShellPDF project will be documented in this file.

The format is based on Keep a Changelog, and this project adheres to Semantic Versioning.

## [1.0.0] - 2026-08-02

### Added
* Microsoft Office COM automation engine supporting Word (.doc, .docx, .docm), PowerPoint (.ppt, .pptx, .pps, .ppsx), and Excel (.xls, .xlsx, .xlsm).
* LibreOffice CLI fallback engine supporting headless document conversion.
* Unified engine auto-selector for engine detection and fallback recovery.
* Multithreaded conversion queue with progress metrics and ETA calculations.
* CustomTkinter graphical interface with dark mode theme support.
* Windows Explorer context menu integration for right-click conversion.
* Single-instance IPC handling to forward CLI and Explorer inputs to running instances.
* Settings preferences modal and system diagnostics About dialog.
* Inno Setup installer script and batch registration helpers.
* Test suite containing 50 unit and integration tests.
