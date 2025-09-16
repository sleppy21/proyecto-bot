import json
import os
from pathlib import Path
from typing import Dict, List, Any, Optional
import difflib
import re
from sentence_transformers import SentenceTransformer
import numpy as np
import torch

# Obtener la ruta del directorio de datos
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / 'data' / 'context'

class IntentProcessor:
    """Procesa y maneja las intenciones del usuario"""
    
    INTENCIONES = {
        'saludo': {
            'patrones': [
                'hola', 'buenos días', 'buenas tardes', 'buenas noches',
                'hi', 'que tal', 'saludos', 'hey'
            ],
            'respuestas': [
                "¡Hola! Soy tu asistente de Fashion Store. ¿En qué puedo ayudarte hoy? 👋",
                "¡Bienvenido/a! ¿Qué estás buscando el día de hoy? 😊",
                "¡Hola! Me alegra verte. ¿Necesitas ayuda con algo en particular? 👋"
            ],
            'prioridad': 1
        },
        'despedida': {
            'patrones': [
                'adios', 'chau', 'hasta luego', 'bye', 'gracias', 
                'nos vemos', 'hasta pronto'
            ],
            'respuestas': [
                "¡Hasta pronto! Fue un placer ayudarte. ¡Vuelve cuando quieras! 👋",
                "¡Gracias por tu visita! Si necesitas algo más, aquí estaré. 😊",
                "¡Que tengas un excelente día! Recuerda que estamos 24/7 para ti. 👋"
            ],
            'prioridad': 1
        },
        'continuar': {
            'patrones': [
                '@agent continuar', '@agent Continuar', 'continuar', 'seguir',
                'desea continuar', 'quiere continuar'
            ],
            'respuestas': [
                "¡Por supuesto! Continuemos con nuestra conversación. ¿En qué estábamos? 💬",
                "¡Claro! Sigo aquí para ayudarte. ¿Qué más necesitas saber? 👋",
                "¡Adelante! ¿En qué más puedo ayudarte? 🤝"
            ],
            'prioridad': 1
        },
        'consultaPrecio': {
            'patrones': [
                'precio', 'cuanto cuesta', 'valor', 'costo', 'cuanto vale',
                'cuanto es'
            ],
            'contexto_requerido': ['productos', 'ofertas']
        },
        'consultaStock': {
            'patrones': [
                'hay', 'tienen', 'disponible', 'stock', 'queda', 'talla'
            ],
            'contexto_requerido': ['productos']
        },
        'consultaUbicacion': {
            'patrones': [
                'donde', 'ubicacion', 'direccion', 'tienda', 'local'
            ],
            'contexto_requerido': ['tiendas']
        }
    }

    @staticmethod
    def detectar_intencion(texto: str) -> Optional[Dict[str, Any]]:
        texto = texto.lower().strip()
        mejor_match = None
        max_similitud = 0

        for intencion, data in IntentProcessor.INTENCIONES.items():
            for patron in data['patrones']:
                similitud = difflib.SequenceMatcher(None, texto, patron).ratio()
                if similitud > max_similitud and similitud > 0.6:
                    max_similitud = similitud
                    mejor_match = {'intencion': intencion, 'data': data, 'similitud': similitud}

        return mejor_match

