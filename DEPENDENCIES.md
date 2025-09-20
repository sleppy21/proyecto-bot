# 📚 Documentación de Dependencias y Librerías
## Bot Asistente de Consultas - Fashion Store

---

## 🐍 **Requisitos de Python**
- **Versión mínima**: Python 3.11.0
- **Versión recomendada**: Python 3.11.9
- **Arquitectura**: 64-bit (recomendado)

---

## 📦 **Dependencias Principales**

### 🌐 **Framework Web**
```
flask==3.0.0
```
**Propósito**: Framework web ligero para crear el servidor HTTP  
**Uso en el proyecto**: 
- Servidor principal (`bot_tienda.py`)
- Endpoints `/ask`, `/health`, `/rebuild`
- Servir archivos estáticos (CSS, JS, PWA)
- Templates HTML con Jinja2

```
werkzeug==3.0.1
```
**Propósito**: WSGI toolkit, dependencia core de Flask  
**Uso en el proyecto**: 
- Manejo de requests HTTP
- Debugging y desarrollo local
- Utilidades de servidor web

---

### 🤖 **Inteligencia Artificial y Machine Learning**

```
torch==2.1.0
```
**Propósito**: Framework de deep learning de PyTorch  
**Uso en el proyecto**:
- Motor base para modelos de transformers
- Procesamiento de tensores y operaciones matemáticas
- Backends para modelos de Hugging Face
- **Tamaño**: ~200MB de descarga

```
transformers==4.35.0
```
**Propósito**: Librería de Hugging Face para modelos pre-entrenados  
**Uso en el proyecto**:
- Modelo `google/flan-t5-small` para generación de texto
- Pipeline de text-to-text generation
- Tokenización y procesamiento de lenguaje natural
- **Modelos utilizados**: 
  - `google/flan-t5-small` (~300MB)

```
sentence-transformers==2.2.2
```
**Propósito**: Embeddings semánticos y búsqueda vectorial  
**Uso en el proyecto**:
- Modelo `all-MiniLM-L6-v2` para generar vectores semánticos
- Búsqueda de similitud coseno
- Procesamiento de consultas para matching inteligente
- **Modelos utilizados**:
  - `all-MiniLM-L6-v2` (~90MB)

```
numpy==1.24.3
```
**Propósito**: Computación numérica y arrays multidimensionales  
**Uso en el proyecto**:
- Operaciones con vectores de embeddings
- Cálculos de similitud coseno
- Procesamiento matemático de los modelos de IA

```
scikit-learn==1.3.0
```
**Propósito**: Algoritmos de machine learning adicionales  
**Uso en el proyecto**:
- Métricas de similitud adicionales
- Preprocesamiento de datos
- Utilidades para clustering y clasificación

---

### 🔗 **Framework LangChain**

```
langchain==0.0.352
langchain-community==0.0.7
```
**Propósito**: Framework para aplicaciones con LLMs (Large Language Models)  
**Uso en el proyecto**:
- `HuggingFacePipeline` - Integración con modelos locales
- `PromptTemplate` - Plantillas estructuradas para prompts
- `RetrievalQA` - Cadenas de pregunta-respuesta con recuperación
- `LLMChain` - Cadenas básicas de procesamiento
- **Funcionalidades**:
  - RAG (Retrieval Augmented Generation)
  - Gestión de prompts contextuales
  - Integración seamless con Hugging Face

---

### 🔧 **Utilidades y Herramientas**

```
requests==2.31.0
```
**Propósito**: Cliente HTTP para Python  
**Uso en el proyecto**:
- Descarga de modelos desde Hugging Face Hub
- Comunicación con APIs externas (futuras integraciones)
- Verificaciones de salud del sistema

```
tqdm==4.66.1
```
**Propósito**: Barras de progreso para operaciones largas  
**Uso en el proyecto**:
- Progreso durante la descarga de modelos
- Indicadores durante el procesamiento de vectores
- Feedback visual durante inicialización

---

### 🔑 **Dependencias Críticas del Sistema**

```
pydantic==2.5.0
```
**Propósito**: Validación de datos y modelos  
**Uso**: Requerido por LangChain para validación de esquemas

```
sqlalchemy==2.0.25
```
**Propósito**: ORM y abstracción de base de datos  
**Uso**: Backend para ChromaDB y gestión de datos

