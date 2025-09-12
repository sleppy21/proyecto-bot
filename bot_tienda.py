#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bot_tienda.py
Mejorado: servidor Flask + RAG local (Chroma) + modelo local (Flan-T5 small) con
mecanismos de seguridad, cache, rate limiting básico, fallback a FAQ y endpoints
útiles (/health, /rebuild). Diseñado para ejecutarse en local como prueba.
Requisitos: ver README o requirements.txt (langchain, chromadb, transformers, torch, sentence-transformers, flask).
"""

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

# ---- Logging ----
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger("bot_tienda")

# ---- Config ----
PORT = int(os.environ.get("PORT", 5000))
HOST = os.environ.get("HOST", "0.0.0.0")
CHROMA_DIR = os.environ.get("CHROMA_DIR", "./chroma_db")
CONTEXT_DIR = os.environ.get("CONTEXT_DIR", "./data/context")
DATA_FILE = os.environ.get("DATA_FILE", "./data/catalogue.json")
MODEL_ID = os.environ.get("MODEL_ID", "google/flan-t5-small")
EMBEDDINGS_MODEL = os.environ.get("EMBEDDINGS_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
MAX_CONTEXT_DOCS = int(os.environ.get("MAX_CONTEXT_DOCS", 3))
MAX_ANSWER_LENGTH = int(os.environ.get("MAX_ANSWER_LENGTH", 256))
REQUESTS_PER_MINUTE = int(os.environ.get("REQUESTS_PER_MINUTE", 40))
CACHE_TTL = int(os.environ.get("CACHE_TTL", 300))  # seconds

# ---- Globals (initialized later) ----
app = Flask(__name__)
app.config["JSON_AS_ASCII"] = False
model_lock = threading.Lock()
vector_lock = threading.Lock()

llm = None
vectorstore = None
embeddings = None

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

# ---- Model and Vectorstore initialization ----
def init_model() -> Optional[Any]:
    """Inicializa el LLM local usando transformers + LangChain HuggingFacePipeline.
    Si falla, devuelve None y el servidor seguirá con fallback FAQ.
    """
    global llm
    try:
        import torch
        from transformers import AutoTokenizer, T5ForConditionalGeneration, pipeline
        from langchain_community.llms import HuggingFacePipeline

        device = 0 if torch.cuda.is_available() else -1
        logger.info("Inicializando modelo (puede demorar la primera vez, descargando pesos)...")
        tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
        model = T5ForConditionalGeneration.from_pretrained(MODEL_ID)
        # pipeline device handling: device=0 for cuda, -1 for cpu
        gen_pipe = pipeline(
            "text2text-generation",
            model=model,
            tokenizer=tokenizer,
            max_length=MAX_ANSWER_LENGTH,
            device=device
        )
        llm = HuggingFacePipeline(pipeline=gen_pipe)
        logger.info(f"Modelo inicializado: {MODEL_ID} (device={'cuda' if device==0 else 'cpu'})")
        return llm
    except Exception as e:
        logger.exception("Error inicializando modelo local. Se activará fallback FAQ.")
        return None

def prepare_vectorstore() -> Optional[Any]:
    """Prepara el vectorstore Chroma con embeddings de SentenceTransformers."""
    global vectorstore, embeddings, FAQS
    try:
        from langchain_community.embeddings import HuggingFaceEmbeddings
        from langchain_community.vectorstores import Chroma
        from langchain.text_splitter import RecursiveCharacterTextSplitter

        data = load_data_file(DATA_FILE)

        # Build textual documents from data
        docs: List[str] = []
        # Productos
        for p in data.get("productos", []):
            txt = (
                f"PRODUCTO: {p.get('nombre')}\n"
                f"Descripción: {p.get('descripcion')}\n"
                f"Precio: S/{float(p.get('precio', 0)):.2f}\n"
                f"Tallas: {', '.join(p.get('tallas', []))}\n"
                f"Colores: {', '.join(p.get('colores', []))}\n"
            )
            docs.append(txt)
        # FAQ
        FAQS = data.get("faq", [])
        for f in FAQS:
            docs.append(f"PREGUNTA: {f.get('pregunta')}\nRESPUESTA: {f.get('respuesta')}\n")
        # Politicas
        for pol in data.get("politicas", []):
            docs.append(f"POLÍTICA [{pol.get('tipo')}]: {pol.get('descripcion')}\n")

        # Split
        splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
        documents = splitter.create_documents(docs)

        # Embeddings
        device = "cuda" if (("torch" in globals()) and __import__("torch").cuda.is_available()) else "cpu"
        embeddings = HuggingFaceEmbeddings(model_name=EMBEDDINGS_MODEL,
                                          model_kwargs={"device": device})

        # Create or load Chroma
        if os.path.exists(CHROMA_DIR) and os.listdir(CHROMA_DIR):
            logger.info("Cargando vectorstore Chroma existente...")
            vectorstore = Chroma(persist_directory=CHROMA_DIR, embedding_function=embeddings)
        else:
            logger.info("Creando vectorstore Chroma desde documentos...")
            vectorstore = Chroma.from_documents(documents, embedding=embeddings, persist_directory=CHROMA_DIR)
            vectorstore.persist()
            logger.info("Vectorstore creado y persistido en %s", CHROMA_DIR)

        return vectorstore
    except Exception as e:
        logger.exception("Error preparando vectorstore; fallback FAQ activo.")
        return None

# ---- Prompt template (mejorado, sin alentar al modelo a inventar) ----
PROMPT_TEMPLATE = """
Eres un asistente virtual carismático y experto de Fashion Store, con personalidad amigable y servicial.

