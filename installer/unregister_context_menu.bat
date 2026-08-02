@echo off
echo Unregistering ShellPDF Context Menu...
set "EXE_PATH=%~dp0ShellPDF.exe"
if not exist "%EXE_PATH%" set "EXE_PATH=%~dp0..\ShellPDF.exe"
if not exist "%EXE_PATH%" set "EXE_PATH=%~dp0..\dist\ShellPDF\ShellPDF.exe"

if exist "%EXE_PATH%" (
    "%EXE_PATH%" --unregister-context-menu
) else (
    python "%~dp0..\main.py" --unregister-context-menu
)

if %errorlevel% equ 0 (
    echo Successfully unregistered ShellPDF context menu!
) else (
    echo Failed to unregister context menu.
)
pause
