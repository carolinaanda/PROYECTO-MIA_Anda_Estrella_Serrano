"""
Módulo de Clasificador Zero-Shot basado en Inferencia de Lenguaje Natural (NLI)
Proyecto MIA - Maestría en Inteligencia Artificial Aplicada (UDLA)
Organización: Seteinfo del Ecuador C.A.
"""

import json
from typing import Any, Dict, List, Optional, Tuple

from src.data.preprocessing import limpiar_para_modelo


class ZeroShotNLIClassifier:
    """
    Clasificador Zero-Shot basado en modelos multilingües NLI (mDeBERTa-v3-base-mnli-xnli).
    Usa descripciones en lenguaje natural del catálogo v1.1 y deriva casos de baja confianza
    a la bandeja de revisión manual ('Otra / Revisión manual').
    """

    def __init__(
        self,
        config_path: str = "configs/catalogo_v1.1.json",
        model_name: str = "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli",
        umbral_confianza: Optional[float] = None,
        device: int = -1,
    ):
        with open(config_path, "r", encoding="utf-8") as f:
            self.config = json.load(f)

        self.model_name = model_name
        self.etiqueta_revision = self.config.get(
            "etiqueta_revision_manual", "Otra / Revisión manual"
        )
        self.umbral_confianza = (
            umbral_confianza
            if umbral_confianza is not None
            else self.config.get("umbral_confianza_global_validado", 0.42)
        )
        self.plantilla_tg = self.config.get(
            "plantilla_hipotesis_tg",
            "Este correo electrónico de un cliente corporativo trata sobre: {}.",
        )
        self.plantilla_urgencia = self.config.get(
            "plantilla_hipotesis_urgencia",
            "El nivel de urgencia operativa de este correo es: {}.",
        )

        # Mapear hipótesis NLI -> nombre oficial de categoría
        self.tg_items = self.config["dimensiones"]["tipo_de_gestion"]
        self.hipotesis_a_categoria: Dict[str, str] = {}
        self.umbrales_por_categoria: Dict[str, float] = {}
        for _, info in self.tg_items.items():
            hip = info["hipotesis_nli"]
            nombre = info["nombre"]
            self.hipotesis_a_categoria[hip] = nombre
            self.umbrales_por_categoria[nombre] = info.get(
                "umbral_confianza_sugerido", self.umbral_confianza
            )

        self.urg_items = self.config["dimensiones"]["urgencia"]
        self.hipotesis_a_urgencia: Dict[str, str] = {
            info["hipotesis_nli"]: nivel for nivel, info in self.urg_items.items()
        }

        self._device = device
        self._pipeline = None

    def _get_pipeline(self):
        """Carga diferida del pipeline Hugging Face para agilizar importaciones y tests."""
        if self._pipeline is None:
            from transformers import pipeline

            self._pipeline = pipeline(
                "zero-shot-classification",
                model=self.model_name,
                device=self._device,
            )
        return self._pipeline

    def predict_one(
        self,
        texto: Any,
        umbral_override: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Clasifica una solicitud individual con limpieza, NLI y control de confianza."""
        prep = limpiar_para_modelo(texto)
        if not prep["es_valido"]:
            return {
                "categoria_predicha": self.etiqueta_revision,
                "categoria_operativa": self.etiqueta_revision,
                "confianza": 0.0,
                "scores_categorias": {},
                "urgencia_predicha": "Revision_Requerida",
                "confianza_urgencia": 0.0,
                "requiere_revision": True,
                "motivo_robustez": prep["motivo"],
            }

        clf = self._get_pipeline()
        texto_limpio = prep["texto_limpio"]

        # 1. Clasificación de Tipo de Gestión
        hipotesis_tg = list(self.hipotesis_a_categoria.keys())
        res_tg = clf(
            texto_limpio,
            candidate_labels=hipotesis_tg,
            hypothesis_template=self.plantilla_tg,
            multi_label=False,
        )
        scores_tg = {
            self.hipotesis_a_categoria[lbl]: round(float(score), 4)
            for lbl, score in zip(res_tg["labels"], res_tg["scores"])
        }
        top_cat = self.hipotesis_a_categoria[res_tg["labels"][0]]
        top_score = round(float(res_tg["scores"][0]), 4)

        umbral_aplicado = (
            umbral_override
            if umbral_override is not None
            else self.umbrales_por_categoria.get(top_cat, self.umbral_confianza)
        )
        requiere_revision = top_score < umbral_aplicado
        cat_operativa = self.etiqueta_revision if requiere_revision else top_cat

        # 2. Clasificación de Urgencia
        hipotesis_urg = list(self.hipotesis_a_urgencia.keys())
        res_urg = clf(
            texto_limpio,
            candidate_labels=hipotesis_urg,
            hypothesis_template=self.plantilla_urgencia,
            multi_label=False,
        )
        top_urg = self.hipotesis_a_urgencia[res_urg["labels"][0]]
        top_urg_score = round(float(res_urg["scores"][0]), 4)

        return {
            "categoria_predicha": top_cat,
            "categoria_operativa": cat_operativa,
            "confianza": top_score,
            "scores_categorias": scores_tg,
            "urgencia_predicha": top_urg,
            "confianza_urgencia": top_urg_score,
            "requiere_revision": requiere_revision,
            "motivo_robustez": "ok",
        }

    def predict_batch(
        self,
        textos: List[Any],
        umbral_override: Optional[float] = None,
        batch_size: int = 8,
    ) -> List[Dict[str, Any]]:
        """Clasifica un lote de textos por lotes (batch) con manejo robusto de vacíos."""
        preps = [limpiar_para_modelo(t) for t in textos]
        resultados: List[Optional[Dict[str, Any]]] = [None] * len(textos)
        indices_validos = [i for i, p in enumerate(preps) if p["es_valido"]]

        for i, p in enumerate(preps):
            if not p["es_valido"]:
                resultados[i] = {
                    "categoria_predicha": self.etiqueta_revision,
                    "categoria_operativa": self.etiqueta_revision,
                    "confianza": 0.0,
                    "scores_categorias": {},
                    "urgencia_predicha": "Revision_Requerida",
                    "confianza_urgencia": 0.0,
                    "requiere_revision": True,
                    "motivo_robustez": p["motivo"],
                }

        if not indices_validos:
            return resultados  # type: ignore

        clf = self._get_pipeline()
        textos_validos = [preps[i]["texto_limpio"] for i in indices_validos]

        hipotesis_tg = list(self.hipotesis_a_categoria.keys())
        res_tg_list = clf(
            textos_validos,
            candidate_labels=hipotesis_tg,
            hypothesis_template=self.plantilla_tg,
            multi_label=False,
            batch_size=batch_size,
        )
        if isinstance(res_tg_list, dict):
            res_tg_list = [res_tg_list]

        hipotesis_urg = list(self.hipotesis_a_urgencia.keys())
        res_urg_list = clf(
            textos_validos,
            candidate_labels=hipotesis_urg,
            hypothesis_template=self.plantilla_urgencia,
            multi_label=False,
            batch_size=batch_size,
        )
        if isinstance(res_urg_list, dict):
            res_urg_list = [res_urg_list]

        for idx_original, res_tg, res_urg in zip(indices_validos, res_tg_list, res_urg_list):
            scores_tg = {
                self.hipotesis_a_categoria[lbl]: round(float(score), 4)
                for lbl, score in zip(res_tg["labels"], res_tg["scores"])
            }
            top_cat = self.hipotesis_a_categoria[res_tg["labels"][0]]
            top_score = round(float(res_tg["scores"][0]), 4)

            umbral_aplicado = (
                umbral_override
                if umbral_override is not None
                else self.umbrales_por_categoria.get(top_cat, self.umbral_confianza)
            )
            requiere_revision = top_score < umbral_aplicado
            cat_operativa = self.etiqueta_revision if requiere_revision else top_cat

            top_urg = self.hipotesis_a_urgencia[res_urg["labels"][0]]
            top_urg_score = round(float(res_urg["scores"][0]), 4)

            resultados[idx_original] = {
                "categoria_predicha": top_cat,
                "categoria_operativa": cat_operativa,
                "confianza": top_score,
                "scores_categorias": scores_tg,
                "urgencia_predicha": top_urg,
                "confianza_urgencia": top_urg_score,
                "requiere_revision": requiere_revision,
                "motivo_robustez": "ok",
            }

        return resultados  # type: ignore
