# ShellPDF v1.0.0 Release Notes

ShellPDF v1.0.0 is the first stable public release of the Windows document to PDF batch converter.

## Release Summary

ShellPDF provides high-performance local document conversion for Microsoft Office and LibreOffice formats. It includes Windows Explorer right-click context menu integration, multithreaded queue processing, single-instance process enforcement, and customizable appearance themes.

## Highlights

* Native Microsoft Office COM automation for Word, PowerPoint, and Excel documents.
* Headless LibreOffice CLI fallback when Microsoft Office is not installed.
* Multithreaded conversion queue with real-time progress metrics and ETA estimation.
* Windows Explorer context menu integration for single, multiple, and folder document selections.
* Single-instance IPC architecture using Win32 Named Mutex to prevent duplicate window creation.
* CustomTkinter dark and light mode interface with system theme synchronization.

## Supported Formats

* **Microsoft Word**: `.doc`, `.docx`, `.docm`
* **Microsoft PowerPoint**: `.ppt`, `.pptx`, `.pps`, `.ppsx`
* **Microsoft Excel**: `.xls`, `.xlsx`, `.xlsm`
* **OpenDocument / Rich Text**: `.odt`, `.ods`, `.odp`, `.rtf`

## Installation

* **Setup Installer**: Download and run `ShellPDF-Setup-v1.0.0.exe` to install the application and context menu.
* **Portable Archive**: Download `ShellPDF-v1.0.0-Portable.zip`, extract to any folder, and run `ShellPDF.exe`.

## Known Limitations

1. **Password-Protected Documents**: Documents requiring an unprompted password will log a conversion error. Remove passwords prior to batch conversion.
2. **Third-Party Macro Dialogs**: If Microsoft Office macro security is set to prompt for unsigned macros, Office may show a modal prompt. Macro execution is disabled during conversion.

## Future Plans

* Support PDF password encryption on exported files.
* Support custom page range selection.
* Add CLI progress output options.
