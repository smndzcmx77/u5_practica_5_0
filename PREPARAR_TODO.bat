@echo off
chcp 65001 >nul
REM ================================================================
REM  Unidad 5 - Preparacion del equipo (Introduccion a la IA Agentica)
REM  Antes de correr este archivo ya debes tener instalados:
REM    Python 3.13, WSL 2 y Docker Desktop (Unidades 3 y 4; manual, paso 1)
REM  Doble clic para correrlo. Tarda de 1 a 3 horas segun tu internet.
REM  Si algo falla, vuelve a correrlo: retoma donde se quedo.
REM ================================================================
setlocal
cd /d "%~dp0"
echo.
echo ================================================================
echo   Unidad 5 - Preparacion del equipo
echo   Carpeta: %CD%
echo ================================================================

echo.
echo [0/4] Revisando el equipo...
powershell -NoProfile -ExecutionPolicy Bypass -File preparacion\0_revisar_equipo.ps1
echo Si hubo puntos en FALTA, cierra esta ventana y resuelvelos con el manual.
pause

echo.
echo [1/4] Entorno de Python y librerias...
powershell -NoProfile -ExecutionPolicy Bypass -File preparacion\1_crear_entorno.ps1 || goto :error
call .venv\Scripts\activate.bat

echo.
echo [2/4] Modelos para OpenVINO GenAI...
python preparacion\2_descargar_modelos.py || goto :error

echo.
echo [3/4] Imagen y modelos de OpenVINO Model Server...
powershell -NoProfile -ExecutionPolicy Bypass -File preparacion\3_preparar_ovms.ps1 || goto :error

echo.
echo [4/4] Verificacion final...
python preparacion\4_verificar.py
echo.
echo Toma una captura de la pantalla anterior y entregala con RESULTADO_PREPARACION.txt
pause
exit /b 0

:error
echo.
echo Un paso fallo. Lee el mensaje de arriba, revisa "Problemas comunes" en el manual
echo y vuelve a correr PREPARAR_TODO.bat: retoma donde se quedo.
pause
exit /b 1
