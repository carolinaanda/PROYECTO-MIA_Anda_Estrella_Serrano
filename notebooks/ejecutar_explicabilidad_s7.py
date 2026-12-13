"""
Script de Explicabilidad (SHAP + LIME + Contrafactual + Auditoría Ética/Sesgos) - Semana 7
Proyecto MIA - Maestría en Inteligencia Artificial Aplicada (UDLA)
"""

import json
import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

WORKSPACE_ROOT = r"C:\Users\CarolinaAnda\Desktop\OneDrive_2026-11-26\PROYECTO MIA_Anda_Estrella_Serrano"
sys.path.insert(0, WORKSPACE_ROOT)

from src.data.preprocessing import normalizar_texto
from src.evaluation.explainability import (
    CATEGORIAS_OFICIALES,
    auditar_equidad_por_segmento,
    calcular_shap_global_y_local,
    entrenar_surrogado_shap,
    explicar_con_lime,
)
from src.models.zeroshot import ZeroShotNLIClassifier

DATA_S6_PATH = os.path.join(WORKSPACE_ROOT, "data", "processed", "evaluacion_comparativa_s6.csv")
REPORTS_DIR = os.path.join(WORKSPACE_ROOT, "reports")
FIGURES_DIR = os.path.join(REPORTS_DIR, "figures")
os.makedirs(FIGURES_DIR, exist_ok=True)


