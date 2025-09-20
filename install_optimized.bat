@echo off
echo ========================================
echo  INSTALACION OPTIMIZADA - BOT TIENDA
echo ========================================

REM Crear directorio de caché si no existe
if not exist ".pip-cache" mkdir .pip-cache
if not exist ".pip-cache\wheels" mkdir .pip-cache\wheels

echo [1/4] Configurando entorno virtual...
REM Activar venv si existe, sino crearlo
if exist "venv\Scripts\activate.bat" (
    echo   - Activando venv existente...
    call venv\Scripts\activate.bat
) else (
    echo   - Creando nuevo venv...
    python -m venv venv
    call venv\Scripts\activate.bat
)

echo [2/4] Configurando pip para optimizacion...
REM Actualizar pip con configuración optimizada
python -m pip install --upgrade pip --cache-dir .pip-cache

echo [3/4] Instalando dependencias (usando cache local)...
REM Instalar con cache y creación de wheels para futuras instalaciones
python -m pip install -r requirements.txt --cache-dir .pip-cache --find-links .pip-cache\wheels

echo [4/4] Guardando wheels para futuras instalaciones...
REM Crear wheels de todas las dependencias instaladas
python -m pip wheel -r requirements.txt --wheel-dir .pip-cache\wheels --cache-dir .pip-cache --find-links .pip-cache\wheels

echo.
echo ========================================
echo  INSTALACION COMPLETADA!
echo ========================================
echo.
echo Para futuras ejecuciones solo necesitas:
echo   1. Activar venv: venv\Scripts\activate
echo   2. Ejecutar bot: python bot_tienda.py
echo.
echo El cache local evitara descargas innecesarias.
echo.
pause