class ContextProcessor:
    """Procesa y selecciona el contexto relevante"""
    
    def __init__(self, context_data: Dict[str, Any]):
        self.context_data = context_data
        self.cached_embeddings = {}
    
    def get_context_for_query(self, query: str, intent: Optional[Dict[str, Any]] = None) -> str:
        """Selecciona y formatea el contexto más relevante para la consulta"""
        relevant_sections = []
        query_lower = query.lower()

        # Si hay una intención detectada, priorizar su contexto requerido
        if intent and 'contexto_requerido' in intent['data']:
            for context_type in intent['data']['contexto_requerido']:
                relevant_sections.extend(self._get_context_by_type(context_type, query_lower))
        else:
            # Búsqueda general en todo el contexto
            for context_type in ['productos', 'ofertas', 'tiendas', 'faqs']:
                relevant_sections.extend(self._get_context_by_type(context_type, query_lower))

        # Ordenar por relevancia y limitar el contexto
        relevant_sections = sorted(relevant_sections, key=lambda x: x['score'], reverse=True)[:3]
        return "\n\n".join(section['text'] for section in relevant_sections)

    def _get_context_by_type(self, context_type: str, query: str) -> List[Dict[str, Any]]:
        """Obtiene contexto específico según el tipo"""
        sections = []
        
        if context_type == 'productos':
            for producto in self.context_data.get('productos', {}).get('productos', []):
                score = self._calculate_relevance(query, producto)
                if score > 0.3:
                    sections.append({
                        'text': self._format_product(producto),
                        'score': score
                    })
        
        elif context_type == 'ofertas':
            for oferta in self.context_data.get('ofertas', {}).get('ofertas_activas', []):
                score = self._calculate_relevance(query, oferta)
                if score > 0.3:
                    sections.append({
                        'text': self._format_offer(oferta),
                        'score': score
                    })
        
        elif context_type == 'tiendas':
            for tienda in self.context_data.get('tiendas', {}).get('tiendas', []):
                score = self._calculate_relevance(query, tienda)
                if score > 0.3:
                    sections.append({
                        'text': self._format_store(tienda),
                        'score': score
                    })

        return sections

    def _calculate_relevance(self, query: str, item: Dict[str, Any]) -> float:
        """Calcula la relevancia de un item para la consulta"""
        relevance = 0.0
        query_words = set(query.lower().split())
        
        # Comparar con diferentes campos según el tipo de item
        for key, value in item.items():
            if isinstance(value, str):
                item_words = set(value.lower().split())
                common_words = query_words.intersection(item_words)
                relevance += len(common_words) * 0.2
            elif isinstance(value, list):
                for v in value:
                    if isinstance(v, str):
                        item_words = set(v.lower().split())
                        common_words = query_words.intersection(item_words)
                        relevance += len(common_words) * 0.1

        return min(1.0, relevance)

    @staticmethod
    def _format_product(product: Dict[str, Any]) -> str:
        """Formatea la información de un producto"""
        return f"""
PRODUCTO: {product['nombre']}
Descripción: {product['descripcion']}
Precio: S/{float(product['precio']):.2f}
Tallas: {', '.join(product['tallas'])}
Colores: {', '.join(product['colores'])}
Características: {', '.join(product.get('caracteristicas', []))}
"""

    @staticmethod
    def _format_offer(offer: Dict[str, Any]) -> str:
        """Formatea la información de una oferta"""
        return f"""
OFERTA: {offer['titulo']}
{offer['descripcion']}
Válido: {offer.get('fecha_inicio', '')} al {offer.get('fecha_fin', '')}
Condiciones:
{chr(10).join('- ' + c for c in offer.get('condiciones', []))}
"""

    @staticmethod
    def _format_store(store: Dict[str, Any]) -> str:
        """Formatea la información de una tienda"""
        return f"""
TIENDA: {store['nombre']}
Dirección: {store['direccion']}
Teléfono: {store['telefono']}
Horario:
- Lun-Vie: {store['horario']['lunes_viernes']}
- Sáb: {store['horario']['sabado']}
- Dom: {store['horario']['domingo']}
Servicios: {', '.join(s['nombre'] for s in store.get('servicios', []))}
"""

