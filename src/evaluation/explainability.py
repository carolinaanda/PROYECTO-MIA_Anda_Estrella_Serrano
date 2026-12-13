"""
Módulo de Explicabilidad (SHAP Global/Local, LIME Local, Contrafactuales y Auditoría de Sesgo)
Proyecto MIA - Maestría en Inteligencia Artificial Aplicada (UDLA)
Organización: Seteinfo del Ecuador C.A.
"""

from typing import Any, Dict, List, Tuple
import numpy as np
import pandas as pd
import shap
from lime.lime_text import LimeTextExplainer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, recall_score

from src.data.preprocessing import normalizar_texto


CATEGORIAS_OFICIALES = [
    "Consulta funcional",
    "Escalamiento",
    "Renovación contractual",
    "Solicitud de propuesta",
    "Venta cruzada o incremental",
]


SPANISH_STOPWORDS = [
    "de", "la", "el", "en", "con", "para", "los", "las", "un", "una", "unos", "unas",
    "por", "del", "al", "su", "sus", "se", "que", "nos", "le", "les", "sobre", "este",
    "esta", "estos", "estas", "es", "son", "como", "mas", "pero", "si", "no", "ya", "o",
    "y", "e", "mi", "nuestro", "nuestra", "muy", "favor", "estimado", "estimada", "estimados",
    "hola", "buenos", "buenas", "dias", "tardes", "buen", "dia", "saludos", "equipo", "csm",
]


def entrenar_surrogado_shap(
    df: pd.DataFrame,
    col_texto: str = "texto",
    col_target: str = "v3_cat",
) -> Tuple[TfidfVectorizer, LogisticRegression, float]:
    """
    Entrena un modelo lineal interpretable TF-IDF (sin palabras vacías) sobre las predicciones de V3
    para calcular valores SHAP globales e individuales con fidelidad verificada.
    """
    textos_norm = [normalizar_texto(t) for t in df[col_texto].tolist()]
    vec = TfidfVectorizer(
        ngram_range=(1, 2),
        min_df=2,
        max_features=120,
        stop_words=SPANISH_STOPWORDS,
    )
    X = vec.fit_transform(textos_norm)
    y = df[col_target].values

    clf_surr = LogisticRegression(max_iter=1000, C=3.0, random_state=42)
    clf_surr.fit(X, y)
    fidelidad = float(np.mean(clf_surr.predict(X) == y))
    return vec, clf_surr, round(fidelidad, 4)


def calcular_shap_global_y_local(
    df_test: pd.DataFrame,
    vec: TfidfVectorizer,
    clf_surr: LogisticRegression,
    idx_casos: List[int],
    clase_objetivo: str = "Escalamiento",
) -> Dict[str, Any]:
    """
    Calcula importancia SHAP global (media |SHAP| en toda la cartera de prueba)
    y descomposición SHAP individual para casos límite específicos.
    """
    X_test = vec.transform([normalizar_texto(t) for t in df_test["texto"].tolist()]).toarray()
    feature_names = vec.get_feature_names_out()

    explainer = shap.LinearExplainer(clf_surr, X_test, feature_perturbation="interventional")
    shap_values = explainer.shap_values(X_test)

    # En scikit-learn multiclase, shap_values tiene forma (n_samples, n_features, n_classes) o lista
    clases = list(clf_surr.classes_)
    idx_clase = clases.index(clase_objetivo)
    if isinstance(shap_values, list):
        sv_clase = shap_values[idx_clase]
        sv_abs_global = np.mean([np.abs(sv) for sv in shap_values], axis=(0, 1))
    else:
        sv_clase = shap_values[:, :, idx_clase]
        sv_abs_global = np.mean(np.abs(shap_values), axis=(0, 2))

    # Top 10 variables globales por |SHAP| medio
    top_idx = np.argsort(sv_abs_global)[::-1][:10]
    global_ranking = [
        {"variable": str(feature_names[i]), "importancia_shap": round(float(sv_abs_global[i]), 4)}
        for i in top_idx
    ]

    # Explicaciones individuales por caso
    casos_locales = {}
    for pos in idx_casos:
        fila = df_test.iloc[pos]
        pred_cat = fila["v3_cat"]
        idx_pred = clases.index(pred_cat)
        sv_fila = shap_values[idx_pred][pos] if isinstance(shap_values, list) else shap_values[pos, :, idx_pred]
        base_val = float(explainer.expected_value[idx_pred])

        # Solo tokens presentes o con contribución no nula
        pares = sorted(
            [(str(feature_names[j]), float(sv_fila[j])) for j in range(len(feature_names)) if abs(sv_fila[j]) > 1e-4],
            key=lambda x: abs(x[1]),
            reverse=True,
        )[:6]

        casos_locales[fila["id_solicitud"]] = {
            "texto": fila["texto"],
            "categoria_real": fila["categoria_real"],
            "pred_v3": pred_cat,
            "base_value_logit": round(base_val, 4),
            "top_contribuciones": [{"token": k, "shap": round(v, 4)} for k, v in pares],
        }

    return {"global_ranking": global_ranking, "casos_locales": casos_locales}


def explicar_con_lime(
    texto: str,
    predict_proba_fn,
    num_features: int = 6,
    num_samples: int = 120,
) -> List[Tuple[str, float]]:
    """Genera explicación local LIME alrededor de un correo específico."""
    explainer = LimeTextExplainer(class_names=CATEGORIAS_OFICIALES, random_state=42)
    exp = explainer.explain_instance(
        texto,
        predict_proba_fn,
        num_features=num_features,
        num_samples=num_samples,
        top_labels=1,
    )
    top_label = exp.available_labels()[0]
    return [(tok, round(float(w), 4)) for tok, w in exp.as_list(label=top_label)]


def auditar_equidad_por_segmento(df_test: pd.DataFrame) -> Dict[str, Any]:
    """
    Evalúa si el modelo V3 mantiene equidad entre cuentas grandes de alto volumen (Top-5: C001-C005)
    y cuentas medianas/pequeñas (Resto: C006-C025).
    """
    top5 = {"C001", "C002", "C003", "C004", "C005"}
    df_tmp = df_test.copy()
    df_tmp["segmento"] = np.where(df_tmp["cliente"].isin(top5), "Top-5 (Alto Volumen)", "Resto (Medianas/Pequeñas)")

    resultados_seg = {}
    for seg, sub in df_tmp.groupby("segmento"):
        f1_m = float(f1_score(sub["categoria_real"], sub["v3_cat"], average="macro", zero_division=0))
        acc = float(np.mean(sub["categoria_real"] == sub["v3_cat"]))
        esc_t = (sub["categoria_real"] == "Escalamiento").astype(int)
        esc_p = (sub["v3_cat"] == "Escalamiento").astype(int)
        rec_esc = float(recall_score(esc_t, esc_p, zero_division=0)) if esc_t.sum() > 0 else 1.0
        resultados_seg[seg] = {
            "n": int(len(sub)),
            "accuracy": round(acc, 4),
            "f1_macro": round(f1_m, 4),
            "recall_escalamiento": round(rec_esc, 4),
        }

    brecha_f1 = abs(
        resultados_seg["Top-5 (Alto Volumen)"]["f1_macro"]
        - resultados_seg["Resto (Medianas/Pequeñas)"]["f1_macro"]
    )
    return {"segmentos": resultados_seg, "brecha_f1_macro": round(brecha_f1, 4)}
