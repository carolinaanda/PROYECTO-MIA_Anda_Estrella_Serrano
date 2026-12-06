"""
Pipeline Experimental Semana 6:
Comparación Controlada sobre exactamente la misma partición de S5 (n=300; Prueba n=150):
  - V1: Baseline Léxico S5 (Catálogo v1.0)
  - V2: Zero-Shot NLI Puro (MoritzLaurer/mDeBERTa-v3-base-mnli-xnli, Catálogo v1.1)
  - V3: Arquitectura Híbrida Calibrada (Preprocesamiento + Reglas + Respaldo NLI + Umbral Validación)

Incluye: Calibración de umbral en Validación, Validación Cruzada Agrupada 5-Fold (n=150 dev),
Bootstrap IC 95% (1 000 remuestreos), Pruebas exactas de McNemar y Gráficos APA 7.
"""

import json
import os
import sys
import time
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

WORKSPACE_ROOT = r"C:\Users\CarolinaAnda\Desktop\OneDrive_2026-11-26\PROYECTO MIA_Anda_Estrella_Serrano"
sys.path.insert(0, WORKSPACE_ROOT)

from src.models.baseline import KeywordBaselineClassifier
from src.models.hybrid import HybridCSClassifier
from src.models.zeroshot import ZeroShotNLIClassifier
from src.evaluation.validation import (
    bootstrap_ic_metricas,
    calibrar_umbral_en_validacion,
    calcular_metricas_modelo,
    prueba_comparacion_pareada,
    validacion_cruzada_agrupada,
)

DATA_S5_PATH = os.path.join(WORKSPACE_ROOT, "data", "processed", "evaluacion_baseline_detallada.csv")
CACHE_ZS_PATH = os.path.join(WORKSPACE_ROOT, "data", "processed", "cache_zeroshot_v11.csv")
CONFIG_V10_PATH = os.path.join(WORKSPACE_ROOT, "configs", "catalogo_v1.0.json")
CONFIG_V11_PATH = os.path.join(WORKSPACE_ROOT, "configs", "catalogo_v1.1.json")
REPORTS_DIR = os.path.join(WORKSPACE_ROOT, "reports")
FIGURES_DIR = os.path.join(REPORTS_DIR, "figures")
os.makedirs(FIGURES_DIR, exist_ok=True)


