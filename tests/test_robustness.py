"""
Pruebas Unitarias de Robustez y Prevención de Fuga de Datos (Semana 6)
Ejecutar con: pytest tests/test_robustness.py
"""

import os
import tempfile
import pandas as pd

from src.data.preprocessing import (
    REQUIRED_COLUMNS_PERFIL,
    anonimizar_texto,
    cargar_csv_robusto,
    limpiar_para_modelo,
)
from src.models.baseline import KeywordBaselineClassifier
from src.models.hybrid import HybridCSClassifier
from src.models.zeroshot import ZeroShotNLIClassifier


def test_dato_en_blanco_y_nulo():
    """Ante un dato en blanco o None, el sistema avisa sin fallar ni inventar categoría."""
    for entrada in [None, "", "   ", float("nan")]:
        res_prep = limpiar_para_modelo(entrada)
        assert res_prep["es_valido"] is False

        clf_v2 = KeywordBaselineClassifier(
            config_path="configs/catalogo_v1.1.json", use_preprocessing=True
        )
        pred = clf_v2.predict_one(entrada)
        assert pred["requiere_revision"] is True
        assert pred["confianza"] == 0.0
        assert pred["categoria_operativa"] == "Otra / Revisión manual"


def test_limpieza_ruido_html_y_anonimizacion():
    """Elimina citas previas, firmas, HTML y anonimiza correos/teléfonos/cédulas."""
    correo_sucio = (
        "<p>Estimada Carolina, presentamos reclamo por lentitud.</p>\n"
        "Contactar a juan.perez@banco.ec o al 0991234567, RUC 1790012345001.\n"
        "Saludos cordiales,\nJuan Pérez\n"
        "--- Mensaje original ---\n> Texto citado anterior"
    )
    res = limpiar_para_modelo(correo_sucio)
    assert res["es_valido"] is True
    assert "<p>" not in res["texto_limpio"]
    assert "Texto citado anterior" not in res["texto_limpio"]
    assert "juan.perez@banco.ec" not in res["texto_limpio"]
    assert "[CORREO]" in res["texto_limpio"]
    assert "[TELEFONO]" in res["texto_limpio"]
    assert "[ID_FISCAL]" in res["texto_limpio"]


def test_formato_csv_distinto_y_esquema_invalido():
    """Acepta CSV con delimitador ',' alternativo y rechaza esquemas con columnas faltantes."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="utf-8") as tmp:
        tmp.write("id_mensaje,id_hilo,fecha\n1,H001,2026-11-01\n")
        ruta = tmp.name

    try:
        df, errores = cargar_csv_robusto(ruta, columnas_requeridas=REQUIRED_COLUMNS_PERFIL)
        assert df is None
        assert len(errores) == 1
        assert "Esquema inválido" in errores[0]
    finally:
        os.remove(ruta)


def test_clase_baja_confianza_derivada_a_revision_manual():
    """Una solicitud con confianza bajo el umbral calibrado se marca como 'Otra / Revisión manual'."""
    clf_v2 = KeywordBaselineClassifier(
        config_path="configs/catalogo_v1.1.json",
        use_preprocessing=True,
        umbral_revision=0.45,
    )
    pred = clf_v2.predict_one("Buenas tardes, enviamos la documentación solicitada la semana pasada.")
    assert pred["requiere_revision"] is True
    assert pred["categoria_operativa"] == "Otra / Revisión manual"


def test_zeroshot_entrada_vacia_sin_invocar_modelo():
    """El clasificador Zero-Shot no inventa resultados ante entrada vacía."""
    clf_zs = ZeroShotNLIClassifier(config_path="configs/catalogo_v1.1.json")
    pred = clf_zs.predict_one("   ")
    assert pred["requiere_revision"] is True
    assert pred["categoria_operativa"] == "Otra / Revisión manual"
    assert pred["confianza"] == 0.0


def test_hibrido_entrada_nula_y_baja_confianza():
    """El clasificador híbrido V3 maneja entradas nulas y deriva casos dudosos a revisión."""
    clf_h = HybridCSClassifier(
        nli_cache={
            "Favor revisar el adjunto.": {
                "zs_cat": "Renovación contractual",
                "zs_conf": 0.29,
                "zs_urg": "Media",
                "zs_urg_conf": 0.37,
            }
        }
    )
    pred_vacio = clf_h.predict_one(None)
    assert pred_vacio["requiere_revision"] is True
    assert pred_vacio["motor_usado"] == "robustez_entrada_invalida"

    pred_duda = clf_h.predict_one("Favor revisar el adjunto.")
    assert pred_duda["requiere_revision"] is True
    assert pred_duda["categoria_operativa"] == "Otra / Revisión manual"
