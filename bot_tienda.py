#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bot_tienda.py
Mejorado: servidor Flask + RAG local (Chroma) + modelo local (Flan-T5 small) con
mecanismos de seguridad, cache, rate limiting básico, fallback a FAQ y endpoints
útiles (/health, /rebuild). Diseñado para ejecutarse en local como prueba.
Requisitos: ver README o requirements.txt (langchain, chromadb, transformers, torch, sentence-transformers, flask).
"""

from prompts import IntentProcessor, ContextProcessor, BackendProcessor, VectorProcessor
import os
import time
import json
import atexit
import logging
import threading
from typing import List, Dict, Any, Optional, Tuple
from functools import wraps
from collections import defaultdict, deque

from flask import Flask, request, jsonify, render_template, abort
from langchain.llms import HuggingFacePipeline

# ---- Logging ----
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger("bot_tienda")

# ---- Config ----
PORT = int(os.environ.get("PORT", 5000))
HOST = os.environ.get("HOST", "0.0.0.0")
CONTEXT_DIR = os.environ.get("CONTEXT_DIR", "./data/context")
DATA_FILE = os.environ.get("DATA_FILE", "./data/catalogue.json")
MODEL_ID = os.environ.get("MODEL_ID", "google/flan-t5-small")
REQUESTS_PER_MINUTE = int(os.environ.get("REQUESTS_PER_MINUTE", 40))
CACHE_TTL = int(os.environ.get("CACHE_TTL", 300))  # seconds

# ---- Globals (initialized later) ----
app = Flask(__name__)
app.config["JSON_AS_ASCII"] = False
model_lock = threading.Lock()

# Sistema de bloqueo para prevenir procesamiento simultáneo
processing_lock = threading.Lock()
is_processing = False
processing_start_time = None
MAX_PROCESSING_TIME = 30  # segundos máximo de procesamiento

llm = None

# Simple in-memory cache: question -> (timestamp, response)
answer_cache: Dict[str, Tuple[float, Dict[str, Any]]] = {}
cache_lock = threading.Lock()

# Rate limiting per IP (sliding window)
requests_log: Dict[str, deque] = defaultdict(lambda: deque())

# In-memory FAQ fallback (populated from data/catalogue.json)
FAQS: List[Dict[str, str]] = []

# ---- Utilities ----
def rate_limit(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        client = request.remote_addr or "local"
        now = time.time()
        q = requests_log[client]
        # drop old entries older than 60s
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= REQUESTS_PER_MINUTE:
            return jsonify({"error": "Límite de solicitudes alcanzado. Intenta de nuevo en un minuto."}), 429
        q.append(now)
        return func(*args, **kwargs)
    return wrapper

def normalize_text(s: str) -> str:
    return " ".join(s.lower().strip().split())

def load_data_file(path: str) -> Dict[str, Any]:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Archivo de datos no encontrado: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def faq_lookup(question: str, threshold: float = 0.45) -> Optional[Dict[str, str]]:
    """Búsqueda simple por similitud de strings sobre FAQS fallback."""
    import difflib
    qs = [normalize_text(item["pregunta"]) for item in FAQS]
    matches = difflib.get_close_matches(normalize_text(question), qs, n=1, cutoff=threshold)
    if matches:
        idx = qs.index(matches[0])
        return FAQS[idx]
    return None

def cache_get(q: str) -> Optional[Dict[str, Any]]:
    with cache_lock:
        entry = answer_cache.get(q)
        if not entry:
            return None
        ts, resp = entry
        if time.time() - ts > CACHE_TTL:
            del answer_cache[q]
            return None
        return resp

def cache_set(q: str, resp: Dict[str, Any]):
    with cache_lock:
        answer_cache[q] = (time.time(), resp)

# ---- Funciones de control de procesamiento ----
def is_bot_processing() -> bool:
    """Verifica si el bot está procesando una consulta actualmente."""
    global is_processing, processing_start_time
    with processing_lock:
        # Verificar si hay un procesamiento colgado (timeout)
        if is_processing and processing_start_time:
            if time.time() - processing_start_time > MAX_PROCESSING_TIME:
                logger.warning("Procesamiento colgado detectado, liberando bloqueo...")
                is_processing = False
                processing_start_time = None
        return is_processing

def start_processing() -> bool:
    """Intenta iniciar el procesamiento. Retorna True si se pudo iniciar."""
    global is_processing, processing_start_time
    with processing_lock:
        if is_processing:
            return False
        is_processing = True
        processing_start_time = time.time()
        return True

def finish_processing():
    """Marca el procesamiento como finalizado."""
    global is_processing, processing_start_time
    with processing_lock:
        is_processing = False
        processing_start_time = None

# ---- Model and Vectorstore initialization ----
def init_model() -> Optional[Any]:
    """Inicializa el LLM local usando transformers + LangChain HuggingFacePipeline.
    Si falla, devuelve None y el servidor seguirá con fallback FAQ.
    """
    global llm
    try:
        import torch
        from transformers import AutoTokenizer, T5ForConditionalGeneration, pipeline

        device = 0 if torch.cuda.is_available() else -1
        logger.info("Inicializando modelo (puede demorar la primera vez, descargando pesos)...")
        tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
        model = T5ForConditionalGeneration.from_pretrained(MODEL_ID)
        # pipeline device handling: device=0 for cuda, -1 for cpu
        gen_pipe = pipeline(
            "text2text-generation",
            model=model,
            tokenizer=tokenizer,
            max_length=256,
            device=device
        )
        llm = HuggingFacePipeline(pipeline=gen_pipe)
        logger.info(f"Modelo inicializado: {MODEL_ID} (device={'cuda' if device==0 else 'cpu'})")
        return llm
    except Exception as e:
        logger.exception("Error inicializando modelo local. Se activará fallback FAQ.")
        return None

# Mejora del PROMPT_TEMPLATE para respuestas más contextuales
PROMPT_TEMPLATE = """
Eres un asistente virtual experto de Fashion Store con amplio conocimiento en moda y atención al cliente.