def main():
    print("=== ANÁLISIS DE INTERPRETABILIDAD Y AUDITORÍA ÉTICA (SEMANA 7) ===")
    df = pd.read_csv(DATA_S6_PATH, sep=";")
    df_test = df[df["conjunto"] == "Prueba (Test)"].reset_index(drop=True)

    # 1. SHAP Global y Local sobre V3_Hibrido_Calibrado (vía surrogado lineal de alta fidelidad)
    vec, clf_surr, fidelidad = entrenar_surrogado_shap(df_test, col_texto="texto", col_target="v3_cat")
    print(f"Fidelidad del surrogado SHAP respecto a V3 en Prueba (n=150): {fidelidad:.4f}")

    # Localizar índices de REQ_0054 (Escalamiento rescatado) y REQ_0081 (Caso límite / atajo)
    idx_54 = int(df_test[df_test["id_solicitud"] == "REQ_0054"].index[0])
    idx_81 = int(df_test[df_test["id_solicitud"] == "REQ_0081"].index[0])

    shap_res = calcular_shap_global_y_local(df_test, vec, clf_surr, [idx_54, idx_81], clase_objetivo="Escalamiento")
    print("\nTop 10 variables SHAP globales (V3):")
    for item in shap_res["global_ranking"]:
        print(f"  {item['variable']:25s} -> {item['importancia_shap']:.4f}")

    # 2. LIME Local REAL sobre Zero-Shot mDeBERTa-v3 (y comparación con SHAP)
    print("\nEjecutando LIME local sobre mDeBERTa-v3 para REQ_0054 y REQ_0081...")
    clf_nli = ZeroShotNLIClassifier(config_path=os.path.join(WORKSPACE_ROOT, "configs", "catalogo_v1.1.json"))
    hipotesis = list(clf_nli.hipotesis_a_categoria.keys())

    def predict_proba_nli(textos_lista):
        pipe = clf_nli._get_pipeline()
        out = pipe(
            textos_lista,
            candidate_labels=hipotesis,
            hypothesis_template=clf_nli.plantilla_tg,
            multi_label=False,
            batch_size=16,
        )
        if isinstance(out, dict):
            out = [out]
        probs = np.zeros((len(out), len(CATEGORIAS_OFICIALES)))
        for i, r in enumerate(out):
            mapa = {clf_nli.hipotesis_a_categoria[lbl]: sc for lbl, sc in zip(r["labels"], r["scores"])}
            for j, cat in enumerate(CATEGORIAS_OFICIALES):
                probs[i, j] = mapa.get(cat, 0.0)
        return probs

    lime_54 = explicar_con_lime(df_test.loc[idx_54, "texto"], predict_proba_nli, num_features=6, num_samples=25)
    lime_81 = explicar_con_lime(df_test.loc[idx_81, "texto"], predict_proba_nli, num_features=6, num_samples=25)
    print("LIME REQ_0054:", lime_54)
    print("LIME REQ_0081:", lime_81)

    # 3. Análisis Contrafactual ("¿Y ahora qué hago?" + Verificación del atajo en REQ_0081)
    texto_81_orig = df_test.loc[idx_81, "texto"]
    texto_81_sin_atajo = "Quisiéramos conocer los valores aproximados considerando nuevos canales."
    texto_81_contrafactual = "Quisiéramos conocer una cotización aproximada para el siguiente trimestre considerando nuevos canales."

    probs_81 = predict_proba_nli([texto_81_orig, texto_81_sin_atajo, texto_81_contrafactual])
    contrafactual = {
        "original": {"texto": texto_81_orig, "probs": dict(zip(CATEGORIAS_OFICIALES, np.round(probs_81[0], 4)))},
        "sin_atajo_trimestre": {"texto": texto_81_sin_atajo, "probs": dict(zip(CATEGORIAS_OFICIALES, np.round(probs_81[1], 4)))},
        "cambio_cotizacion": {"texto": texto_81_contrafactual, "probs": dict(zip(CATEGORIAS_OFICIALES, np.round(probs_81[2], 4)))},
    }
    print("\nContrafactual REQ_0081:")
    for k, v in contrafactual.items():
        top_c = max(v["probs"], key=v["probs"].get)
        print(f"  {k}: {top_c} ({v['probs'][top_c]:.4f}) | Propuesta={v['probs']['Solicitud de propuesta']:.4f}")

    # 4. Auditoría de Sesgo / Equidad por Segmento de Cliente + Prueba de Ablación de Variable Corta/Cortesía
    equidad = auditar_equidad_por_segmento(df_test)
    print("\nAuditoría de Equidad por Segmento:", equidad)

    # 5. Guardar JSON consolidado de Semana 7
    resultados_s7 = {
        "fidelidad_surrogado_shap": fidelidad,
        "shap_global_top10": shap_res["global_ranking"],
        "shap_casos_locales": shap_res["casos_locales"],
        "lime_casos_locales": {"REQ_0054": lime_54, "REQ_0081": lime_81},
        "analisis_contrafactual_REQ_0081": contrafactual,
        "auditoria_equidad_segmentos": equidad,
    }
    json_s7 = os.path.join(REPORTS_DIR, "resultados_explicabilidad_s7.json")
    with open(json_s7, "w", encoding="utf-8") as f:
        json.dump(resultados_s7, f, indent=2, ensure_ascii=False)

    # 6. Figuras APA 7 en alta resolución (300 DPI)
    plt.rcParams["font.sans-serif"] = "Arial"
    plt.rcParams["font.family"] = "sans-serif"

    # Figura 1 S7: Panel doble -> SHAP Global (Top 8 tokens) + LIME Local REQ_0054
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 4.2), dpi=300)

    top8 = shap_res["global_ranking"][:8][::-1]
    vars_g = [x["variable"] for x in top8]
    vals_g = [x["importancia_shap"] for x in top8]
    ax1.barh(vars_g, vals_g, color="#2E6B9E", edgecolor="#1A3C5A")
    for idx_b, val_b in enumerate(vals_g):
        ax1.text(val_b + 0.004, idx_b, f"{val_b:.3f}", va="center", fontsize=7.8, fontweight="bold")
    ax1.set_title("A. SHAP Global: Importancia Media (|SHAP|)", fontsize=9.5, fontweight="bold", loc="left")
    ax1.set_xlabel("Contribución media al modelo V3", fontsize=8.5, fontweight="bold")
    ax1.set_xlim(0, max(vals_g) * 1.22)
    ax1.grid(axis="x", linestyle=":", alpha=0.6)

    lime_items = lime_54[::-1]
    toks_l = [x[0] for x in lime_items]
    weights_l = [x[1] for x in lime_items]
    colors_l = ["#2A9D8F" if w >= 0 else "#D0021B" for w in weights_l]
    ax2.barh(toks_l, weights_l, color=colors_l, edgecolor="#222222", linewidth=0.5)
    ax2.axvline(0, color="#333333", linewidth=1)
    ax2.set_title("B. LIME Local: Caso REQ_0054 (Escalamiento)", fontsize=9.5, fontweight="bold", loc="left")
    ax2.set_xlabel("Peso local (+ apoya Escalamiento / - en contra)", fontsize=8.5, fontweight="bold")
    ax2.grid(axis="x", linestyle=":", alpha=0.6)

    fig.suptitle(
        "Figura 1\nExplicabilidad Global (SHAP) y Local (LIME) del Clasificador Híbrido V3 en Prueba (n = 150)",
        fontsize=10.5, fontweight="bold", x=0.02, ha="left", y=1.03
    )
    plt.tight_layout()
    fig1_s7 = os.path.join(FIGURES_DIR, "figura1_s7_shap_lime.png")
    plt.savefig(fig1_s7, dpi=300, bbox_inches="tight")
    plt.close()

    # Figura 2 S7: Auditoría de Equidad por Segmento de Cliente (Top-5 vs Resto)
    segs = list(equidad["segmentos"].keys())
    f1_segs = [equidad["segmentos"][s]["f1_macro"] for s in segs]
    rec_segs = [equidad["segmentos"][s]["recall_escalamiento"] for s in segs]

    fig, ax = plt.subplots(figsize=(7.2, 3.8), dpi=300)
    x = np.arange(len(segs))
    w = 0.30
    b1 = ax.bar(x - w / 2, f1_segs, w, label="Macro F1-Score", color="#2E6B9E", edgecolor="#222222")
    b2 = ax.bar(x + w / 2, rec_segs, w, label="Recall Escalamiento", color="#2A9D8F", edgecolor="#222222")
    for b in list(b1) + list(b2):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.02, f"{b.get_height():.3f}", ha="center", fontsize=8.5, fontweight="bold")

    ax.axhline(y=0.70, color="#B22222", linestyle="--", linewidth=1.2, label="Meta Control (0.70)")
    ax.set_xticks(x)
    ax.set_xticklabels(segs, fontsize=9, fontweight="bold")
    ax.set_ylim(0, 1.18)
    ax.set_ylabel("Puntuación en Prueba (n = 150)", fontsize=9, fontweight="bold")
    ax.set_title(
        f"Figura 2\nAuditoría de Equidad por Segmento de Cuenta (Brecha Macro F1 = {equidad['brecha_f1_macro']:.3f})",
        fontsize=10, fontweight="bold", loc="left", pad=10
    )
    ax.legend(loc="lower right", fontsize=8, frameon=True)
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    plt.tight_layout()
    fig2_s7 = os.path.join(FIGURES_DIR, "figura2_s7_equidad_segmentos.png")
    plt.savefig(fig2_s7, dpi=300, bbox_inches="tight")
    plt.close()

    print(f"\nEvidencias S7 guardadas en:\n- {json_s7}\n- {fig1_s7}\n- {fig2_s7}")


if __name__ == "__main__":
    main()
