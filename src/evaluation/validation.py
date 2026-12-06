"""
Módulo de Validación Estadística, Remuestreo Bootstrap, Pruebas de Hipótesis y Calibración de Umbrales
Proyecto MIA - Maestría en Inteligencia Artificial Aplicada (UDLA)
Organización: Seteinfo del Ecuador C.A.
"""

from typing import Callable, Dict, List, Tuple
import numpy as np
import pandas as pd
from scipy.stats import binomtest
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import StratifiedGroupKFold


def calcular_metricas_modelo(
    df: pd.DataFrame,
    col_pred_cat: str,
    col_pred_urg: str,
    col_confianza: str = "confianza",
    umbral_revision: float = 0.0,
) -> Dict[str, float]:
    """Calcula métricas técnicas, métricas de control y tasa de falsas alarmas."""
    y_true = df["categoria_real"].values
    y_pred = df[col_pred_cat].values
    u_true = (df["urgencia_real"].values == "Alta").astype(int)
    u_pred = (df[col_pred_urg].values == "Alta").astype(int)

    acc = float(accuracy_score(y_true, y_pred))
    f1_macro = float(f1_score(y_true, y_pred, average="macro", zero_division=0))
    prec_macro = float(precision_score(y_true, y_pred, average="macro", zero_division=0))
    rec_macro = float(recall_score(y_true, y_pred, average="macro", zero_division=0))

    esc_true = (y_true == "Escalamiento").astype(int)
    esc_pred = (y_pred == "Escalamiento").astype(int)
    rec_esc = float(recall_score(esc_true, esc_pred, zero_division=0))
    prec_esc = float(precision_score(esc_true, esc_pred, zero_division=0))
    falsas_alarmas_esc = int(np.sum((esc_true == 0) & (esc_pred == 1)))

    rec_urg_alta = float(recall_score(u_true, u_pred, zero_division=0))
    prec_urg_alta = float(precision_score(u_true, u_pred, zero_division=0))
    falsas_alarmas_urg = int(np.sum((u_true == 0) & (u_pred == 1)))

    if col_confianza in df.columns and umbral_revision > 0:
        cobertura = float(np.mean(df[col_confianza].values >= umbral_revision))
    else:
        cobertura = 1.0

    return {
        "accuracy": round(acc, 4),
        "f1_macro": round(f1_macro, 4),
        "precision_macro": round(prec_macro, 4),
        "recall_macro": round(rec_macro, 4),
        "recall_escalamiento": round(rec_esc, 4),
        "precision_escalamiento": round(prec_esc, 4),
        "falsas_alarmas_escalamiento": falsas_alarmas_esc,
        "recall_urgencia_alta": round(rec_urg_alta, 4),
        "precision_urgencia_alta": round(prec_urg_alta, 4),
        "falsas_alarmas_urgencia": falsas_alarmas_urg,
        "cobertura_operativa": round(cobertura, 4),
    }


