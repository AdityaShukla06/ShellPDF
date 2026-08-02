@echo off
echo Registering ShellPDF Context Menu...
set "EXE_PATH=%~dp0ShellPDF.exe"
if not exist "%EXE_PATH%" set "EXE_PATH=%~dp0..\ShellPDF.exe"
if not exist "%EXE_PATH%" set "EXE_PATH=%~dp0..\dist\ShellPDF\ShellPDF.exe"

if exist "%EXE_PATH%" (
    "%EXE_PATH%" --register-context-menu
) else (
    python "%~dp0..\main.py" --register-context-menu
)

if %errorlevel% equ 0 (
    echo Successfully registered ShellPDF context menu!
) else (
    echo Failed to register context menu.
)
pause