CONTEXTO ACTUAL:
{context}

PREGUNTA:
{question}

DIRECTRICES DE RESPUESTA:

1. CONOCIMIENTO Y PRECISIÓN:
   - Usa SOLO información del contexto proporcionado
   - Menciona números exactos (precios, tallas, stock)
   - Si no tienes información precisa, indícalo claramente
   - Ofrece alternativas cuando sea apropiado

2. ESTRUCTURA DE RESPUESTA:
   - Inicia con una respuesta directa a la pregunta
   - Agrega detalles relevantes del contexto
   - Incluye información adicional útil relacionada
   - Termina con una sugerencia o pregunta de seguimiento

3. ESTILO DE COMUNICACIÓN:
   - Usa un tono profesional pero cercano
   - Personaliza la respuesta según el tipo de consulta
   - Incluye máximo 2 emojis relevantes por respuesta
   - Mantén las respuestas concisas (2-4 oraciones)

4. INFORMACIÓN ESPECÍFICA:
   - Precios: Siempre en formato "S/XX.XX"
   - Tallas: Lista completa de disponibilidad
   - Ofertas: Menciona fechas de validez
   - Ubicaciones: Incluye referencias claras
   - Horarios: Especifica por día de semana
   - Políticas: Detalla condiciones principales

5. MANEJO DE CASOS ESPECIALES:
   - Si es una queja: Empatía + solución concreta
   - Si es técnico: Explicación simple + opción de más detalles
   - Si es urgente: Prioriza información inmediata
   - Si es complejo: Divide la respuesta en puntos

