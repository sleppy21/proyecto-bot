"""
Procesador de intenciones del usuario para el Bot Asistente de Consultas
"""
import difflib
import logging
from typing import Dict, List, Any, Optional
from src.models.schemas import Intent

logger = logging.getLogger(__name__)

class IntentProcessor:
    """Procesa y detecta las intenciones del usuario"""
    
    INTENCIONES = {
        'saludo': {
            'patrones': [
                'hola', 'buenos días', 'buenas tardes', 'buenas noches',
                'hi', 'que tal', 'saludos', 'hey', 'buenas'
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
                'nos vemos', 'hasta pronto', 'adiós'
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
                'desea continuar', 'quiere continuar', 'sigue', 'más'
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
                'cuanto es', 'precios', 'cuánto', 'vale'
            ],
            'contexto_requerido': ['productos', 'ofertas'],
            'prioridad': 2
        },
        'consultaStock': {
            'patrones': [
                'hay', 'tienen', 'disponible', 'stock', 'queda', 'talla',
                'disponibilidad', 'existe', 'tengo'
            ],
            'contexto_requerido': ['productos'],
            'prioridad': 2
        },
        'consultaUbicacion': {
            'patrones': [
                'donde', 'ubicacion', 'direccion', 'tienda', 'local',
                'ubicación', 'dirección', 'encuentro'
            ],
            'contexto_requerido': ['tiendas'],
            'prioridad': 2
        },
        'consultaOfertas': {
            'patrones': [
                'ofertas', 'descuentos', 'promociones', 'oferta', 'descuento',
                'promoción', 'rebajas', 'liquidación', 'ver ofertas'
            ],
            'contexto_requerido': ['ofertas'],
            'prioridad': 2
        },
        'consultaHorarios': {
            'patrones': [
                'horario', 'horarios', 'cuando abren', 'cuando cierran',
                'atencion', 'atención', 'abierto', 'cerrado'
            ],
            'contexto_requerido': ['tiendas'],
            'prioridad': 2
        },
        'consultaDevoluciones': {
            'patrones': [
                'devolucion', 'devoluciones', 'cambio', 'cambios',
                'reembolso', 'garantia', 'garantía'
            ],
            'contexto_requerido': ['politicas'],
            'prioridad': 2
        }
    }

    def __init__(self):
        """Inicializa el procesador de intenciones"""
        self.stats = {
            'total_detections': 0,
            'successful_detections': 0,
            'by_intention': {}
        }
        
        # Inicializar estadísticas por intención
        for intencion in self.INTENCIONES.keys():
            self.stats['by_intention'][intencion] = 0

    def detectar_intencion(self, texto: str, umbral_minimo: float = 0.5) -> Optional[Intent]:
        """
        Detecta la intención del usuario basándose en el texto
        
        Args:
            texto: Texto del usuario
            umbral_minimo: Similitud mínima requerida para considerar una intención
            
        Returns:
            Intent object si se detecta una intención válida, None en caso contrario
        """
        try:
            texto_normalizado = self._normalizar_texto(texto)
            self.stats['total_detections'] += 1
            
            mejor_match = None
            max_similitud = 0

            for intencion, data in self.INTENCIONES.items():
                similitud = self._calcular_similitud_intencion(texto_normalizado, data['patrones'])
                
                # Aplicar boost basado en prioridad
                similitud_ajustada = similitud * (1 + (data.get('prioridad', 1) - 1) * 0.1)
                
                if similitud_ajustada > max_similitud and similitud_ajustada >= umbral_minimo:
                    max_similitud = similitud_ajustada
                    mejor_match = {
                        'intencion': intencion,
                        'similitud': similitud,  # Similitud original sin ajuste
                        'data': data
                    }

            if mejor_match:
                self.stats['successful_detections'] += 1
                self.stats['by_intention'][mejor_match['intencion']] += 1
                
                logger.debug(f"Intención detectada: {mejor_match['intencion']} "
                           f"(similitud: {mejor_match['similitud']:.2f})")
                
                return Intent(
                    intencion=mejor_match['intencion'],
                    similitud=mejor_match['similitud'],
                    data=mejor_match['data']
                )
            
            logger.debug(f"No se detectó intención válida para: '{texto[:50]}...'")
            return None
            
        except Exception as e:
            logger.error(f"Error detectando intención: {e}")
            return None

    def _normalizar_texto(self, texto: str) -> str:
        """Normaliza el texto para mejor comparación"""
        import re
        
        # Convertir a minúsculas
        texto = texto.lower().strip()
        
        # Remover caracteres especiales excepto espacios
        texto = re.sub(r'[^\w\s]', '', texto)
        
        # Normalizar espacios múltiples
        texto = re.sub(r'\s+', ' ', texto)
        
        return texto

    def _calcular_similitud_intencion(self, texto: str, patrones: List[str]) -> float:
        """Calcula la similitud entre el texto y los patrones de una intención"""
        max_similitud = 0
        
        for patron in patrones:
            patron_normalizado = self._normalizar_texto(patron)
            
            # Coincidencia exacta tiene máxima prioridad
            if patron_normalizado in texto:
                similitud = 1.0 if patron_normalizado == texto else 0.9
            else:
                # Usar difflib para calcular similitud
                similitud = difflib.SequenceMatcher(None, texto, patron_normalizado).ratio()
                
                # Boost si hay palabras en común
                texto_palabras = set(texto.split())
                patron_palabras = set(patron_normalizado.split())
                palabras_comunes = texto_palabras.intersection(patron_palabras)
                
                if palabras_comunes:
                    palabra_boost = len(palabras_comunes) / max(len(texto_palabras), len(patron_palabras))
                    similitud = min(1.0, similitud + palabra_boost * 0.3)
            
            max_similitud = max(max_similitud, similitud)
        
        return max_similitud

    def get_posibles_intenciones(self, texto: str, limite: int = 3) -> List[Dict[str, Any]]:
        """
        Obtiene las posibles intenciones ordenadas por similitud
        
        Args:
            texto: Texto del usuario
            limite: Número máximo de intenciones a retornar
            
        Returns:
            Lista de diccionarios con intenciones y sus similitudes
        """
        texto_normalizado = self._normalizar_texto(texto)
        intenciones_similitud = []
        
        for intencion, data in self.INTENCIONES.items():
            similitud = self._calcular_similitud_intencion(texto_normalizado, data['patrones'])
            
            if similitud > 0.2:  # Umbral mínimo para considerarla
                intenciones_similitud.append({
                    'intencion': intencion,
                    'similitud': similitud,
                    'descripcion': self._get_descripcion_intencion(intencion),
                    'requiere_contexto': 'contexto_requerido' in data
                })
        
        # Ordenar por similitud descendente
        intenciones_similitud.sort(key=lambda x: x['similitud'], reverse=True)
        
        return intenciones_similitud[:limite]

    def _get_descripcion_intencion(self, intencion: str) -> str:
        """Obtiene una descripción legible de la intención"""
        descripciones = {
            'saludo': 'Saludo inicial',
            'despedida': 'Despedida',
            'continuar': 'Continuar conversación',
            'consultaPrecio': 'Consulta sobre precios',
            'consultaStock': 'Consulta sobre disponibilidad',
            'consultaUbicacion': 'Consulta sobre ubicación',
            'consultaOfertas': 'Consulta sobre ofertas',
            'consultaHorarios': 'Consulta sobre horarios',
            'consultaDevoluciones': 'Consulta sobre devoluciones'
        }
        return descripciones.get(intencion, intencion)

    def get_stats(self) -> Dict[str, Any]:
        """Obtiene estadísticas del procesador de intenciones"""
        total = self.stats['total_detections']
        successful = self.stats['successful_detections']
        
        success_rate = (successful / total * 100) if total > 0 else 0
        
        return {
            'total_detections': total,
            'successful_detections': successful,
            'success_rate_percentage': round(success_rate, 2),
            'most_common_intentions': self._get_most_common_intentions(),
            'by_intention': dict(self.stats['by_intention'])
        }

    def _get_most_common_intentions(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Obtiene las intenciones más comunes"""
        intentions_sorted = sorted(
            self.stats['by_intention'].items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        return [
            {
                'intention': intention,
                'count': count,
                'description': self._get_descripcion_intencion(intention)
            }
            for intention, count in intentions_sorted[:limit]
            if count > 0
        ]