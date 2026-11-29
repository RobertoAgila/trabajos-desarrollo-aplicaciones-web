@echo off
chcp 65001 > nul
cd /d "%~dp0"
echo ================================================
echo  UTM - ACTIVIDAD 6 - BIBLIOTECA MICROSERVICIOS
 echo ================================================
echo.
py --version >nul 2>&1
if %errorlevel% equ 0 (
    py iniciar.py
) else (
    python iniciar.py
)
echo.
echo Si aparece un error, revise que Python este instalado.
pause
