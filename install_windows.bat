@echo off
setlocal

echo.
echo ============================================
echo   Label Yasan ALYM Tool Installer
echo   Windows + LibreOffice Calc
echo ============================================
echo.

set "SCRIPT_DIR=%~dp0"
set "TARGET=%APPDATA%\LibreOffice\4\user\Scripts\python"

if not exist "%TARGET%" (
    mkdir "%TARGET%"
    if errorlevel 1 (
        echo [ERROR] Failed to create:
        echo %TARGET%
        pause
        exit /b 1
    )
)

copy /Y "%SCRIPT_DIR%label_yasan_macro.py" "%TARGET%\label_yasan_macro.py" >nul
if errorlevel 1 goto :copyerror

copy /Y "%SCRIPT_DIR%label_template.alym" "%TARGET%\label_template.alym" >nul
if errorlevel 1 goto :copyerror

echo [OK] Installed:
echo   %TARGET%\label_yasan_macro.py
echo   %TARGET%\label_template.alym
echo.
echo Please completely close LibreOffice and restart it.
echo.
echo Then open:
echo   Tools ^> Macros ^> Organize Macros ^> Python
echo.
echo Select:
echo   My Macros
echo     ^> label_yasan_macro.py
echo       ^> create_label_yasan_alym
echo.
echo You can assign this macro to a toolbar button for one-click use.
echo.
pause
exit /b 0

:copyerror
echo.
echo [ERROR] Installation failed.
echo Make sure LibreOffice is closed, then try again.
echo.
pause
exit /b 1
