@echo off
echo Registering ShellPDF Context Menu...
reg import "register_context_menu.reg"
if %errorlevel% equ 0 (
    echo Successfully registered ShellPDF context menu!
) else (
    echo Failed to register context menu.
)
pause