```
aiohttp==3.9.1
```
**Propósito**: Cliente/servidor HTTP asíncrono  
**Uso**: Comunicaciones async en LangChain

```
tokenizers==0.15.0
huggingface-hub==0.19.4
safetensors==0.4.0
```
**Propósito**: Ecosistema Hugging Face  
**Uso**: 
- Tokenización avanzada
- Descarga y gestión de modelos
- Serialización segura de tensores

---

## 🏗️ **Dependencias del Sistema (Automáticas)**

### **Instaladas automáticamente con las principales:**

```
certifi>=2023.7.22        # Certificados SSL
charset-normalizer>=3.2.0  # Detección de codificación
click>=8.1.7               # CLI utilities (Flask)
filelock>=3.12.2           # Bloqueo de archivos
fsspec>=2023.9.2           # Sistema de archivos abstracto
idna>=3.4                  # Codificación de dominios
itsdangerous>=2.1.2        # Tokens seguros (Flask)
jinja2>=3.1.2              # Motor de templates (Flask)
joblib>=1.3.2              # Paralelización (scikit-learn)
markupsafe>=2.1.3          # Escape de HTML (Jinja2)
packaging>=23.1            # Gestión de versiones
pillow>=10.0.1             # Procesamiento de imágenes
pyyaml>=6.0.1              # Parser YAML
regex>=2023.8.8            # Expresiones regulares avanzadas
scipy>=1.11.3              # Computación científica
typing-extensions>=4.8.0   # Anotaciones de tipos
urllib3>=2.0.4             # Cliente HTTP de bajo nivel
```

---

## 📁 **Estructura de Archivos del Proyecto**

### **Archivos Core**
```
bot_tienda.py           # Servidor Flask principal
prompts.py              # Procesadores de IA (Intent, Context, Vector, Backend)
requirements.txt        # Lista de dependencias actualizada
```

### **Configuración y Datos**
```
data/
├── catalogue.json      # Catálogo de productos, FAQs, políticas
└── context/           # Archivos de contexto JSON (opcional)
    ├── faqs.json
    ├── ofertas.json
    ├── productos.json
    └── tiendas.json
```

### **Frontend**
```
templates/
└── index.html         # Interfaz principal del bot

static/
├── styles.css         # Estilos CSS responsivos
├── main.js           # JavaScript del cliente
├── manifest.json     # Configuración PWA
└── sw.js            # Service Worker PWA
```

### **Base de Datos**
```
chroma_db/             # Base vectorial (generada automáticamente)
└── chroma.sqlite3     # SQLite para ChromaDB
```

---

## ⚙️ **Modelos de IA Utilizados**

### **1. Modelo de Generación de Texto**
- **Nombre**: `google/flan-t5-small`
- **Tipo**: Text-to-Text Transfer Transformer
- **Tamaño**: ~300MB
- **Propósito**: Generar respuestas contextuales
- **Características**:
  - Multilingüe (español incluido)
  - Optimizado para instrucciones
  - Eficiente en CPU
  - Integrado via LangChain HuggingFacePipeline

### **2. Modelo de Embeddings**
- **Nombre**: `all-MiniLM-L6-v2`
- **Tipo**: Sentence Transformer
- **Tamaño**: ~90MB
- **Propósito**: Búsqueda semántica vectorial
- **Características**:
  - Multilingüe (104 idiomas)
  - Rápido y eficiente
  - Embeddings de 384 dimensiones
  - Búsqueda por similitud coseno

---

## 💾 **Requisitos de Hardware**

### **Mínimos**
- **RAM**: 4GB disponibles
- **Almacenamiento**: 2GB libres
- **CPU**: Procesador dual-core
- **Internet**: Para descarga inicial de modelos

### **Recomendados**
- **RAM**: 8GB+ disponibles
- **Almacenamiento**: 5GB libres
- **CPU**: Procesador quad-core
- **GPU**: Opcional (CUDA compatible para aceleración)

---

## 🚀 **Proceso de Inicialización**

### **Primera Ejecución**
1. **Descarga automática de modelos** (~400MB total)
2. **Inicialización de LangChain** con HuggingFacePipeline
3. **Carga de embeddings** con SentenceTransformers
4. **Vectorización del catálogo** (19 elementos)
5. **Construcción de cadenas QA** con RetrievalQA
6. **Inicio del servidor Flask**

**Tiempo estimado**: 2-3 minutos primera vez, 30-60 segundos posteriores

