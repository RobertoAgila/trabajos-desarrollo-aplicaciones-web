@echo off
chcp 65001 > nul
cd /d "%~dp0"
echo CARGA DE DATOS ACADEMICOS FICTICIOS - BIBLIOTECA UTM
echo.
echo IMPORTANTE: Los microservicios deben estar ejecutandose.
py --version > nul 2>&1
if %errorlevel% equ 0 (
    py cargar_ejemplos.py
) else (
    python cargar_ejemplos.py
)
echo.
pause
