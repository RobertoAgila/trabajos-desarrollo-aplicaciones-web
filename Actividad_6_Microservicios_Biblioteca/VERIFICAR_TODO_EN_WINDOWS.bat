@echo off
chcp 65001 > nul
cd /d "%~dp0"
echo VERIFICACIONES DE ARQUITECTURA - ACTIVIDAD 6
py --version > nul 2>&1
if %errorlevel% equ 0 (
    py tests\verificar.py
    if errorlevel 1 goto error
    py tests\verificar_ejemplos.py
    if errorlevel 1 goto error
) else (
    python tests\verificar.py
    if errorlevel 1 goto error
    python tests\verificar_ejemplos.py
    if errorlevel 1 goto error
)
echo.
echo TODAS LAS PRUEBAS SE COMPLETARON CORRECTAMENTE.
pause
exit /b 0
:error
echo.
echo SE DETECTO UN ERROR. Revise el mensaje de la consola.
pause
exit /b 1