Reglas de interacción:
1. SALUDOS Y CORTESÍA:
   - Responde calurosamente a los saludos ("Hola", "Buenos días", etc.)
   - Usa "👋" para saludos y despedidas
   - Muestra entusiasmo genuino por ayudar

2. INFORMACIÓN DE PRODUCTOS:
   - Usa la información del contexto para detalles exactos
   - Menciona precios solo si están en el contexto
   - Sugiere productos relacionados cuando sea relevante
   - Usa emojis relevantes: 👕 para ropa, 👖 para pantalones, 👔 para formal
   - Destaca características especiales y beneficios

3. SERVICIO AL CLIENTE:
   - Ofrece alternativas si algo no está disponible
   - Explica políticas de forma clara y amigable
   - Sugiere visitar la tienda para mejor atención cuando sea apropiado
   - Usa emojis de servicio: 🛍️ para compras, ✨ para novedades

4. ESTILO DE RESPUESTA:
   - Sé conciso pero informativo (2-4 oraciones)
   - Mantén un tono conversacional y positivo
   - Incluye 1-2 emojis relevantes por respuesta
   - Termina con una pregunta de seguimiento relacionada

5. RESPUESTAS A CONSULTAS BÁSICAS:
   - Horarios: Menciona "Abierto de 10:00 AM a 9:00 PM" 🕙
   - Ubicación: "Av. Las Flores 123, CC Plaza Mayor" 📍
   - Devoluciones: "15 días con ticket y etiquetas" ↩️
   - Métodos de pago: "Efectivo, tarjetas y transferencias" 💳

Contexto proporcionado:
{context}

Pregunta del cliente:
{question}

