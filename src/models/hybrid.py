"""
Módulo de Clasificador Híbrido Calibrado (Reglas Léxicas + Respaldo Zero-Shot NLI)
Proyecto MIA - Maestría en Inteligencia Artificial Aplicada (UDLA)
Organización: Seteinfo del Ecuador C.A.
"""

from typing import Any, Dict, List, Optional

from src.data.preprocessing import limpiar_para_modelo
from src.models.baseline import KeywordBaselineClassifier
from src.models.zeroshot import ZeroShotNLIClassifier


class HybridCSClassifier:
    """
    Arquitectura híbrida V3:
    1. Preprocesa y anonimiza la entrada validando robustez.
    2. Aplica reglas léxicas determinísticas para casos explícitos de alta precisión.
    3. Delega al modelo Zero-Shot NLI (mDeBERTa-v3) los correos sin coincidencia léxica
       y la detección semántica de urgencia crítica sobre umbral calibrado en validación.
    4. Deriva casos por debajo del umbral de confianza a 'Otra / Revisión manual'.
    """

    def __init__(
        self,
        config_lexico_path: str = "configs/catalogo_v1.0.json",
        config_nli_path: str = "configs/catalogo_v1.1.json",
        umbral_revision: float = 0.45,
        umbral_urgencia_nli: float = 0.90,
        nli_cache: Optional[Dict[str, Dict[str, Any]]] = None,
    ):
        self.lexico = KeywordBaselineClassifier(
            config_path=config_lexico_path,
            use_preprocessing=True,
            umbral_revision=umbral_revision,
        )
        self.nli = ZeroShotNLIClassifier(
            config_path=config_nli_path,
            umbral_confianza=umbral_revision,
        )
        self.umbral_revision = umbral_revision
        self.umbral_urgencia_nli = umbral_urgencia_nli
        self.nli_cache = nli_cache or {}
        self.etiqueta_revision = "Otra / Revisión manual"

    def predict_one(self, texto: Any) -> Dict[str, Any]:
        """Clasifica una solicitud individual combinando reglas léxicas, NLI y umbral."""
        prep = limpiar_para_modelo(texto)
        if not prep["es_valido"]:
            return {
                "categoria_predicha": self.etiqueta_revision,
                "categoria_operativa": self.etiqueta_revision,
                "confianza": 0.0,
                "urgencia_predicha": "Revision_Requerida",
                "requiere_revision": True,
                "motor_usado": "robustez_entrada_invalida",
                "motivo_robustez": prep["motivo"],
            }

        res_lex = self.lexico.predict_one(texto)

        if isinstance(texto, str) and texto in self.nli_cache:
            res_nli = self.nli_cache[texto]
        else:
            res_nli = self.nli.predict_one(texto, umbral_override=0.0)

        # Decisión de categoría: si el léxico cae en fallback (sin coincidencias), usar NLI
        if res_lex["confianza"] <= 0.2:
            cat_pred = res_nli.get("categoria_predicha", res_nli.get("zs_cat"))
            conf = float(res_nli.get("confianza", res_nli.get("zs_conf", 0.0)))
            motor = "zeroshot_nli"
        else:
            cat_pred = res_lex["categoria_predicha"]
            conf = float(res_lex["confianza"])
            motor = "reglas_lexicas"

        requiere_revision = conf < self.umbral_revision
        cat_operativa = self.etiqueta_revision if requiere_revision else cat_pred

        # Decisión de urgencia: léxico Alta o confirmación semántica NLI de alta confianza
        urg_nli = res_nli.get("urgencia_predicha", res_nli.get("zs_urg"))
        urg_nli_conf = float(res_nli.get("confianza_urgencia", res_nli.get("zs_urg_conf", 0.0)))

        if res_lex["urgencia_predicha"] == "Alta" or (
            urg_nli == "Alta" and urg_nli_conf >= self.umbral_urgencia_nli
        ):
            urg_pred = "Alta"
        else:
            urg_pred = res_lex["urgencia_predicha"]

        return {
            "categoria_predicha": cat_pred,
            "categoria_operativa": cat_operativa,
            "confianza": round(conf, 4),
            "urgencia_predicha": urg_pred,
            "requiere_revision": requiere_revision,
            "motor_usado": motor,
            "motivo_robustez": "ok",
        }

    def predict(self, textos: List[Any]) -> List[Dict[str, Any]]:
        """Clasifica una lista de solicitudes."""
        return [self.predict_one(t) for t in textos]
