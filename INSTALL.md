# 🚀 Guía de Instalación - Bot Asistente Fashion Store

## ⚡ Instalación Rápida (5 minutos)

### 1. Verificar Python
```bash
python --version
```
**Resultado esperado**: `Python 3.11.x` o superior

### 2. Descargar e Instalar
```bash
# Clonar repositorio
git clone https://github.com/sleppy21/proyecto-bot.git
cd Bot-Asistente-de-Consultas

# Crear entorno virtual
python -m venv venv

# Activar entorno virtual (Windows)
venv\Scripts\activate

# Activar entorno virtual (macOS/Linux)
source venv/bin/activate

# Actualizar pip
python -m pip install --upgrade pip

# Instalar dependencias
pip install -r requirements.txt

# Ejecutar
python bot_tienda.py
```

### 3. Abrir en el Navegador
- http://localhost:5000

¡Listo! 🎉

---

## 📋 Lista de Verificación de Instalación

### Antes de Empezar
- [ ] Python 3.11+ instalado
- [ ] 4GB+ RAM disponible
- [ ] 2GB espacio en disco
- [ ] Conexión a internet (para descargar modelos)

### Durante la Instalación
- [ ] Entorno virtual creado exitosamente
- [ ] Entorno virtual activado (debe aparecer `(venv)`)
- [ ] Pip actualizado a la última versión
- [ ] Todas las dependencias instaladas sin errores

### Después de la Instalación
- [ ] Servidor inicia sin errores
- [ ] Página web carga en localhost:5000
- [ ] Bot responde a "hola"
- [ ] Comando "Ver ofertas del día" funciona

---

## 🐛 Errores Comunes y Soluciones

### ❌ "python no se reconoce como comando"
**Solución**:
1. Descargar Python desde https://python.org
2. Durante instalación, marcar "Add Python to PATH"
3. Reiniciar terminal

### ❌ "No module named 'flask'"
**Solución**:
```bash
# Verificar que venv está activado
# Debe aparecer (venv) al inicio de la línea
venv\Scripts\activate

# Reinstalar dependencias
pip install -r requirements.txt
```

### ❌ "torch installation failed"
**Solución**:
```bash
# Instalar torch específicamente
pip install torch==2.1.0 --index-url https://download.pytorch.org/whl/cpu
```

### ❌ "Address already in use (Puerto 5000 ocupado)"
**Solución Windows**:
```bash
netstat -ano | findstr :5000
taskkill /PID <NUMERO_PID> /F
```

**Solución macOS/Linux**:
```bash
lsof -ti:5000 | xargs kill -9
```

### ❌ "Memory Error / Out of Memory"
**Solución**:
1. Cerrar otras aplicaciones
2. Reiniciar el sistema
3. Verificar tener mínimo 4GB RAM

---

## 🔧 Instalación Detallada por Sistema Operativo

### Windows 10/11

#### Paso 1: Instalar Python
1. Ir a https://python.org/downloads/
2. Descargar Python 3.11.x
3. **IMPORTANTE**: Marcar "Add Python to PATH"
4. Instalar con configuración por defecto

#### Paso 2: Verificar Instalación
```cmd
python --version
pip --version
```

#### Paso 3: Instalar Proyecto
```cmd
git clone https://github.com/sleppy21/proyecto-bot.git
cd Bot-Asistente-de-Consultas
python -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python bot_tienda.py
```

### macOS

#### Paso 1: Instalar Python (usando Homebrew)
```bash
# Instalar Homebrew si no lo tienes
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Instalar Python
brew install python@3.11
```

#### Paso 2: Instalar Proyecto
```bash
git clone https://github.com/sleppy21/proyecto-bot.git
cd Bot-Asistente-de-Consultas
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python bot_tienda.py
```

### Linux (Ubuntu/Debian)

#### Paso 1: Instalar Python
```bash
sudo apt update
sudo apt install python3.11 python3.11-venv python3-pip git
```

#### Paso 2: Instalar Proyecto
```bash
git clone https://github.com/sleppy21/proyecto-bot.git
cd Bot-Asistente-de-Consultas
python3.11 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python bot_tienda.py
```

---

## 📊 Proceso de Primera Ejecución

### Lo que verás durante el primer inicio:

1. **Inicialización de modelos** (1-2 minutos):
   ```
   [INFO] Inicializando modelo (puede demorar la primera vez, descargando pesos)...
   [INFO] Load pretrained SentenceTransformer: all-MiniLM-L6-v2
   ```

2. **Carga de vectores** (30 segundos):
   ```
   Batches: 100%|████████| 1/1 [00:00<00:00, 85.86it/s]
   Vectores inicializados: 19 elementos
   ```

3. **Servidor listo**:
   ```
   [INFO] Servidor disponible en http://0.0.0.0:5000
   * Running on http://127.0.0.1:5000
   ```

### Estimación de Tiempos:
- **Primera instalación**: 5-10 minutos
- **Primer inicio**: 2-3 minutos
- **Inicios posteriores**: 30-60 segundos

---

## ✅ Verificación Post-Instalación

### Test 1: Verificar Servidor
```bash
curl http://localhost:5000/health
# Debería devolver: {"status": "ok", "model_loaded": true}
```

### Test 2: Probar Bot
1. Abrir http://localhost:5000
2. Escribir: `hola`
3. El bot debe responder con un saludo

### Test 3: Probar Funcionalidades
```
- "Ver ofertas del día" → Debe mostrar 2 ofertas
- "¿Cuánto cuesta la camiseta premium?" → Precio S/39.90
- "¿Dónde están ubicados?" → Dirección de la tienda
```

---

## 🎯 Próximos Pasos

Una vez instalado exitosamente:

1. **Personalizar**: Edita `data/catalogue.json` con tus productos
2. **Customizar**: Modifica `static/styles.css` para tu marca
3. **Expandir**: Agrega más intenciones en `prompts.py`
4. **Integrar**: Conecta con tu sistema de inventario

---

## 📞 Soporte de Instalación

Si sigues teniendo problemas después de seguir esta guía:

1. Verifica que cumples todos los requisitos del sistema
2. Revisa la sección de errores comunes
3. Consulta los logs del servidor para errores específicos
4. Asegúrate de que el entorno virtual esté activado

**¡El 95% de problemas de instalación se resuelven siguiendo exactamente esta guía!** ✨