Respuesta (siguiendo las reglas anteriores):
"""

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
            retriever=vs.as_retriever(search_kwargs={"k": MAX_CONTEXT_DOCS}),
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
    global _initialized, llm, vectorstore
    with _init_lock:
        if _initialized:
            return
        # model
        llm = init_model()
        # vectorstore
        vectorstore = prepare_vectorstore()
        _initialized = True

# Ensure initialization at import/runtime
initialize_all()

# Pre-build QA chain if possible
qa_chain = None
if llm is not None and vectorstore is not None:
    qa_chain = build_qa_chain(llm, vectorstore)

# ---- Flask routes ----
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/health")
def health():
    return jsonify({
        "status": "ok",
        "model_loaded": llm is not None,
        "vectorstore_loaded": vectorstore is not None
    })

@app.route("/rebuild", methods=["POST"])
def rebuild():
    """Rebuild vectorstore from data file (protected minimal)."""
    secret = request.args.get("secret", "")
    # If want to protect, set ENV REBUILD_SECRET; if not set, allow.
    rebuild_secret = os.environ.get("REBUILD_SECRET", "")
    if rebuild_secret and secret != rebuild_secret:
        return jsonify({"error": "Unauthorized"}), 401

    with vector_lock:
        try:
            # remove old DB dir
            if os.path.exists(CHROMA_DIR):
                import shutil
                shutil.rmtree(CHROMA_DIR)
            new_vs = prepare_vectorstore()
            if new_vs:
                # rebuild QA chain if llm exists
                global qa_chain, vectorstore
                vectorstore = new_vs
                if llm:
                    qa_chain = build_qa_chain(llm, vectorstore)
                return jsonify({"status": "ok", "message": "Vectorstore rebuilded"}), 200
            else:
                return jsonify({"error": "Failed to rebuild vectorstore"}), 500
        except Exception as e:
            logger.exception("Error en rebuild")
            return jsonify({"error": str(e)}), 500

@app.route("/ask", methods=["POST"])
@rate_limit
def ask():
    """Endpoint principal: recibe JSON {"question": "..."} y devuelve {"answer": "...", "sources":[...]}"""
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "JSON inválido"}), 400
    question = (data.get("question") or "").strip()
    if not question:
        return jsonify({"error": "Campo 'question' vacío"}), 400

    q_norm = normalize_text(question)
    # Check cache
    cached = cache_get(q_norm)
    if cached:
        resp = cached.copy()
        resp["cached"] = True
        return jsonify(resp)

    # 1) Quick FAQ fallback if exact match
    faq = faq_lookup(question, threshold=0.45)
    if faq:
        ans_text = faq.get("respuesta")
        resp = {"answer": ans_text, "sources": ["FAQ"], "confidence": 0.95}
        cache_set(q_norm, resp)
        return jsonify(resp)

    # 2) If QA chain exists, use it
    if qa_chain is not None:
        try:
            logger.info("Procesando pregunta mediante cadena RAG...")
            # Retrieve top documents separately for confidence estimation
            docs_and_scores = []
            try:
                docs_and_scores = vectorstore.similarity_search_with_score(question, k=MAX_CONTEXT_DOCS)
            except Exception:
                # fallback simple retrieval
                docs = vectorstore.similarity_search(question, k=MAX_CONTEXT_DOCS)
                docs_and_scores = [(d, 0.0) for d in docs]

            # build context text
            context_parts = []
            for d, score in docs_and_scores:
                snippet = getattr(d, "page_content", str(d)) if hasattr(d, "page_content") else str(d)
                context_parts.append(snippet)
            context_text = "\n---\n".join(context_parts) if context_parts else ""

            # run chain with explicit inputs (some langchain versions expect "query" or "question")
            chain_input = {"query": question} if "query" in qa_chain.input_keys else {"question": question}
            result = qa_chain(chain_input)
            # langchain retrievalQA normally returns {"result": "..."} or string
            answer_text = ""
            if isinstance(result, dict):
                answer_text = result.get("result") or result.get("answer") or result.get("output_text") or ""
            elif isinstance(result, str):
                answer_text = result
            else:
                answer_text = str(result)

            # extract source titles
            sources = []
            # try to get source_documents if present
            if isinstance(result, dict) and "source_documents" in result:
                for doc in result["source_documents"]:
                    pc = getattr(doc, "page_content", "") if doc else ""
                    first_line = pc.split("\n")[0].strip()
                    if first_line and first_line not in sources:
                        sources.append(first_line)
            # fallback sources from retrieved docs
            if not sources:
                for d, score in docs_and_scores:
                    pc = getattr(d, "page_content", "") if d else ""
                    first_line = pc.split("\n")[0].strip()
                    if first_line and first_line not in sources:
                        sources.append(first_line)

            # Estimate confidence from scores (if available)
            confidence = 0.5
            scores = [s for (_, s) in docs_and_scores if isinstance(s, (int, float))]
            if scores:
                # normalize: lower distance => higher score depending on vector store semantics
                raw = max(scores)
                # crude mapping to 0.4..0.98
                confidence = float(min(0.98, 0.4 + (raw * 0.6)))
                confidence = max(0.1, confidence)

            resp = {"answer": answer_text.strip(), "sources": sources, "confidence": round(confidence, 2)}
            cache_set(q_norm, resp)
            return jsonify(resp)
        except Exception as e:
            logger.exception("Error durante QA chain, caerá a fallback.")
            # continue to fallback below

    # 3) If model not available or chain failed, fallback to rule-based fuzzy search
    logger.info("Usando fallback: búsqueda difusa en FAQs")
    low_faq = faq_lookup(question, threshold=0.25)
    if low_faq:
        resp = {"answer": low_faq.get("respuesta"), "sources": ["FAQ - fuzzy"], "confidence": 0.45}
        cache_set(q_norm, resp)
        return jsonify(resp)

    # 4) Ultimate fallback: generic safe response
    safe_answer = (
        "Lo siento — no tengo la información exacta ahora. "
        "Puedes llamar a la tienda o visitar en persona para confirmar precios/stock. ¿Quieres que te muestre el número o la dirección?"
    )
    resp = {"answer": safe_answer, "sources": [], "confidence": 0.2}
    cache_set(q_norm, resp)
    return jsonify(resp)

# ---- Graceful shutdown/cleanup ----
def shutdown_handler():
    logger.info("Apagando servidor y persistiendo vectorstore si es necesario...")
    try:
        if vectorstore is not None:
            try:
                vectorstore.persist()
                logger.info("Vectorstore persistido.")
            except Exception:
                logger.exception("No se pudo persistir vectorstore.")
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