class VectorProcessor:
    def __init__(self):
        self.model = SentenceTransformer('paraphrase-multilingual-mpnet-base-v2')
        self.data = self._load_data()
        self.vectors = {}
        self.initialize_vectors()
    
    def _load_data(self) -> Dict:
        """Carga todos los datos del catálogo"""
        try:
            with open("data/catalogue.json", "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"Error cargando datos: {e}")
            return {}

    def initialize_vectors(self):
        """Inicializa los vectores para todos los elementos del catálogo"""
        # Vectorizar productos
        for producto in self.data.get("productos", []):
            texto = f"{producto['nombre']} {producto['descripcion']} {' '.join(producto['etiquetas'])}"
            self.vectors[f"producto_{producto['id']}"] = {
                "vector": self.get_embedding(texto),
                "data": producto,
                "tipo": "producto"
            }
        
        # Vectorizar FAQs
        for i, faq in enumerate(self.data.get("faq", [])):
            texto = f"{faq['pregunta']} {faq['respuesta']}"
            self.vectors[f"faq_{i}"] = {
                "vector": self.get_embedding(texto),
                "data": faq,
                "tipo": "faq"
            }
        
        # Vectorizar ofertas
        for i, oferta in enumerate(self.data.get("ofertas_actuales", [])):
            texto = f"{oferta['titulo']} {oferta['descripcion']}"
            self.vectors[f"oferta_{i}"] = {
                "vector": self.get_embedding(texto),
                "data": oferta,
                "tipo": "oferta"
            }
        
        # Vectorizar políticas
        for i, politica in enumerate(self.data.get("politicas", [])):
            texto = f"{politica['tipo']} {politica['descripcion']}"
            self.vectors[f"politica_{i}"] = {
                "vector": self.get_embedding(texto),
                "data": politica,
                "tipo": "politica"
            }

    def get_embedding(self, text: str) -> np.ndarray:
        """Obtiene el embedding de un texto"""
        return self.model.encode(text)

    def semantic_search(self, query: str, top_k: int = 3) -> List[Dict]:
        """Realiza una búsqueda semántica y devuelve los resultados más relevantes"""
        query_vector = self.get_embedding(query)
        
        # Calcular similitud con todos los vectores
        similarities = []
        for key, item in self.vectors.items():
            similarity = self.cosine_similarity(query_vector, item["vector"])
            similarities.append((similarity, key, item))
        
        # Ordenar por similitud y obtener los top_k
        similarities.sort(reverse=True, key=lambda x: x[0])
        results = []
        
        for similarity, key, item in similarities[:top_k]:
            if similarity < 0.3:  # Umbral mínimo de similitud
                continue
                
            result = {
                "score": float(similarity),
                "tipo": item["tipo"],
                "data": item["data"]
            }
            results.append(result)
        
        return results

    def cosine_similarity(self, v1: np.ndarray, v2: np.ndarray) -> float:
        """Calcula la similitud del coseno entre dos vectores"""
        return float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2)))

    def generate_response(self, query: str) -> Dict[str, Any]:
        """Genera una respuesta basada en la búsqueda semántica"""
        results = self.semantic_search(query)
        
        if not results:
            return {
                "answer": "Lo siento, no encontré información específica sobre tu consulta. ¿Podrías reformularla? 🤔",
                "confidence": 0.1
            }

        best_match = results[0]
        response = ""
        
        if "Ver ofertas" in query or "ofertas" in query.lower():
            ofertas = [r for r in results if r["tipo"] == "oferta"]
            if ofertas:
                response = "🏷️ Estas son nuestras ofertas actuales:\n\n"
                for oferta in ofertas:
                    data = oferta["data"]
                    response += f"• {data['titulo']}\n"
                    response += f"  {data['descripcion']}\n"
                    response += f"  Válido: {data['validez']}\n\n"
                return {"answer": response.strip(), "confidence": 0.9}
        
        if best_match["tipo"] == "producto":
            data = best_match["data"]
            response = f"📦 {data['nombre']}\n"
            response += f"{data['descripcion']}\n\n"
            response += f"Precio: S/{data['precio']:.2f}\n"
            response += f"Tallas disponibles: {', '.join(data['tallas'])}\n"
            response += f"Colores: {', '.join(data['colores'])} 🎨"
        
        elif best_match["tipo"] == "faq":
            response = best_match["data"]["respuesta"]
        
        elif best_match["tipo"] == "politica":
            data = best_match["data"]
            response = f"📋 {data['tipo']}:\n{data['descripcion']}"
            if "detalles" in data:
                response += "\n\nDetalles importantes:"
                for key, value in data["detalles"].items():
                    if isinstance(value, list):
                        response += f"\n• {key.title()}: {', '.join(value)}"
                    else:
                        response += f"\n• {key.title()}: {value}"

        # Agregar sugerencias relacionadas si hay más resultados
        if len(results) > 1:
            related = []
            for r in results[1:]:
                if r["tipo"] == "producto":
                    related.append(f"¿Te gustaría ver más detalles sobre {r['data']['nombre']}?")
                elif r["tipo"] == "oferta":
                    related.append(f"También tenemos una oferta: {r['data']['titulo']}")
            
            if related:
                response += "\n\n💡 También podría interesarte:\n"
                response += "\n".join(f"• {r}" for r in related[:2])

        return {
            "answer": response,
            "confidence": float(best_match["score"])
        }