def bootstrap_ic_metricas(
    df: pd.DataFrame,
    col_pred_cat: str,
    col_pred_urg: str,
    n_resamples: int = 1000,
    seed: int = 42,
) -> Dict[str, Tuple[float, float, float, float]]:
    """
    Estima la media, desviación estándar e intervalo de confianza al 95 %
    mediante remuestreo bootstrap agrupado por id_hilo (n = 1 000 remuestreos).
    """
    rng = np.random.default_rng(seed)
    hilos_unicos = df["id_hilo"].unique()
    grupos = {h: df[df["id_hilo"] == h] for h in hilos_unicos}

    vals_f1, vals_esc, vals_urg, vals_acc = [], [], [], []

    for _ in range(n_resamples):
        muestra_hilos = rng.choice(hilos_unicos, size=len(hilos_unicos), replace=True)
        df_boot = pd.concat([grupos[h] for h in muestra_hilos], ignore_index=True)

        y_t = df_boot["categoria_real"].values
        y_p = df_boot[col_pred_cat].values
        u_t = (df_boot["urgencia_real"].values == "Alta").astype(int)
        u_p = (df_boot[col_pred_urg].values == "Alta").astype(int)

        vals_acc.append(accuracy_score(y_t, y_p))
        vals_f1.append(f1_score(y_t, y_p, average="macro", zero_division=0))
        vals_esc.append(recall_score((y_t == "Escalamiento"), (y_p == "Escalamiento"), zero_division=0))
        vals_urg.append(recall_score(u_t, u_p, zero_division=0))

    def resumir(arr: List[float]) -> Tuple[float, float, float, float]:
        a = np.array(arr)
        return (
            round(float(np.mean(a)), 4),
            round(float(np.std(a, ddof=1)), 4),
            round(float(np.percentile(a, 2.5)), 4),
            round(float(np.percentile(a, 97.5)), 4),
        )

    return {
        "f1_macro": resumir(vals_f1),
        "recall_escalamiento": resumir(vals_esc),
        "recall_urgencia_alta": resumir(vals_urg),
        "accuracy": resumir(vals_acc),
    }


def prueba_comparacion_pareada(
    df: pd.DataFrame,
    col_pred_base: str,
    col_pred_nuevo: str,
    col_urg_base: str,
    col_urg_nuevo: str,
    n_resamples: int = 1000,
    seed: int = 42,
) -> Dict[str, float]:
    """
    Compara estadísticamente dos versiones sobre exactamente el mismo conjunto de prueba:
    - Prueba exacta de McNemar sobre aciertos en clasificación de categoría y urgencia alta.
    - Intervalo de confianza bootstrap al 95 % para la diferencia Delta F1 macro.
    """
    y_true = df["categoria_real"].values
    ok_base = (df[col_pred_base].values == y_true)
    ok_nuevo = (df[col_pred_nuevo].values == y_true)

    # Discordantes categoría: b = base bien / nuevo mal, c = base mal / nuevo bien
    b_cat = int(np.sum(ok_base & (~ok_nuevo)))
    c_cat = int(np.sum((~ok_base) & ok_nuevo))
    n_disc_cat = b_cat + c_cat
    p_mcnemar_cat = float(binomtest(min(b_cat, c_cat), n_disc_cat, 0.5).pvalue) if n_disc_cat > 0 else 1.0

    # Discordantes urgencia alta
    u_true = (df["urgencia_real"].values == "Alta")
    u_ok_base = (df[col_urg_base].values == "Alta") & u_true
    u_ok_nuevo = (df[col_urg_nuevo].values == "Alta") & u_true
    b_urg = int(np.sum(u_ok_base & (~u_ok_nuevo)))
    c_urg = int(np.sum((~u_ok_base) & u_ok_nuevo))
    n_disc_urg = b_urg + c_urg
    p_mcnemar_urg = float(binomtest(min(b_urg, c_urg), n_disc_urg, 0.5).pvalue) if n_disc_urg > 0 else 1.0

    # Bootstrap pareado de diferencia Delta F1 macro y Delta Recall Urgencia Alta
    rng = np.random.default_rng(seed)
    hilos = df["id_hilo"].unique()
    grupos = {h: df[df["id_hilo"] == h] for h in hilos}
    deltas_f1, deltas_urg = [], []

    for _ in range(n_resamples):
        muestra = rng.choice(hilos, size=len(hilos), replace=True)
        df_b = pd.concat([grupos[h] for h in muestra], ignore_index=True)
        yt = df_b["categoria_real"].values
        f1_b = f1_score(yt, df_b[col_pred_base].values, average="macro", zero_division=0)
        f1_n = f1_score(yt, df_b[col_pred_nuevo].values, average="macro", zero_division=0)
        deltas_f1.append(f1_n - f1_b)

        ut = (df_b["urgencia_real"].values == "Alta").astype(int)
        ru_b = recall_score(ut, (df_b[col_urg_base].values == "Alta").astype(int), zero_division=0)
        ru_n = recall_score(ut, (df_b[col_urg_nuevo].values == "Alta").astype(int), zero_division=0)
        deltas_urg.append(ru_n - ru_b)

    return {
        "mcnemar_b_cat": b_cat,
        "mcnemar_c_cat": c_cat,
        "p_value_mcnemar_cat": round(p_mcnemar_cat, 5),
        "mcnemar_b_urg": b_urg,
        "mcnemar_c_urg": c_urg,
        "p_value_mcnemar_urg": round(p_mcnemar_urg, 5),
        "delta_f1_macro_ic95_inf": round(float(np.percentile(deltas_f1, 2.5)), 4),
        "delta_f1_macro_ic95_sup": round(float(np.percentile(deltas_f1, 97.5)), 4),
        "delta_urg_alta_ic95_inf": round(float(np.percentile(deltas_urg, 2.5)), 4),
        "delta_urg_alta_ic95_sup": round(float(np.percentile(deltas_urg, 97.5)), 4),
    }


