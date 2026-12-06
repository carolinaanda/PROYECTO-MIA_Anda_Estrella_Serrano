"""
Módulo de Preprocesamiento, Limpieza, Anonimización y Validación de Robustez de Datos
Proyecto MIA - Maestría en Inteligencia Artificial Aplicada (UDLA)
Organización: Seteinfo del Ecuador C.A.
"""

import re
import unicodedata
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd


REQUIRED_COLUMNS_PERFIL = {
    "id_mensaje", "id_hilo", "fecha", "hora", "carpeta", "remitente", "cliente"
}
REQUIRED_COLUMNS_SOLICITUD = {"id_solicitud", "id_hilo", "texto"}

# Patrones para limpieza de ruido de correo corporativo (respuestas citadas, firmas, avisos)
RE_RESPUESTA_CITADA = re.compile(
    r"(?is)(?:\r?\n\s*[-_]{2,}\s*mensaje original.*|"
    r"\r?\n\s*el\s+.*?\s+escribi[oó]:.*|"
    r"\r?\n\s*on\s+.*?\s+wrote:.*|"
    r"\r?\n\s*de:\s+.*?\s+enviado el:.*|"
    r"\r?\n\s*from:\s+.*?\s+sent:.*)"
)
RE_LINEA_CITADA = re.compile(r"(?m)^\s*>+.*$")
RE_AVISO_LEGAL = re.compile(
    r"(?is)(?:\r?\n\s*(?:aviso\s+de\s+confidencialidad|confidencialidad:|este\s+mensaje\s+es\s+confidencial|disclaimer).*)"
)
RE_FIRMA = re.compile(
    r"(?is)(?:\r?\n\s*(?:saludos\s+cordiales|atentamente|cordialmente|best\s+regards|regards|atte\.?)[,\s]*\r?\n.*)"
)
RE_HTML_TAGS = re.compile(r"<[^>]+>")

# Patrones de anonimización (cumplimiento LOPDP Ecuador / NDA Seteinfo)
RE_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
RE_TELEFONO = re.compile(r"(?:\+?593[\s-]?)?(?:0?9\d{8}|0?[2-7][\s-]?\d{7})\b")
RE_CEDULA_RUC = re.compile(r"\b\d{10}(?:001)?\b")
RE_CONTRATO = re.compile(r"\b(?:CTR|CONT|SLA)[-_]?\d{3,8}\b", re.IGNORECASE)


def normalizar_texto(texto: Any) -> str:
    """Convierte texto a minúsculas, elimina tildes y caracteres no alfanuméricos."""
    if not isinstance(texto, str):
        return ""
    texto = texto.lower()
    texto = unicodedata.normalize("NFKD", texto).encode("ASCII", "ignore").decode("utf-8")
    texto = re.sub(r"[^a-z0-9\s]", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


def anonimizar_texto(texto: str) -> str:
    """Reemplaza datos personales o identificadores sensibles por marcadores genéricos."""
    if not isinstance(texto, str) or not texto.strip():
        return ""
    texto = RE_EMAIL.sub("[CORREO]", texto)
    texto = RE_TELEFONO.sub("[TELEFONO]", texto)
    texto = RE_CEDULA_RUC.sub("[ID_FISCAL]", texto)
    texto = RE_CONTRATO.sub("[CONTRATO]", texto)
    return texto


def limpiar_para_modelo(texto: Any, max_chars: int = 1800) -> Dict[str, Any]:
    """
    Limpia el texto preservando mayúsculas y tildes para modelos Zero-Shot NLI,
    validando robustez ante entradas nulas, vacías o corruptas.
    """
    if texto is None or (isinstance(texto, float) and pd.isna(texto)):
        return {"texto_limpio": "", "es_valido": False, "motivo": "dato_nulo_o_blanco"}

    if not isinstance(texto, str):
        texto = str(texto)

    limpio = RE_HTML_TAGS.sub(" ", texto)
    limpio = RE_RESPUESTA_CITADA.sub("", limpio)
    limpio = RE_LINEA_CITADA.sub("", limpio)
    limpio = RE_AVISO_LEGAL.sub("", limpio)
    limpio = RE_FIRMA.sub("", limpio)
    limpio = anonimizar_texto(limpio)
    limpio = re.sub(r"\s+", " ", limpio).strip()

    if not limpio:
        return {"texto_limpio": "", "es_valido": False, "motivo": "entrada_vacia_tras_limpieza"}

    if len(limpio) > max_chars:
        limpio = limpio[:max_chars].rsplit(" ", 1)[0].strip()

    return {"texto_limpio": limpio, "es_valido": True, "motivo": "ok"}


def cargar_csv_robusto(
    ruta_csv: str,
    columnas_requeridas: Optional[set] = None,
) -> Tuple[Optional[pd.DataFrame], List[str]]:
    """
    Carga un CSV detectando delimitadores (';', ',', '\\t') y codificaciones comunes,
    rechazando formatos incompatibles o archivos sin columnas mínimas con mensajes legibles.
    """
    errores: List[str] = []
    df_resultado: Optional[pd.DataFrame] = None

    for enc in ("utf-8-sig", "utf-8", "latin-1"):
        for sep in (";", ",", "\t"):
            try:
                df_tmp = pd.read_csv(ruta_csv, sep=sep, encoding=enc)
                if len(df_tmp.columns) > 1:
                    df_resultado = df_tmp
                    break
            except Exception:
                continue
        if df_resultado is not None:
            break

    if df_resultado is None:
        errores.append(
            f"Formato de archivo inválido o ilegible en '{ruta_csv}'. "
            "Se esperaba CSV delimitado por ';', ',' o tabulador en UTF-8/Latin-1."
        )
        return None, errores

    if df_resultado.empty:
        errores.append(f"El archivo '{ruta_csv}' no contiene registros de datos.")
        return df_resultado, errores

    if columnas_requeridas:
        faltantes = sorted(columnas_requeridas - set(df_resultado.columns))
        if faltantes:
            errores.append(
                f"Esquema inválido: faltan columnas obligatorias {faltantes}."
            )
            return None, errores

    return df_resultado, errores