class BackendProcessor:
    def __init__(self, data):
        self.data = data
        self.cache = {}
        
    def process_query(self, query, context=None):
        """Procesa una consulta y retorna la respuesta más relevante"""
        try:
            # Normalizar la consulta
            query = query.lower().strip()
            
            # Verificar caché
            if query in self.cache:
                return self.cache[query]
            
            # Buscar en productos
            if any(word in query for word in ['producto', 'precio', 'talla', 'color']):
                response = self._search_products(query)
                if response:
                    self.cache[query] = response
                    return response
            
            # Buscar en ofertas
            if any(word in query for word in ['oferta', 'descuento', 'promoción']):
                response = self._search_offers(query)
                if response:
                    self.cache[query] = response
                    return response
            
            # Buscar en políticas
            if any(word in query for word in ['política', 'devolución', 'envío', 'garantía']):
                response = self._search_policies(query)
                if response:
                    self.cache[query] = response
                    return response
            
            # Fallback a FAQ
            response = self._search_faq(query)
            if response:
                self.cache[query] = response
                return response
                
            return {
                "answer": "Lo siento, no encontré información específica. ¿Podrías reformular tu pregunta? 🤔",
                "confidence": 0.3
            }
            
        except Exception as e:
            return {
                "answer": "Ocurrió un error procesando tu consulta. Por favor, intenta de nuevo.",
                "error": str(e),
                "confidence": 0.1
            }
    
    def _search_products(self, query):
        """Busca en el catálogo de productos"""
        productos = self.data.get('productos', [])
        matches = []
        
        # Buscar por palabras clave
        keywords = query.split()
        for producto in productos:
            score = 0
            for keyword in keywords:
                if keyword in producto['nombre'].lower():
                    score += 3
                if keyword in producto['descripcion'].lower():
                    score += 2
                if keyword in ' '.join(producto['etiquetas']).lower():
                    score += 1
            if score > 0:
                matches.append((score, producto))
        
        if matches:
            # Ordenar por relevancia
            matches.sort(reverse=True, key=lambda x: x[0])
            best_match = matches[0][1]
            
            # Formar respuesta
            response = f"{best_match['nombre']}: {best_match['descripcion']}\n"
            response += f"Precio: S/{best_match['precio']:.2f}\n"
            response += f"Tallas disponibles: {', '.join(best_match['tallas'])}\n"
            response += f"Colores: {', '.join(best_match['colores'])} 🎨"
            
            return {
                "answer": response,
                "confidence": min(0.9, matches[0][0] / len(keywords)),
                "product_id": best_match['id']
            }
        return None
    
    def _search_offers(self, query):
        """Busca en las ofertas actuales"""
        ofertas = self.data.get('ofertas_actuales', [])
        if not ofertas:
            return None
            
        response = "🏷️ Estas son nuestras ofertas actuales:\n\n"
        for oferta in ofertas:
            response += f"• {oferta['titulo']}\n"
            response += f"  {oferta['descripcion']}\n"
            response += f"  Válido: {oferta['validez']}\n\n"
        
        return {
            "answer": response.strip(),
            "confidence": 0.8
        }
    
    def _search_policies(self, query):
        """Busca en las políticas de la tienda"""
        politicas = self.data.get('politicas', [])
        matches = []
        
        keywords = query.split()
        for politica in politicas:
            score = 0
            for keyword in keywords:
                if keyword in politica['tipo'].lower():
                    score += 3
                if keyword in politica['descripcion'].lower():
                    score += 2
            if score > 0:
                matches.append((score, politica))
        
        if matches:
            matches.sort(reverse=True, key=lambda x: x[0])
            best_match = matches[0][1]
            
            response = f"📋 {best_match['tipo']}:\n{best_match['descripcion']}"
            
            if 'detalles' in best_match:
                response += "\n\nDetalles importantes:"
                for key, value in best_match['detalles'].items():
                    if isinstance(value, list):
                        response += f"\n• {key.title()}: {', '.join(value)}"
                    else:
                        response += f"\n• {key.title()}: {value}"
            
            return {
                "answer": response,
                "confidence": min(0.9, matches[0][0] / len(keywords))
            }
        return None
    
    def _search_faq(self, query):
        """Busca en las preguntas frecuentes"""
        faqs = self.data.get('faq', [])
        matches = []
        
        keywords = query.split()
        for faq in faqs:
            score = 0
            for keyword in keywords:
                if keyword in faq['pregunta'].lower():
                    score += 3
                if keyword in faq['respuesta'].lower():
                    score += 1
            if score > 0:
                matches.append((score, faq))
        
        if matches:
            matches.sort(reverse=True, key=lambda x: x[0])
            best_match = matches[0][1]
            
            return {
                "answer": best_match['respuesta'],
                "confidence": min(0.9, matches[0][0] / len(keywords))
            }
        return None

# Cargar el contexto al iniciar
try:
    context_data = {}
    for json_file in DATA_DIR.glob('*.json'):
        with open(json_file, 'r', encoding='utf-8') as f:
            context_data[json_file.stem] = json.load(f)
    
    # Inicializar procesadores
    intent_processor = IntentProcessor()
    context_processor = ContextProcessor(context_data)
except Exception as e:
    print(f"Error cargando archivos de contexto: {e}")
    context_data = {}