# Bot Assistant 🛍️

Bot conversacional inteligente para tienda de ropa (Por el momento), desarrollado con Flask y tecnologías de procesamiento de lenguaje natural.

## 🌟 Características

- **Interfaz de Chat Moderna**
  - Diseño responsive y amigable
  - Modo oscuro/claro
  - Animaciones suaves
  - Carrusel de sugerencias rápidas

- **Capacidades del Bot**
  - Consulta de productos y precios
  - Verificación de stock y tallas
  - Información sobre ofertas actuales
  - Políticas de devolución
  - Ubicación y horarios de tiendas
  - Métodos de pago
  - Conversación natural y contextual

- **Tecnologías de IA**
  - Embeddings para búsqueda semántica
  - Manejo de contexto conversacional
  - Respuestas naturales y personalizadas
  - Sistema de caché para respuestas rápidas

## 🛠️ Tecnologías Utilizadas

- **Backend**
  - Python 3.8+
  - Flask
  - LangChain
  - Sentence Transformers
  - ChromaDB

- **Frontend**
  - HTML5 + CSS3
  - JavaScript (Vanilla)
  - Font Awesome
  - Google Fonts

## 📦 Instalación

1. **Clonar el repositorio**
   ```bash
   git clone [tu-repositorio]
   cd [tu-carpeta]
   ```

2. **Crear y activar entorno virtual**
   ```bash
   python -m venv venv
   # En Windows:
   .\\venv\\Scripts\\activate
   # En Linux/Mac:
   source venv/bin/activate
   ```

3. **Instalar dependencias**
   ```bash
   pip install -r requirements.txt
   ```

4. **Ejecutar el servidor**
   ```bash
   python bot_tienda.py
   ```

## 🗂️ Estructura del Proyecto

```
IA - cuchau/
├── bot_tienda.py          # Servidor principal Flask
├── prompts.py            # Sistema de prompts y contexto
├── requirements.txt      # Dependencias del proyecto
├── static/
│   ├── main.js          # Lógica del frontend
│   └── styles.css       # Estilos CSS
├── templates/
│   └── index.html       # Plantilla principal
└── data/
    └── context/         # Archivos JSON de contexto
        ├── productos.json
        ├── ofertas.json
        ├── tiendas.json
        └── faqs.json
```

## 💡 Uso

1. Accede a `http://localhost:5000` en tu navegador
2. El bot te saludará y mostrará las opciones disponibles
3. Puedes preguntar sobre:
   - Productos específicos
   - Ofertas actuales
   - Disponibilidad de tallas
   - Ubicación de tiendas
   - Políticas de devolución
   - Y más...

## 🎯 Funcionalidades Destacadas

- **Búsqueda Semántica**: Encuentra información relevante incluso cuando las preguntas no son exactas
- **Contexto Conversacional**: Mantiene el contexto de la conversación para respuestas más naturales
- **Carrusel de Sugerencias**: Facilita la navegación y descubrimiento de funcionalidades
- **Sistema de Caché**: Mejora el tiempo de respuesta para preguntas frecuentes
- **Diseño Responsivo**: Funciona perfectamente en dispositivos móviles y de escritorio

## 🤝 Contribuciones

Las contribuciones son bienvenidas. Por favor, abre un issue primero para discutir los cambios que te gustaría hacer.

## 📄 Licencia

Este proyecto está bajo la Licencia MIT - ver el archivo [LICENSE.md](LICENSE.md) para más detalles.

## ✨ Personalización

El bot puede personalizarse fácilmente modificando los archivos JSON en la carpeta `data/context/`. Puedes:

- Agregar nuevos productos
- Actualizar ofertas
- Modificar políticas
- Añadir nuevas FAQs
- Personalizar respuestas conversacionales

## 🔮 Próximas Mejoras

- [ ] Integración con sistemas de pago
- [ ] Historial de conversaciones
- [ ] Más idiomas
- [ ] Sistema de notificaciones
- [ ] Panel de administración