---

## 🔍 **Análisis de Dependencias**

### **Por Funcionalidad:**

#### **IA y NLP (75% del proyecto)**
- `torch` - Motor de deep learning
- `transformers` - Modelos pre-entrenados
- `sentence-transformers` - Embeddings semánticos
- `langchain` - Framework para LLMs
- `numpy` - Computación numérica
- `scikit-learn` - ML adicional

#### **Web y Servidor (15%)**
- `flask` - Framework web
- `werkzeug` - WSGI toolkit

#### **Utilidades y Sistema (10%)**
- `requests` - Cliente HTTP
- `tqdm` - Barras de progreso
- `pydantic` - Validación de datos
- `sqlalchemy` - ORM

### **Por Tamaño de Instalación:**
1. **torch**: ~200MB
2. **transformers + langchain**: ~150MB
3. **sentence-transformers**: ~50MB
4. **scikit-learn**: ~30MB
5. **numpy + scipy**: ~40MB
6. **Otras librerías**: ~80MB

**Total aproximado**: ~550MB

---

## 🛠️ **Comandos de Instalación**

### **Instalación Completa**
```bash
# Crear entorno virtual
python -m venv venv

# Activar (Windows)
venv\Scripts\activate

# Activar (macOS/Linux)
source venv/bin/activate

# Instalar todas las dependencias
pip install -r requirements.txt
```

### **Instalación Manual (Si hay problemas)**
```bash
# Core web
pip install flask==3.0.0 werkzeug==3.0.1

# IA y ML Core
pip install torch==2.1.0 --index-url https://download.pytorch.org/whl/cpu
pip install transformers==4.35.0
pip install sentence-transformers==2.2.2
pip install numpy==1.24.3
pip install scikit-learn==1.3.0

# LangChain Framework
pip install langchain==0.0.352
pip install langchain-community==0.0.7

# Dependencias críticas
pip install pydantic==2.5.0
pip install sqlalchemy==2.0.25
pip install aiohttp==3.9.1

# Utilidades
pip install requests==2.31.0 tqdm==4.66.1
```

---

## 📊 **Monitoreo de Dependencias**

### **Verificar Instalación**
```bash
# Listar paquetes instalados
pip list

# Verificar versiones específicas
pip show flask transformers torch sentence-transformers langchain

# Verificar compatibilidad
pip check
```

### **Verificar Funcionamiento de LangChain**
```python
# Test rápido en Python
from langchain.llms import HuggingFacePipeline
from transformers import pipeline

# Si no da error, LangChain está correctamente instalado
print("✅ LangChain instalado correctamente")
```

---

## ⚠️ **Notas Importantes**

### **Compatibilidad**
- **Python 3.11+** es obligatorio
- **LangChain 0.0.352** compatible con transformers 4.35.0
- **PyTorch CPU** optimizado para desarrollo local
- **SentenceTransformers 2.2.2** estable y probado

### **Seguridad**
- Todas las versiones especificadas han sido probadas
- LangChain introduce dependencias adicionales que han sido verificadas
- Sin dependencias conocidas con vulnerabilidades
- Entorno virtual recomendado para aislamiento

### **Rendimiento**
- Modelos optimizados para CPU
- LangChain permite caché automático de respuestas
- Cache implementado para respuestas frecuentes
- Vectores pre-calculados al inicio

---

## 🔄 **Actualizaciones Futuras**

### **Dependencias que se pueden actualizar:**
- `requests` - Cliente HTTP (actualizaciones de seguridad)
- `tqdm` - Barras de progreso (mejoras visuales)
- `flask` - Framework web (nuevas características)

### **Dependencias críticas (NO actualizar sin testing):**
- `torch` - Cambios pueden afectar compatibilidad
- `transformers` - Nuevas versiones pueden cambiar APIs
- `langchain` - Framework en evolución constante
- `sentence-transformers` - Modelos pueden cambiar

### **Consideraciones Especiales para LangChain:**
- LangChain evoluciona rápidamente (releases frecuentes)
- Verificar compatibilidad antes de actualizar
- Las cadenas (chains) pueden cambiar entre versiones
- Mantener documentación de APIs utilizadas

---

**Documentación actualizada**: Septiembre 2025  
**Versión del proyecto**: 2.0  
**Python soportado**: 3.11+  
**LangChain compatible**: 0.0.352+