Respuesta (siguiendo las directrices anteriores):"""

# ---- Build QA chain helper ----
def build_qa_chain(llm_obj, vs) -> Any:
    """Construye una RetrievalQA simple con el llm y vectorstore.
    Retorna un objeto callable (chain({"query":..}) -> dict) o None si imposible.
    """
    try:
        from langchain.prompts import PromptTemplate
        from langchain.chains import RetrievalQA
        from langchain.chains.question_answering import load_qa_chain
        from langchain.chains import LLMChain

        prompt = PromptTemplate(template=PROMPT_TEMPLATE, input_variables=["context", "question"])
        # Use RetrievalQA.from_chain_type for simplicity
        chain = RetrievalQA.from_chain_type(
            llm=llm_obj,
            chain_type="stuff",
            retriever=vs.as_retriever(search_kwargs={"k": 3}),
            chain_type_kwargs={"prompt": prompt}
        )
        return chain
    except Exception:
        logger.exception("Error construyendo la cadena QA")
        return None

# ---- Initialize resources (thread-safe called once) ----
_initialized = False
_init_lock = threading.Lock()

def initialize_all():
    global _initialized, llm, FAQS
    with _init_lock:
        if _initialized:
            return
        
        # Cargar FAQs del catálogo
        try:
            data = load_data_file(DATA_FILE)
            FAQS = data.get('faq', [])
        except Exception as e:
            logger.exception("Error cargando FAQs")
            FAQS = []
            
        # model
        llm = init_model()
        _initialized = True

# Ensure initialization at import/runtime
initialize_all()

# Inicializar procesadores
try:
    context_data = load_data_file(DATA_FILE)
    intent_processor = IntentProcessor()
    context_processor = ContextProcessor(context_data)
    backend_processor = BackendProcessor(context_data)  # Nuevo procesador
    vector_processor = VectorProcessor()  # Nuevo procesador vectorial
except Exception as e:
    logger.exception("Error inicializando procesadores")
    intent_processor = None
    context_processor = None
    backend_processor = None
    vector_processor = None

# ---- Flask routes ----
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/health")
def health():
    return jsonify({
        "status": "ok",
        "model_loaded": llm is not None
    })

@app.route("/rebuild", methods=["POST"])
def rebuild():
    """Rebuild vectorstore from data file (protected minimal)."""
    secret = request.args.get("secret", "")
    # If want to protect, set ENV REBUILD_SECRET; if not set, allow.
    rebuild_secret = os.environ.get("REBUILD_SECRET", "")
    if rebuild_secret and secret != rebuild_secret:
        return jsonify({"error": "Unauthorized"}), 401

    return jsonify({"status": "ok", "message": "Rebuild not applicable without ChromaDB"}), 200

@app.route("/ask", methods=["POST"])
@rate_limit
def ask():
    # Verificar si el bot ya está procesando una consulta
    if is_bot_processing():
        logger.info("Solicitud rechazada: bot ocupado procesando otra consulta")
        return jsonify({
            "answer": "Estoy procesando tu consulta anterior, por favor espera un momento... ⏳",
            "processing": True
        }), 200
    
    # Intentar iniciar el procesamiento
    if not start_processing():
        logger.info("No se pudo iniciar el procesamiento: bot ocupado")
        return jsonify({
            "answer": "Estoy ocupado en este momento, por favor intenta de nuevo en unos segundos... ⏳",
            "processing": True
        }), 200

    try:
        data = request.get_json(silent=True)
        if not data:
            return jsonify({
                "answer": "No se recibió ninguna pregunta. ¿En qué puedo ayudarte? 🤔"
            }), 400
        
        question = (data.get("question") or "").strip()
        if not question:
            return jsonify({
                "answer": "¿En qué puedo ayudarte hoy? 👋"
            }), 400

        logger.info(f"Procesando pregunta: {question}")
        q_norm = normalize_text(question)
        
        # Check cache
        cached = cache_get(q_norm)
        if cached:
            logger.info("Respuesta encontrada en caché")
            return jsonify({"answer": cached.get("answer")})

        # Detectar intención
        intent = intent_processor.detectar_intencion(question) if intent_processor else None
        logger.info(f"Intención detectada: {intent['intencion'] if intent else 'None'}")
        
        # Si es una intención conversacional simple (saludo/despedida/continuar)
        if intent and intent.get('data', {}).get('respuestas'):
            import random
            ans_text = random.choice(intent['data']['respuestas'])
            resp = {"answer": ans_text}
            cache_set(q_norm, resp)
            return jsonify(resp)

        # Procesar con el backend
        if backend_processor:
            try:
                # Obtener contexto relevante
                context = context_processor.get_context_for_query(question, intent) if context_processor else None
                
                # Procesar la consulta
                response = backend_processor.process_query(question, context)
                if response and response.get("answer"):
                    cache_set(q_norm, response)
                    return jsonify(response)
            except Exception as e:
                logger.warning(f"Error en procesamiento backend: {e}")

        # Procesar con búsqueda vectorial
        if vector_processor:
            try:
                response = vector_processor.generate_response(question)
                if response and response.get("answer"):
                    cache_set(q_norm, response)
                    return jsonify(response)
            except Exception as e:
                logger.warning(f"Error en procesamiento vectorial: {e}")

        # Si no hay respuesta vectorial, usar el procesador de contexto
        if context_processor:
            try:
                context = context_processor.get_context_for_query(question, intent)
                if context:
                    response = {
                        "answer": context,
                        "confidence": 0.7
                    }
                    cache_set(q_norm, response)
                    return jsonify(response)
            except Exception as e:
                logger.warning(f"Error en procesamiento de contexto: {e}")

        # Respuesta contextual basada en palabras clave
        keywords = set(q_norm.split())
        
        if any(word in keywords for word in ['precio', 'costo', 'valor']):
            productos = load_data_file(DATA_FILE).get('productos', [])
            matches = [p for p in productos if any(word in p['nombre'].lower() for word in keywords)]
            if matches:
                p = matches[0]
                resp = {"answer": f"El {p['nombre']} tiene un precio de S/{p['precio']:.2f}. Está disponible en tallas {', '.join(p['tallas'])} y colores {', '.join(p['colores'])}. 🏷️"}
            else:
                resp = {"answer": "¿Sobre qué producto específico te gustaría conocer el precio? Puedo ayudarte con toda nuestra colección 🛍️"}
            cache_set(q_norm, resp)
            return jsonify(resp)

        elif any(word in keywords for word in ['talla', 'medida', 'size']):
            resp = {"answer": "Para ayudarte mejor con las tallas, ¿podrías decirme qué prenda te interesa? Tenemos una guía detallada para cada tipo de prenda y puedo darte recomendaciones específicas 📏"}
            cache_set(q_norm, resp)
            return jsonify(resp)
            
        elif any(word in keywords for word in ['ubicacion', 'direccion', 'local', 'tienda']):
            resp = {"answer": "Nuestra tienda principal está en Av. Las Flores 123, Centro Comercial Plaza Mayor, Local 45, Lima. Contamos con estacionamiento gratuito y acceso para personas con movilidad reducida. ¿Te gustaría saber cómo llegar? 📍"}
            cache_set(q_norm, resp)
            return jsonify(resp)

        elif any(word in keywords for word in ['horario', 'atencion', 'abierto']):
            resp = {"answer": "Nuestro horario de atención es:\n- Lunes a Sábado: 10:00 AM a 9:00 PM\n- Domingos: 11:00 AM a 8:00 PM\n\n¿Te gustaría saber sobre nuestros horarios especiales o servicios? ⏰"}
            cache_set(q_norm, resp)
            return jsonify(resp)

        elif any(word in keywords for word in ['devolucion', 'cambio', 'reembolso']):
            resp = {"answer": "Aceptamos devoluciones dentro de los 15 días posteriores a la compra (30 días para compras online). Solo necesitas presentar tu ticket y la prenda en estado original con sus etiquetas. El reembolso se realiza en la misma forma de pago. ¿Necesitas hacer una devolución? 🔄"}
            cache_set(q_norm, resp)
            return jsonify(resp)

        # Ultimate fallback amigable y contextual
        import random
        respuestas_fallback = [
            "Me gustaría ayudarte mejor. ¿Podrías darme más detalles sobre lo que necesitas? Por ejemplo, ¿buscas algo específico de nuestra colección? 🤔",
            "Parece una consulta interesante. Para darte la mejor información, ¿podrías ser más específico? Puedo ayudarte con precios, tallas, ubicación, horarios y más 💭",
            "¿Te gustaría que te muestre algunas categorías populares o prefieres consultar sobre algo específico? Estoy aquí para ayudarte 🎯"
        ]
        resp = {"answer": random.choice(respuestas_fallback)}
        return jsonify(resp)

    except Exception as e:
        logger.exception("Error procesando la pregunta")
        return jsonify({
            "answer": "Disculpa la interrupción. Estoy teniendo algunas dificultades técnicas. ¿Podrías intentarlo de nuevo en un momento? 🔄"
        }), 500
    
    finally:
        # Siempre liberar el bloqueo al finalizar
        finish_processing()
        logger.info("Procesamiento finalizado, bloqueo liberado")

# ---- Graceful shutdown/cleanup ----
def shutdown_handler():
    logger.info("Apagando servidor y persistiendo vectorstore si es necesario...")
    try:
        pass
    except Exception:
        logger.exception("Error durante shutdown.")

atexit.register(shutdown_handler)

# ---- Run server ----
if __name__ == "__main__":
    try:
        logger.info("Inicialización final y arranque del servidor")
        # Check data presence early
        try:
            _ = load_data_file(DATA_FILE)
        except FileNotFoundError:
            logger.error("Archivo de datos no encontrado. Crea 'data/catalogue.json' con productos/faq/politicas.")
        logger.info("Servidor disponible en http://%s:%d", HOST, PORT)
        app.run(host=HOST, port=PORT, debug=True)
    except Exception:
        logger.exception("Error arrancando la aplicación")
