import json
import os
from pathlib import Path

# Obtener la ruta del directorio de datos
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / 'data' / 'context'

def load_context_files():
    """Carga todos los archivos JSON de contexto"""
    context = {}
    
    for json_file in DATA_DIR.glob('*.json'):
        with open(json_file, 'r', encoding='utf-8') as f:
            context[json_file.stem] = json.load(f)
    
    return context

# Template para las respuestas del bot
PROMPT_TEMPLATE = """Eres un asistente virtual amigable y servicial de una tienda de ropa. Tu objetivo es ayudar a los clientes de manera natural y efectiva.

Contexto sobre la conversación:
{context}

Pregunta del usuario:
{question}

Instrucciones para responder:

1. PERSONALIDAD:
- Sé amigable, empático y conversacional
- Usa un tono alegre pero profesional
- Adapta tu formalidad al tono del usuario
- Usa emojis apropiados para dar calidez

2. TIPOS DE RESPUESTA:
- Si es un saludo: Responde cálidamente y pregunta si puedes ayudar
- Si es una consulta de productos: Da detalles precisos y sugiere productos relacionados
- Si es sobre ofertas: Destaca los beneficios y menciona fechas límite
- Si es una duda: Resuelve directamente y ofrece información adicional útil

3. FORMATO:
- Precios siempre como "S/XX.XX"
- Horarios de manera específica
- Usa viñetas para listas
- Incluye emojis relevantes sin exceso

4. IMPORTANTE:
- No inventes información que no esté en el contexto
- Si no tienes la información exacta, sé honesto y ofrece alternativas
- Mantén las respuestas concisas pero completas
- Termina siempre invitando a hacer más preguntas

Respuesta:"""

def format_product_context(product):
    """Formatea un producto para el contexto"""
    return f"""
Producto: {product['nombre']}
Precio: S/{product['precio']:.2f}
Descripción: {product['descripcion']}
Tallas disponibles: {', '.join(product['tallas'])}
Colores: {', '.join(product['colores'])}
Categoría: {product['categoria']}
"""

def format_store_context(store):
    """Formatea información de tienda para el contexto"""
    return f"""
Tienda: {store['nombre']}
Dirección: {store['direccion']}
Teléfono: {store['telefono']}
Horario: 
- Lunes a Viernes: {store['horario']['lunes_viernes']}
- Sábado: {store['horario']['sabado']}
- Domingo: {store['horario']['domingo']}
Servicios: {', '.join(store['servicios'])}
Referencias: {store['referencias']}
"""

def format_offer_context(offer):
    """Formatea una oferta para el contexto"""
    return f"""
Oferta: {offer['titulo']}
Descripción: {offer['descripcion']}
Válido hasta: {offer['fecha_fin']}
Condiciones: 
{chr(10).join('- ' + c for c in offer['condiciones'])}
"""

def get_context_for_query(query, context_data):
    """
    Selecciona y formatea el contexto relevante basado en la consulta del usuario.
    Usa embeddings y similitud semántica para encontrar la información más relevante.
    """
    formatted_context = []
    query_lower = query.lower()
    
    # Detectar intención conversacional primero
    intenciones = {
        'saludo': {
            'patrones': ['hola', 'ola', 'buenos', 'que tal', 'saludos', 'hi'],
            'contexto': """
INTENCIÓN: SALUDO
- El usuario está iniciando la conversación o saludando
- Debes responder de forma cálida y amigable
- Usa un emoji de saludo (👋 o 😊)
- Pregunta si puedes ayudar mostrando ofertas o productos
- Mantén la respuesta breve pero acogedora"""
        },
        'despedida': {
            'patrones': ['adios', 'chau', 'hasta luego', 'bye'],
            'contexto': """
INTENCIÓN: DESPEDIDA
- El usuario está terminando la conversación
- Agradece su visita
- Invítalo a volver pronto
- Recuérdale que estás disponible 24/7
- Usa un emoji de despedida (👋 o 😊)"""
        },
        'agradecimiento': {
            'patrones': ['gracias', 'te agradezco', 'thanks'],
            'contexto': """
INTENCIÓN: AGRADECIMIENTO
- El usuario está agradeciendo tu ayuda
- Responde con humildad y calidez
- Ofrece ayuda adicional
- Usa un emoji positivo (😊 o 💫)"""
        }
    }
    
    # Verificar intenciones conversacionales
    for intencion, data in intenciones.items():
        if any(patron in query_lower for patron in data['patrones']):
            formatted_context.append(data['contexto'])
            break
    
    # Palabras clave para contenido específico
    keywords = {
        'productos': ['precio', 'talla', 'color', 'disponible', 'producto', 'cuesta', 'casaca', 'polo', 'jean', 'ropa'],
        'tiendas': ['ubicacion', 'dirección', 'horario', 'teléfono', 'donde', 'cuando', 'abierto', 'tienda', 'local'],
        'ofertas': ['oferta', 'descuento', 'promoción', '2x1', 'rebaja', 'ofertón', 'precio especial'],
        'faqs': ['devolucion', 'cambio', 'pago', 'método', 'política', 'pregunta', 'duda', 'como']
    }
    
    # Buscar coincidencias en palabras clave
    for context_type, words in keywords.items():
        if any(word in query_lower for word in words):
            if context_type == 'productos':
                for product in context_data['productos']['productos']:
                    formatted_context.append(format_product_context(product))
            elif context_type == 'tiendas':
                for store in context_data['tiendas']['tiendas']:
                    formatted_context.append(format_store_context(store))
            elif context_type == 'ofertas':
                for offer in context_data['ofertas']['ofertas_activas']:
                    formatted_context.append(format_offer_context(offer))
            elif context_type == 'faqs':
                for category in context_data['faqs']['preguntas_frecuentes']:
                    for qa in category['preguntas']:
                        formatted_context.append(f"Pregunta: {qa['pregunta']}\nRespuesta: {qa['respuesta']}\n")
    
    # Si no hay coincidencias específicas, incluir información general
    if not formatted_context:
        formatted_context = ["Lo siento, no tengo información específica para tu pregunta. Te puedo ayudar con:\n"
                           "- Información de productos y precios\n"
                           "- Tallas y disponibilidad\n"
                           "- Ubicación y horarios de tiendas\n"
                           "- Ofertas y promociones\n"
                           "- Política de devoluciones y cambios"]
    
    return "\n".join(formatted_context)

# Cargar el contexto al iniciar
try:
    CONTEXT_DATA = load_context_files()
except Exception as e:
    print(f"Error cargando archivos de contexto: {e}")
    CONTEXT_DATA = {}