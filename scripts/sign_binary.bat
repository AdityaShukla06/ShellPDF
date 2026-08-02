@echo off
rem ShellPDF Windows Code Signing Scaffolding
rem Usage: scripts\sign_binary.bat [PathToCertificate.pfx] [Password]

set CERT_FILE=%~1
set CERT_PASS=%~2

if "%CERT_FILE%"=="" (
    echo Error: Certificate PFX file path is required.
    echo Usage: scripts\sign_binary.bat [PathToCertificate.pfx] [Password]
    exit /b 1
)

echo Signing ShellPDF binary payload using SignTool...

signtool sign /f "%CERT_FILE%" /p "%CERT_PASS%" /tr http://timestamp.digicert.com /td sha256 /fd sha256 dist\ShellPDF\ShellPDF.exe
if %errorlevel% equ 0 (
    echo Successfully signed dist\ShellPDF\ShellPDF.exe
) else (
    echo Failed to sign dist\ShellPDF\ShellPDF.exe
)

if exist output\ShellPDF-Setup-v1.0.0.exe (
    signtool sign /f "%CERT_FILE%" /p "%CERT_PASS%" /tr http://timestamp.digicert.com /td sha256 /fd sha256 output\ShellPDF-Setup-v1.0.0.exe
    echo Successfully signed output\ShellPDF-Setup-v1.0.0.exe
)
