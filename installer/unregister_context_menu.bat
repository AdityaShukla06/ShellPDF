@echo off
echo Unregistering ShellPDF Context Menu...
reg import "unregister_context_menu.reg"
if %errorlevel% equ 0 (
    echo Successfully unregistered ShellPDF context menu!
) else (
    echo Failed to unregister context menu.
)
pause