def validacion_cruzada_agrupada(
    df_desarrollo: pd.DataFrame,
    col_pred_cat: str,
    col_pred_urg: str,
    n_splits: int = 5,
) -> Dict[str, float]:
    """
    Evalúa estabilidad entre pliegues usando StratifiedGroupKFold (5 pliegues)
    sobre Ajuste + Validación (sin tocar Prueba), reportando media y desviación estándar.
    """
    sgkf = StratifiedGroupKFold(n_splits=n_splits)
    f1s, rec_escs, rec_urgs = [], [], []

    for _, val_idx in sgkf.split(
        df_desarrollo, df_desarrollo["categoria_real"], groups=df_desarrollo["id_hilo"]
    ):
        fold_df = df_desarrollo.iloc[val_idx]
        yt = fold_df["categoria_real"].values
        yp = fold_df[col_pred_cat].values
        ut = (fold_df["urgencia_real"].values == "Alta").astype(int)
        up = (fold_df[col_pred_urg].values == "Alta").astype(int)

        f1s.append(f1_score(yt, yp, average="macro", zero_division=0))
        rec_escs.append(recall_score((yt == "Escalamiento"), (yp == "Escalamiento"), zero_division=0))
        rec_urgs.append(recall_score(ut, up, zero_division=0))

    return {
        "cv_f1_macro_mean": round(float(np.mean(f1s)), 4),
        "cv_f1_macro_std": round(float(np.std(f1s, ddof=1)), 4),
        "cv_rec_esc_mean": round(float(np.mean(rec_escs)), 4),
        "cv_rec_esc_std": round(float(np.std(rec_escs, ddof=1)), 4),
        "cv_rec_urg_mean": round(float(np.mean(rec_urgs)), 4),
        "cv_rec_urg_std": round(float(np.std(rec_urgs, ddof=1)), 4),
    }


def calibrar_umbral_en_validacion(
    df_val: pd.DataFrame,
    col_pred_cat: str,
    col_confianza: str,
    umbrales: List[float],
) -> pd.DataFrame:
    """
    Barre umbrales únicamente sobre el subconjunto de Validación (n = 60),
    midiendo cobertura operativa (>= 85 %), precisión sobre aceptados y derivados a revisión.
    """
    filas = []
    for u in umbrales:
        aceptados = df_val[df_val[col_confianza] >= u]
        cobertura = len(aceptados) / len(df_val) if len(df_val) > 0 else 0.0
        precision_aceptados = (
            float(np.mean(aceptados[col_pred_cat] == aceptados["categoria_real"]))
            if len(aceptados) > 0
            else 0.0
        )
        filas.append(
            {
                "umbral": round(u, 2),
                "cobertura": round(cobertura, 4),
                "precision_sobre_aceptados": round(precision_aceptados, 4),
                "derivados_revision": int(len(df_val) - len(aceptados)),
            }
        )
    return pd.DataFrame(filas)
