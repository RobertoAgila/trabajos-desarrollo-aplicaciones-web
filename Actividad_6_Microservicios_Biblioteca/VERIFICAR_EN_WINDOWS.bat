@echo off
chcp 65001 > nul
cd /d "%~dp0"
echo Ejecutando pruebas reales de integracion HTTP...
echo.
py --version >nul 2>&1
if %errorlevel% equ 0 (
    py tests\verificar.py
) else (
    python tests\verificar.py
)
echo.
pause
