"""
Módulo de Modelo Baseline Léxico por Reglas de Coincidencia de Palabras Clave
Proyecto MIA - Maestría en Inteligencia Artificial Aplicada (UDLA)
Organización: Seteinfo del Ecuador C.A.
"""

import json
import re
import unicodedata
from typing import Dict, List, Tuple, Any

def normalizar_texto(texto: str) -> str:
    """Convierte a minúsculas, elimina tildes y caracteres especiales."""
    if not isinstance(texto, str):
        return ""
    texto = texto.lower()
    # Eliminar acentos/tildes
    texto = unicodedata.normalize('NFKD', texto).encode('ASCII', 'ignore').decode('utf-8')
    # Conservar solo caracteres alfanuméricos y espacios
    texto = re.sub(r'[^a-z0-9\s]', ' ', texto)
    texto = re.sub(r'\s+', ' ', texto).strip()
    return texto

class KeywordBaselineClassifier:
    """
    Clasificador por reglas de palabras clave (coincidencia léxica).
    Asigna la categoría con mayor número de coincidencias.
    Si no hay coincidencias (empate a 0), recurre a la clase mayoritaria.
    """
    def __init__(self, config_path: str = "configs/catalogo_v1.0.json", default_class: str = "Consulta funcional"):
        with open(config_path, "r", encoding="utf-8") as f:
            self.config = json.load(f)
        
        self.dimensiones = self.config.get("dimensiones", {})
        self.tg_config = self.dimensiones.get("tipo_de_gestion", {})
        self.urgencia_config = self.dimensiones.get("urgencia", {})
        self.default_class = default_class
        
        # Mapeo de categorías y léxicos normalizados
        self.lexicos_tg = {}
        for code, info in self.tg_config.items():
            nombre = info["nombre"]
            palabras = [normalizar_texto(p) for p in info.get("lexico_baseline", [])]
            self.lexicos_tg[nombre] = palabras

        self.lexicos_urgencia = {}
        for nivel, info in self.urgencia_config.items():
            self.lexicos_urgencia[nivel] = [normalizar_texto(p) for p in info.get("lexico", [])]

    def predict_one(self, texto: str) -> Dict[str, Any]:
        """Clasifica un texto individual tanto en tipo_de_gestion como en urgencia."""
        norm_texto = normalizar_texto(texto)
        conteo_tg = {cat: 0 for cat in self.lexicos_tg}
        
        # Conteo de ocurrencias de cada palabra clave
        for cat, palabras in self.lexicos_tg.items():
            for p in palabras:
                if re.search(r'\b' + re.escape(p) + r'\b', norm_texto):
                    conteo_tg[cat] += 1
                    
        max_coincidencias = max(conteo_tg.values()) if conteo_tg else 0
        
        if max_coincidencias > 0:
            # Tomar la categoría con mayor puntuación
            pred_tg = max(conteo_tg, key=conteo_tg.get)
            total_palabras = sum(conteo_tg.values())
            confianza = round(max_coincidencias / max(total_palabras, 1), 3)
        else:
            # Regla de clase mayoritaria
            pred_tg = self.default_class
            confianza = 0.200 # Confianza base por fallback

        # Clasificación de urgencia
        conteo_urgencia = {u: 0 for u in self.lexicos_urgencia}
        for u, palabras in self.lexicos_urgencia.items():
            for p in palabras:
                if re.search(r'\b' + re.escape(p) + r'\b', norm_texto):
                    conteo_urgencia[u] += 1
                    
        if conteo_urgencia["Alta"] > 0:
            pred_urgencia = "Alta"
        elif conteo_urgencia["Media"] > 0:
            pred_urgencia = "Media"
        else:
            pred_urgencia = "Baja"

        return {
            "categoria_predicha": pred_tg,
            "confianza": confianza,
            "coincidencias": conteo_tg,
            "urgencia_predicha": pred_urgencia
        }

    def predict(self, textos: List[str]) -> Tuple[List[str], List[float], List[str]]:
        """Predice listas de textos y retorna (categorias, confianzas, urgencias)."""
        categorias, confianzas, urgencias = [], [], []
        for t in textos:
            res = self.predict_one(t)
            categorias.append(res["categoria_predicha"])
            confianzas.append(res["confianza"])
            urgencias.append(res["urgencia_predicha"])
        return categorias, confianzas, urgencias
