"""
Módulo de Modelo Baseline Léxico por Reglas de Coincidencia de Palabras Clave
Proyecto MIA - Maestría en Inteligencia Artificial Aplicada (UDLA)
Organización: Seteinfo del Ecuador C.A.
"""

import json
import re
from typing import Any, Dict, List, Optional, Tuple

from src.data.preprocessing import limpiar_para_modelo, normalizar_texto


class KeywordBaselineClassifier:
    """
    Clasificador por reglas de palabras clave (coincidencia léxica).
    Asigna la categoría con mayor número de coincidencias.
    Si no hay coincidencias (empate a 0), recurre a la clase mayoritaria o a revisión manual.
    """

    def __init__(
        self,
        config_path: str = "configs/catalogo_v1.0.json",
        default_class: str = "Consulta funcional",
        use_preprocessing: bool = False,
        umbral_revision: Optional[float] = None,
    ):
        with open(config_path, "r", encoding="utf-8") as f:
            self.config = json.load(f)

        self.dimensiones = self.config.get("dimensiones", {})
        self.tg_config = self.dimensiones.get("tipo_de_gestion", {})
        self.urgencia_config = self.dimensiones.get("urgencia", {})
        self.default_class = default_class
        self.use_preprocessing = use_preprocessing
        self.umbral_revision = umbral_revision
        self.etiqueta_revision = self.config.get(
            "etiqueta_revision_manual", "Otra / Revisión manual"
        )

        self.lexicos_tg: Dict[str, List[str]] = {}
        for _, info in self.tg_config.items():
            nombre = info["nombre"]
            palabras = [normalizar_texto(p) for p in info.get("lexico_baseline", [])]
            self.lexicos_tg[nombre] = [p for p in palabras if p]

        self.lexicos_urgencia: Dict[str, List[str]] = {}
        for nivel, info in self.urgencia_config.items():
            self.lexicos_urgencia[nivel] = [
                normalizar_texto(p) for p in info.get("lexico", []) if normalizar_texto(p)
            ]

    def predict_one(self, texto: Any) -> Dict[str, Any]:
        """Clasifica un texto individual en tipo_de_gestion y urgencia, con control de robustez."""
        if self.use_preprocessing:
            prep = limpiar_para_modelo(texto)
            if not prep["es_valido"]:
                return {
                    "categoria_predicha": self.etiqueta_revision,
                    "categoria_operativa": self.etiqueta_revision,
                    "confianza": 0.0,
                    "coincidencias": {cat: 0 for cat in self.lexicos_tg},
                    "urgencia_predicha": "Revision_Requerida",
                    "requiere_revision": True,
                    "motivo_robustez": prep["motivo"],
                }
            texto_procesado = prep["texto_limpio"]
        else:
            texto_procesado = texto if isinstance(texto, str) else ""

        norm_texto = normalizar_texto(texto_procesado)
        conteo_tg = {cat: 0 for cat in self.lexicos_tg}

        for cat, palabras in self.lexicos_tg.items():
            for p in palabras:
                if re.search(r"\b" + re.escape(p) + r"\b", norm_texto):
                    conteo_tg[cat] += 1

        max_coincidencias = max(conteo_tg.values()) if conteo_tg else 0

        if max_coincidencias > 0:
            pred_tg = max(conteo_tg, key=conteo_tg.get)
            total_palabras = sum(conteo_tg.values())
            confianza = round(max_coincidencias / max(total_palabras, 1), 3)
        else:
            pred_tg = self.default_class
            confianza = 0.200

        requiere_revision = (
            self.umbral_revision is not None and confianza < self.umbral_revision
        )
        cat_operativa = self.etiqueta_revision if requiere_revision else pred_tg

        conteo_urgencia = {u: 0 for u in self.lexicos_urgencia}
        for u, palabras in self.lexicos_urgencia.items():
            for p in palabras:
                if re.search(r"\b" + re.escape(p) + r"\b", norm_texto):
                    conteo_urgencia[u] += 1

        if conteo_urgencia.get("Alta", 0) > 0:
            pred_urgencia = "Alta"
        elif conteo_urgencia.get("Media", 0) > 0:
            pred_urgencia = "Media"
        else:
            pred_urgencia = "Baja"

        return {
            "categoria_predicha": pred_tg,
            "categoria_operativa": cat_operativa,
            "confianza": confianza,
            "coincidencias": conteo_tg,
            "urgencia_predicha": pred_urgencia,
            "requiere_revision": requiere_revision,
            "motivo_robustez": "ok",
        }

    def predict(self, textos: List[Any]) -> Tuple[List[str], List[float], List[str]]:
        """Predice listas de textos y retorna (categorias, confianzas, urgencias)."""
        categorias, confianzas, urgencias = [], [], []
        for t in textos:
            res = self.predict_one(t)
            categorias.append(res["categoria_predicha"])
            confianzas.append(res["confianza"])
            urgencias.append(res["urgencia_predicha"])
        return categorias, confianzas, urgencias