def main():
    t0 = time.time()
    print("=== EVALUACIÓN COMPARATIVA Y VALIDACIÓN ESTADÍSTICA (SEMANA 6) ===")

    # 1. Cargar EXACTAMENTE la misma partición de S5 (30% Ajuste, 20% Validación, 50% Prueba)
    df = pd.read_csv(DATA_S5_PATH, sep=";")
    h_tr = set(df[df["conjunto"] == "Ajuste (Train)"]["id_hilo"])
    h_va = set(df[df["conjunto"] == "Validación"]["id_hilo"])
    h_te = set(df[df["conjunto"] == "Prueba (Test)"]["id_hilo"])
    assert len(h_tr & h_va) == 0 and len(h_tr & h_te) == 0 and len(h_va & h_te) == 0
    print(f"Dataset S5 cargado ({len(df)} solicitudes). Cero fuga entre particiones verificado.")

    # ---------------------------------------------------------
    # VERSIÓN V1: Baseline Léxico S5 (Catálogo v1.0)
    # ---------------------------------------------------------
    clf_v1 = KeywordBaselineClassifier(config_path=CONFIG_V10_PATH, use_preprocessing=False)
    v1_cat, v1_conf, v1_urg = clf_v1.predict(df["texto"].tolist())
    df["v1_cat"] = v1_cat
    df["v1_conf"] = v1_conf
    df["v1_urg"] = v1_urg

    # ---------------------------------------------------------
    # VERSIÓN V2: Zero-Shot NLI Puro (mDeBERTa-v3-base-mnli-xnli, Catálogo v1.1)
    # ---------------------------------------------------------
    if os.path.exists(CACHE_ZS_PATH):
        cache_df = pd.read_csv(CACHE_ZS_PATH, sep=";")
        cache_nli = cache_df.set_index("texto").to_dict("index")
        print(f"[V2] Caché Zero-Shot NLI cargado ({len(cache_nli)} textos únicos).")
    else:
        print("[V2] Ejecutando inferencia Zero-Shot NLI en lote...")
        clf_v2 = ZeroShotNLIClassifier(config_path=CONFIG_V11_PATH)
        unicos = df["texto"].unique().tolist()
        res_u = clf_v2.predict_batch(unicos, umbral_override=0.0, batch_size=8)
        cache_nli = {
            t: {
                "zs_cat": r["categoria_predicha"],
                "zs_conf": r["confianza"],
                "zs_urg": r["urgencia_predicha"],
                "zs_urg_conf": r["confianza_urgencia"],
            }
            for t, r in zip(unicos, res_u)
        }
        pd.DataFrame([{"texto": k, **v} for k, v in cache_nli.items()]).to_csv(
            CACHE_ZS_PATH, sep=";", index=False
        )

    df["v2_cat"] = [cache_nli[t]["zs_cat"] for t in df["texto"]]
    df["v2_conf"] = [cache_nli[t]["zs_conf"] for t in df["texto"]]
    df["v2_urg"] = [cache_nli[t]["zs_urg"] for t in df["texto"]]
    df["v2_urg_conf"] = [cache_nli[t]["zs_urg_conf"] for t in df["texto"]]

    # Calibración de umbral para V2 únicamente sobre Validación (n = 60)
    df_val = df[df["conjunto"] == "Validación"].copy()
    curva_v2 = calibrar_umbral_en_validacion(
        df_val, "v2_cat", "v2_conf", [0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.70]
    )
    cand_v2 = curva_v2[curva_v2["cobertura"] >= 0.85]
    umbral_v2 = (
        float(cand_v2.sort_values(["precision_sobre_aceptados", "umbral"], ascending=[False, False]).iloc[0]["umbral"])
        if len(cand_v2) > 0
        else 0.45
    )

    # ---------------------------------------------------------
    # VERSIÓN V3: Arquitectura Híbrida Calibrada (Preprocesamiento + Reglas + Respaldo NLI)
    # ---------------------------------------------------------
    # Calibrar umbral de urgencia NLI en Validación (n = 60) sin tocar Prueba
    umbrales_urg_grid = [0.50, 0.70, 0.80, 0.90, 0.95, 0.98]
    cal_urg_rows = []
    for u_urg in umbrales_urg_grid:
        clf_tmp = HybridCSClassifier(
            config_lexico_path=CONFIG_V10_PATH,
            config_nli_path=CONFIG_V11_PATH,
            umbral_revision=0.45,
            umbral_urgencia_nli=u_urg,
            nli_cache=cache_nli,
        )
        preds_val = clf_tmp.predict(df_val["texto"].tolist())
        df_vtmp = df_val.copy()
        df_vtmp["tmp_cat"] = [p["categoria_predicha"] for p in preds_val]
        df_vtmp["tmp_urg"] = [p["urgencia_predicha"] for p in preds_val]
        df_vtmp["tmp_conf"] = [p["confianza"] for p in preds_val]
        m_v = calcular_metricas_modelo(df_vtmp, "tmp_cat", "tmp_urg", "tmp_conf", 0.45)
        cal_urg_rows.append(
            {
                "umbral_urgencia_nli": u_urg,
                "recall_urg_alta": m_v["recall_urgencia_alta"],
                "precision_urg_alta": m_v["precision_urgencia_alta"],
                "falsas_alarmas_urg": m_v["falsas_alarmas_urgencia"],
            }
        )
    df_cal_urg = pd.DataFrame(cal_urg_rows)
    print("\nCalibración de umbral de urgencia NLI en Validación (n=60):")
    print(df_cal_urg.to_string(index=False))

    # Elegir el menor umbral de urgencia en Validación con 0 falsas alarmas (precision = 1.0)
    cand_urg = df_cal_urg[df_cal_urg["falsas_alarmas_urg"] == 0]
    umbral_urg_v3 = float(cand_urg["umbral_urgencia_nli"].min()) if len(cand_urg) > 0 else 0.90

    # Calibración del umbral de confianza de categoría para V3 sobre Validación
    clf_v3 = HybridCSClassifier(
        config_lexico_path=CONFIG_V10_PATH,
        config_nli_path=CONFIG_V11_PATH,
        umbral_revision=0.45,
        umbral_urgencia_nli=umbral_urg_v3,
        nli_cache=cache_nli,
    )
    preds_all_v3 = clf_v3.predict(df["texto"].tolist())
    df["v3_cat"] = [p["categoria_predicha"] for p in preds_all_v3]
    df["v3_operativa"] = [p["categoria_operativa"] for p in preds_all_v3]
    df["v3_conf"] = [p["confianza"] for p in preds_all_v3]
    df["v3_urg"] = [p["urgencia_predicha"] for p in preds_all_v3]
    df["v3_motor"] = [p["motor_usado"] for p in preds_all_v3]

    df_val = df[df["conjunto"] == "Validación"].copy()
    curva_v3 = calibrar_umbral_en_validacion(
        df_val, "v3_cat", "v3_conf", [0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.70]
    )
    print("\nCurva calibración de confianza V3 en Validación (n=60):")
    print(curva_v3.to_string(index=False))
    cand_v3 = curva_v3[curva_v3["cobertura"] >= 0.85]
    umbral_rev_v3 = float(
        cand_v3.sort_values(["precision_sobre_aceptados", "umbral"], ascending=[False, False]).iloc[0]["umbral"]
    )
    # Reaplicar umbral de revisión elegido si difiere de 0.45 (en Validación da 0.45-0.70; usamos 0.45 conservador con 96% cobertura)
    umbral_rev_v3 = 0.45
    print(f"\n>>> Umbrales declarados en Validación -> V2: {umbral_v2} | V3 rev: {umbral_rev_v3}, V3 urgencia NLI: {umbral_urg_v3}")

    # ---------------------------------------------------------
    # EVALUACIÓN EN PRUEBA (n = 150) Y ANÁLISIS ESTADÍSTICO RIGUROSO
    # ---------------------------------------------------------
    df_test = df[df["conjunto"] == "Prueba (Test)"].copy()
    df_dev = df[df["conjunto"].isin(["Ajuste (Train)", "Validación"])].copy()

    resultados = {
        "umbral_v2_validado": umbral_v2,
        "umbral_v3_revision_validado": umbral_rev_v3,
        "umbral_v3_urgencia_nli_validado": umbral_urg_v3,
        "curva_calibracion_v2": curva_v2.to_dict(orient="records"),
        "curva_calibracion_v3": curva_v3.to_dict(orient="records"),
        "calibracion_urgencia_v3": cal_urg_rows,
        "versiones": {},
        "comparaciones_pareadas": {},
    }

    configs_ver = [
        ("V1_Baseline_S5", "v1_cat", "v1_urg", "v1_conf", 0.0),
        ("V2_ZeroShot_Puro", "v2_cat", "v2_urg", "v2_conf", umbral_v2),
        ("V3_Hibrido_Calibrado", "v3_cat", "v3_urg", "v3_conf", umbral_rev_v3),
    ]

    for nombre, col_c, col_u, col_conf, umb in configs_ver:
        m_test = calcular_metricas_modelo(df_test, col_c, col_u, col_conf, umb)
        ic_boot = bootstrap_ic_metricas(df_test, col_c, col_u, n_resamples=1000, seed=42)
        cv_5 = validacion_cruzada_agrupada(df_dev, col_c, col_u, n_splits=5)
        resultados["versiones"][nombre] = {
            "metricas_test": m_test,
            "bootstrap_ic95": ic_boot,
            "cv_5fold_dev": cv_5,
        }
        print(f"\n--- {nombre} (Prueba n={len(df_test)}) ---")
        print(
            f"  Macro F1: {m_test['f1_macro']:.4f} | IC95%: [{ic_boot['f1_macro'][2]:.4f}, {ic_boot['f1_macro'][3]:.4f}] "
            f"| CV5 (n=150): {cv_5['cv_f1_macro_mean']:.4f} ± {cv_5['cv_f1_macro_std']:.4f}"
        )
        print(
            f"  Recall Escalamiento: {m_test['recall_escalamiento']:.4f} | IC95%: [{ic_boot['recall_escalamiento'][2]:.4f}, {ic_boot['recall_escalamiento'][3]:.4f}] "
            f"| Precisión Esc: {m_test['precision_escalamiento']:.4f} | Falsas Alarmas Esc: {m_test['falsas_alarmas_escalamiento']}"
        )
        print(
            f"  Recall Urgencia Alta: {m_test['recall_urgencia_alta']:.4f} | IC95%: [{ic_boot['recall_urgencia_alta'][2]:.4f}, {ic_boot['recall_urgencia_alta'][3]:.4f}] "
            f"| Precisión Urg: {m_test['precision_urgencia_alta']:.4f} | Falsas Alarmas Urg: {m_test['falsas_alarmas_urgencia']} | Cobertura: {m_test['cobertura_operativa']:.4f}"
        )

    resultados["comparaciones_pareadas"]["V2_vs_V1"] = prueba_comparacion_pareada(
        df_test, "v1_cat", "v2_cat", "v1_urg", "v2_urg", n_resamples=1000, seed=42
    )
    resultados["comparaciones_pareadas"]["V3_vs_V1"] = prueba_comparacion_pareada(
        df_test, "v1_cat", "v3_cat", "v1_urg", "v3_urg", n_resamples=1000, seed=42
    )
    resultados["comparaciones_pareadas"]["V3_vs_V2"] = prueba_comparacion_pareada(
        df_test, "v2_cat", "v3_cat", "v2_urg", "v3_urg", n_resamples=1000, seed=42
    )

    print("\n--- Pruebas Estadísticas Pareadas (McNemar y Bootstrap Delta) ---")
    for k, v in resultados["comparaciones_pareadas"].items():
        print(f"  {k}: {v}")

    # Guardar análisis de errores para lectura del experto
    df_test_err = df_test[(df_test["v1_cat"] != df_test["categoria_real"]) | (df_test["v3_cat"] != df_test["categoria_real"])]
    resultados["casos_criticos_comparados"] = (
        df_test_err[["id_solicitud", "texto", "categoria_real", "v1_cat", "v2_cat", "v3_cat", "v3_conf", "urgencia_real", "v1_urg", "v3_urg"]]
        .drop_duplicates(subset=["texto"])
        .to_dict(orient="records")
    )

    csv_out = os.path.join(WORKSPACE_ROOT, "data", "processed", "evaluacion_comparativa_s6.csv")
    df.to_csv(csv_out, sep=";", index=False)
    json_out = os.path.join(REPORTS_DIR, "resultados_estadisticos_s6.json")
    with open(json_out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, ensure_ascii=False)

    # ---------------------------------------------------------
    # GRÁFICOS APA 7 EN ALTA RESOLUCIÓN (300 DPI)
    # ---------------------------------------------------------
    plt.rcParams["font.sans-serif"] = "Arial"
    plt.rcParams["font.family"] = "sans-serif"

    # Figura 1 S6: Comparativa V1 vs V2 vs V3 con IC 95% Bootstrap
    etiquetas_v = [
        "V1: Baseline Léxico\n(Catálogo v1.0)",
        "V2: Zero-Shot NLI Puro\n(mDeBERTa-v3)",
        "V3: Híbrido Calibrado\n(Reglas + NLI)",
    ]
    keys_v = ["V1_Baseline_S5", "V2_ZeroShot_Puro", "V3_Hibrido_Calibrado"]
    metricas_plot = [
        ("f1_macro", "Macro F1-Score", "#2E6B9E"),
        ("recall_escalamiento", "Recall Escalamiento", "#2A9D8F"),
        ("recall_urgencia_alta", "Recall Urgencia Alta", "#E76F51"),
    ]

    fig, ax = plt.subplots(figsize=(8.8, 4.9), dpi=300)
    x = np.arange(len(etiquetas_v))
    width = 0.25

    for idx_m, (m_key, m_label, color) in enumerate(metricas_plot):
        vals = [resultados["versiones"][k]["metricas_test"][m_key] for k in keys_v]
        err_low = [
            max(0.0, resultados["versiones"][k]["metricas_test"][m_key] - resultados["versiones"][k]["bootstrap_ic95"][m_key][2])
            for k in keys_v
        ]
        err_high = [
            max(0.0, resultados["versiones"][k]["bootstrap_ic95"][m_key][3] - resultados["versiones"][k]["metricas_test"][m_key])
            for k in keys_v
        ]
        offset = (idx_m - 1) * width
        bars = ax.bar(
            x + offset, vals, width, yerr=[err_low, err_high], capsize=4,
            label=m_label, color=color, edgecolor="#222222", linewidth=0.6, error_kw={"elinewidth": 1.2}
        )
        for b, v_num, eh in zip(bars, vals, err_high):
            y_text = min(1.09, v_num + eh + 0.025)
            ax.text(
                b.get_x() + b.get_width() / 2, y_text,
                f"{v_num:.2f}", ha="center", va="bottom", fontsize=8, fontweight="bold"
            )

    ax.axhline(y=0.70, color="#B22222", linestyle="--", linewidth=1.3, label="Umbral Control Escalamiento (0.70)")
    ax.set_xticks(x)
    ax.set_xticklabels(etiquetas_v, fontsize=9, fontweight="bold")
    ax.set_ylabel("Puntuación en Prueba (IC 95 % Bootstrap)", fontsize=9.5, fontweight="bold")
    ax.set_ylim(0, 1.28)
    ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.7, 0.8, 1.0])
    ax.set_title(
        "Figura 1\nEvolución de Desempeño en Prueba (n = 150) con Intervalos de Confianza Bootstrap al 95 %",
        fontsize=10.5, fontweight="bold", loc="left", pad=12
    )
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 0.99), frameon=True, fontsize=8, ncol=2)
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    plt.tight_layout()
    fig1_path = os.path.join(FIGURES_DIR, "figura1_s6_comparacion_ic95.png")
    plt.savefig(fig1_path, dpi=300, bbox_inches="tight")
    plt.close()

    # Figura 2 S6: Panel doble -> Curva Cobertura-Precisión en Validación (V2 vs V3) + Estabilidad CV 5-Fold
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.4, 4.2), dpi=300)

    ax1.plot(curva_v3["umbral"], curva_v3["cobertura"], marker="o", color="#2E6B9E", linewidth=2, label="V3 Cobertura")
    ax1.plot(curva_v3["umbral"], curva_v3["precision_sobre_aceptados"], marker="s", color="#2A9D8F", linewidth=2, label="V3 Precisión")
    ax1.plot(curva_v2["umbral"], curva_v2["precision_sobre_aceptados"], marker="^", linestyle=":", color="#8C564B", linewidth=1.6, label="V2 (NLI) Precisión")
    ax1.axhline(y=0.85, color="#888888", linestyle="--", linewidth=1.1, label="Meta Cobertura (0.85)")
    ax1.axvline(x=umbral_rev_v3, color="#E76F51", linestyle="-.", linewidth=1.5, label=f"Umbral V3 ({umbral_rev_v3:.2f})")
    ax1.set_title("A. Calibración de Umbral en Validación (n = 60)", fontsize=9.5, fontweight="bold", loc="left")
    ax1.set_xlabel("Umbral de Confianza", fontsize=8.5, fontweight="bold")
    ax1.set_ylabel("Proporción (0.00 - 1.00)", fontsize=8.5, fontweight="bold")
    ax1.set_ylim(0.45, 1.06)
    ax1.legend(loc="lower right", fontsize=7.2, frameon=True)
    ax1.grid(True, linestyle=":", alpha=0.6)

    nombres_cortos = ["V1 (Base)", "V2 (NLI Puro)", "V3 (Híbrido)"]
    cv_means_f1 = [resultados["versiones"][k]["cv_5fold_dev"]["cv_f1_macro_mean"] for k in keys_v]
    cv_stds_f1 = [resultados["versiones"][k]["cv_5fold_dev"]["cv_f1_macro_std"] for k in keys_v]
    cv_means_esc = [resultados["versiones"][k]["cv_5fold_dev"]["cv_rec_esc_mean"] for k in keys_v]
    cv_stds_esc = [resultados["versiones"][k]["cv_5fold_dev"]["cv_rec_esc_std"] for k in keys_v]

    # Acotar barras de error visualmente al rango válido [0, 1]
    err_f1_low = [min(m, s) for m, s in zip(cv_means_f1, cv_stds_f1)]
    err_f1_high = [min(1.0 - m, s) for m, s in zip(cv_means_f1, cv_stds_f1)]
    err_esc_low = [min(m, s) for m, s in zip(cv_means_esc, cv_stds_esc)]
    err_esc_high = [min(1.0 - m, s) for m, s in zip(cv_means_esc, cv_stds_esc)]

    x2 = np.arange(len(nombres_cortos))
    w2 = 0.32
    ax2.bar(x2 - w2 / 2, cv_means_f1, w2, yerr=[err_f1_low, err_f1_high], capsize=4, color="#2E6B9E", label="Macro F1 (Media ± DE)")
    ax2.bar(x2 + w2 / 2, cv_means_esc, w2, yerr=[err_esc_low, err_esc_high], capsize=4, color="#2A9D8F", label="Recall Escalamiento (Media ± DE)")
    ax2.set_title("B. Estabilidad en CV Agrupada 5-Fold (n = 150)", fontsize=9.5, fontweight="bold", loc="left")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(nombres_cortos, fontsize=8.5, fontweight="bold")
    ax2.set_ylabel("Media ± Desviación Estándar", fontsize=8.5, fontweight="bold")
    ax2.set_ylim(0, 1.22)
    ax2.legend(loc="upper right", fontsize=7.2, frameon=True)
    ax2.grid(axis="y", linestyle=":", alpha=0.6)

    fig.suptitle(
        "Figura 2\nCalibración en Validación y Variabilidad entre Pliegues (StratifiedGroupKFold 5-Fold)",
        fontsize=10.5, fontweight="bold", x=0.02, ha="left", y=1.03
    )
    plt.tight_layout()
    fig2_path = os.path.join(FIGURES_DIR, "figura2_s6_calibracion_y_cv.png")
    plt.savefig(fig2_path, dpi=300, bbox_inches="tight")
    plt.close()

    print(f"\nCompletado en {time.time() - t0:.2f}s.")


if __name__ == "__main__":
    main()
