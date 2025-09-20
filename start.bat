@echo off
echo Activando entorno virtual del Bot Tienda...
call venv\Scripts\activate.bat

echo.
echo ========================================
echo  ENTORNO ACTIVADO - BOT TIENDA
echo ========================================
echo.
echo Comandos disponibles:
echo   python bot_tienda.py    - Ejecutar el bot
echo   python test_server.py   - Probar servidor
echo   deactivate              - Salir del entorno
echo.

REM Mantener la consola abierta con el entorno activado
cmd /k