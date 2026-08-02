# Changelog

All notable changes to the ShellPDF project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-08-02

### Added
- Windows Explorer right-click context menu integration for batch document conversion.
- Batch Office document conversion for Word (.doc, .docx, .docm), PowerPoint (.ppt, .pptx, .pps, .ppsx), and Excel (.xls, .xlsx, .xlsm).
- Microsoft Word COM conversion engine supporting document PDF exports.
- Microsoft PowerPoint COM conversion engine with thread-safe serialized processing.
- Microsoft Excel COM conversion engine with sheet export formatting.
- Headless LibreOffice CLI fallback engine when Microsoft Office is unavailable.
- Drag and drop file support directly from Windows Explorer into the queue.
- Command line interface for single-file, batch, wildcard, and headless conversions.
- Dark mode theme interface.
- Light mode theme interface with semantic color token support.
- Single-instance IPC architecture using Win32 Named Mutex and socket payload forwarding.
- Inno Setup 6 installer package generator.
- Portable release ZIP archive build pipeline.
- Rotating file and console logging system.
- User preferences settings modal for theme, thread limit, and file overwrite options.
