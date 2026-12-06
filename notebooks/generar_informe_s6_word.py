"""
Generador del Informe Técnico Semana 6 (Ajustes al Prototipo, Análisis Estadístico y Validación)
Formato académico APA 7 en Word (.docx), extensión estricta de 2 a 3 páginas.
"""

import json
import os
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

WORKSPACE_ROOT = r"C:\Users\CarolinaAnda\Desktop\OneDrive_2026-11-26\PROYECTO MIA_Anda_Estrella_Serrano"
JSON_STATS_PATH = os.path.join(WORKSPACE_ROOT, "reports", "resultados_estadisticos_s6.json")
FIG1_PATH = os.path.join(WORKSPACE_ROOT, "reports", "figures", "figura1_s6_comparacion_ic95.png")
FIG2_PATH = os.path.join(WORKSPACE_ROOT, "reports", "figures", "figura2_s6_calibracion_y_cv.png")
SEMANA6_DIR = r"C:\Users\CarolinaAnda\Desktop\OneDrive_2026-11-26\DOCUMENTOS_PROYECTO_MIA\SEMANAS\Semana 6"
REPORTS_DIR = os.path.join(WORKSPACE_ROOT, "reports")

os.makedirs(SEMANA6_DIR, exist_ok=True)


def set_cell_border(cell, **kwargs):
    """Aplica bordes limpios estilo APA 7 (solo líneas horizontales)."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = parse_xml(
        r'''
        <w:tcBorders %s>
            <w:top w:val="%s" w:sz="%s" w:space="0" w:color="%s"/>
            <w:left w:val="none"/>
            <w:bottom w:val="%s" w:sz="%s" w:space="0" w:color="%s"/>
            <w:right w:val="none"/>
        </w:tcBorders>
    '''
        % (
            nsdecls("w"),
            kwargs.get("top", "none"),
            kwargs.get("top_sz", "4"),
            kwargs.get("top_color", "auto"),
            kwargs.get("bottom", "none"),
            kwargs.get("bottom_sz", "4"),
            kwargs.get("bottom_color", "auto"),
        )
    )
    tcPr.append(tcBorders)


def add_heading_apa(doc, text):
    h = doc.add_heading(level=1)
    r = h.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(10.5)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0x0F, 0x2A, 0x4A)
    h.paragraph_format.space_before = Pt(4.5)
    h.paragraph_format.space_after = Pt(1.5)
    return h


def add_body_p(doc, text, space_after=3.0):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.06
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(9.3)
    return p


def build_table_apa(doc, num_label, title_text, headers, rows, note_text, col_widths=None):
    p_t = doc.add_paragraph()
    p_t.paragraph_format.space_before = Pt(3)
    p_t.paragraph_format.space_after = Pt(1.5)
    r1 = p_t.add_run(f"{num_label}\n")
    r1.bold = True
    r1.font.size = Pt(9.0)
    r2 = p_t.add_run(title_text)
    r2.italic = True
    r2.font.size = Pt(9.0)

    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER

    for i, h_txt in enumerate(headers):
        cell = tbl.rows[0].cells[i]
        cell.text = h_txt
        set_cell_border(cell, top="single", top_sz="10", bottom="single", bottom_sz="6")
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(1)
        p.runs[0].bold = True
        p.runs[0].font.size = Pt(7.8)
        if col_widths and i < len(col_widths):
            cell.width = Inches(col_widths[i])

    for r_idx, row_vals in enumerate(rows):
        for c_idx, val in enumerate(row_vals):
            cell = tbl.rows[r_idx + 1].cells[c_idx]
            cell.text = val
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.runs[0].font.size = Pt(7.6)
            if r_idx == len(rows) - 1:
                set_cell_border(cell, bottom="single", bottom_sz="10")
            else:
                set_cell_border(cell, bottom="none")
            if col_widths and c_idx < len(col_widths):
                cell.width = Inches(col_widths[c_idx])

    p_n = doc.add_paragraph()
    p_n.paragraph_format.space_before = Pt(1.5)
    p_n.paragraph_format.space_after = Pt(3)
    rn1 = p_n.add_run("Nota. ")
    rn1.bold = True
    rn1.font.size = Pt(7.5)
    rn2 = p_n.add_run(note_text)
    rn2.font.size = Pt(7.5)


def main():
    with open(JSON_STATS_PATH, "r", encoding="utf-8") as f:
        stats = json.load(f)

    v1 = stats["versiones"]["V1_Baseline_S5"]
    v2 = stats["versiones"]["V2_ZeroShot_Puro"]
    v3 = stats["versiones"]["V3_Hibrido_Calibrado"]
    cmp_v3_v1 = stats["comparaciones_pareadas"]["V3_vs_V1"]
    cmp_v3_v2 = stats["comparaciones_pareadas"]["V3_vs_V2"]

    doc = docx.Document()
    for section in doc.sections:
        section.top_margin = Inches(0.62)
        section.bottom_margin = Inches(0.60)
        section.left_margin = Inches(0.70)
        section.right_margin = Inches(0.70)

    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(9.3)
    style.font.color.rgb = RGBColor(0x20, 0x20, 0x20)

    # Encabezado compacto APA institucional
    p_inst = doc.add_paragraph()
    p_inst.paragraph_format.space_before = Pt(0)
    p_inst.paragraph_format.space_after = Pt(1)
    r_inst = p_inst.add_run(
        "UNIVERSIDAD DE LAS AMÉRICAS (UDLA) — MAESTRÍA EN INTELIGENCIA ARTIFICIAL APLICADA | PROYECTO MIA (NRC 463)"
    )
    r_inst.bold = True
    r_inst.font.size = Pt(8.2)
    r_inst.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(1)
    p_title.paragraph_format.space_after = Pt(2)
    r_tit = p_title.add_run(
        "Informe Técnico Semana 6: Ajustes al Prototipo, Validación Estadística y Robustez para la Clasificación de Solicitudes de Customer Success"
    )
    r_tit.bold = True
    r_tit.font.size = Pt(11.5)
    r_tit.font.color.rgb = RGBColor(0x0F, 0x2A, 0x4A)

    p_meta = doc.add_paragraph()
    p_meta.paragraph_format.space_after = Pt(4)
    r_meta = p_meta.add_run(
        "Autores: Beatriz Carolina Anda De La Torre, Diana Camila Serrano Puente, José Daniel Estrella Zambrano | "
        "Tutor: David Ponce | Organización: Seteinfo del Ecuador C.A. | Fecha: 06/12/2026"
    )
    r_meta.italic = True
    r_meta.font.size = Pt(8.0)
    r_meta.font.color.rgb = RGBColor(0x44, 0x44, 0x44)

    # 1. AJUSTES AL PROTOTIPO
    add_heading_apa(doc, "1. Ajustes Técnicos al Prototipo (Evolución Controlada V1 → V2 → V3)")
    add_body_p(
        doc,
        "En la entrega de la Semana 5 (V1), el clasificador baseline léxico (Catálogo v1.0) obtuvo un Macro F1 de 0.938, "
        "pero exhibió dos debilidades operativas críticas: (a) Recall de 0.733 en Escalamiento (desvió 4 de 15 reclamos indirectos "
        "hacia 'Consulta funcional' por ausencia de palabras clave literales), y (b) Recall de 0.200 en Urgencia Alta, omitiendo el 80 % "
        "de solicitudes críticas. Además, el pipeline carecía de limpieza de ruido HTML/citas, validación de esquema y derivación de casos dudosos. "
        "Para demostrar de forma rigurosa que los cambios mejoran la operación sin alterar el punto de comparación, se mantuvo fija exactamente la misma "
        "partición por hilos de S5 (StratifiedGroupKFold, semilla 42: 30 % Ajuste n=90, 20 % Validación n=60, 50 % Prueba n=150; cero solapamiento de id_hilo) "
        "y se evaluaron tres versiones incrementales:"
    )
    add_body_p(
        doc,
        "• Preprocesamiento, anonimización y robustez (src/data/preprocessing.py): limpieza de etiquetas HTML, remoción de respuestas citadas, firmas y "
        "avisos legales; anonimización regex (LOPDP) de correos, teléfonos, RUC/cédula y contratos; y rechazo controlado de entradas nulas o esquemas corruptos.\n"
        "• V2 — Modelo Zero-Shot NLI puro (src/models/zeroshot.py, Catálogo v1.1): reemplaza las reglas léxicas por inferencia de lenguaje natural con "
        "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli (Laurer et al., 2024) usando hipótesis concisas optimizadas ('Este correo trata sobre {}.') tras comprobar "
        "que plantillas largas con dos puntos sesgaban el modelo (Plaza-del-Arco et al., 2022). Esperado: elevar Recall crítico sin etiquetado previo.\n"
        "• V3 — Arquitectura Híbrida Calibrada (src/models/hybrid.py): combina precisión determinística de reglas léxicas para términos explícitos del dominio "
        "Genesys/SocialHub con respaldo Zero-Shot NLI en dos puntos críticos: (1) solicitudes sin coincidencia léxica dejan de caer ciegamente en 'Consulta funcional' "
        "y pasan a mDeBERTa-v3; (2) detección semántica de Urgencia Alta sobre el umbral calibrado únicamente en Validación (τ_urg = 0.90) y derivación a "
        "'Otra / Revisión manual' cuando la confianza de categoría es inferior a τ_rev = 0.45 (Mosqueira-Rey et al., 2023)."
    )

    # 2. REPORTE DE ANÁLISIS ESTADÍSTICO
    add_heading_apa(doc, "2. Reporte de Análisis Estadístico y Comparación Rigurosa")
    add_body_p(
        doc,
        "La evaluación estadística comprendió tres técnicas complementarias: (1) calibración exclusiva de umbrales en Validación (n = 60) respetando "
        "la meta operativa de cobertura ≥ 85 %; (2) Validación Cruzada Agrupada de 5 pliegues (StratifiedGroupKFold sobre Ajuste + Validación, n = 150) "
        "para medir variabilidad entre particiones (media ± DE); y (3) remuestreo Bootstrap agrupado por hilo (1 000 iteraciones, semilla 42) para estimar "
        "intervalos de confianza al 95 % (IC 95 %) y pruebas exactas pareadas de McNemar en Prueba (n = 150). Los resultados se resumen en la Tabla 1."
    )

    t1_headers = [
        "Versión (Umbral Validado)",
        "Macro F1 Prueba [IC 95 %]",
        "CV 5-Fold (Media ± DE)",
        "Recall Esc. [IC 95 %] / Prec. (FA)",
        "Recall Urg. Alta [IC 95 %] (FA)",
        "Cobertura Op."
    ]
    t1_rows = [
        [
            "V1: Baseline Léxico S5 (sin umbral)",
            f"{v1['metricas_test']['f1_macro']:.3f} [{v1['bootstrap_ic95']['f1_macro'][2]:.3f}–{v1['bootstrap_ic95']['f1_macro'][3]:.3f}]",
            f"{v1['cv_5fold_dev']['cv_f1_macro_mean']:.3f} ± {v1['cv_5fold_dev']['cv_f1_macro_std']:.3f}",
            f"{v1['metricas_test']['recall_escalamiento']:.3f} [{v1['bootstrap_ic95']['recall_escalamiento'][2]:.2f}–{v1['bootstrap_ic95']['recall_escalamiento'][3]:.2f}] / {v1['metricas_test']['precision_escalamiento']:.2f} (0)",
            f"{v1['metricas_test']['recall_urgencia_alta']:.3f} [{v1['bootstrap_ic95']['recall_urgencia_alta'][2]:.2f}–{v1['bootstrap_ic95']['recall_urgencia_alta'][3]:.2f}] (0)",
            "100.0 %"
        ],
        [
            "V2: Zero-Shot NLI Puro (τ=0.40)",
            f"{v2['metricas_test']['f1_macro']:.3f} [{v2['bootstrap_ic95']['f1_macro'][2]:.3f}–{v2['bootstrap_ic95']['f1_macro'][3]:.3f}]",
            f"{v2['cv_5fold_dev']['cv_f1_macro_mean']:.3f} ± {v2['cv_5fold_dev']['cv_f1_macro_std']:.3f}",
            f"{v2['metricas_test']['recall_escalamiento']:.3f} [{v2['bootstrap_ic95']['recall_escalamiento'][2]:.2f}–{v2['bootstrap_ic95']['recall_escalamiento'][3]:.2f}] / {v2['metricas_test']['precision_escalamiento']:.2f} ({v2['metricas_test']['falsas_alarmas_escalamiento']})",
            f"{v2['metricas_test']['recall_urgencia_alta']:.3f} [{v2['bootstrap_ic95']['recall_urgencia_alta'][2]:.2f}–{v2['bootstrap_ic95']['recall_urgencia_alta'][3]:.2f}] ({v2['metricas_test']['falsas_alarmas_urgencia']})",
            "90.0 %"
        ],
        [
            "V3: Híbrido Calibrado (τ_rev=0.45, τ_urg=0.90)",
            f"{v3['metricas_test']['f1_macro']:.3f} [{v3['bootstrap_ic95']['f1_macro'][2]:.3f}–{v3['bootstrap_ic95']['f1_macro'][3]:.3f}]",
            f"{v3['cv_5fold_dev']['cv_f1_macro_mean']:.3f} ± {v3['cv_5fold_dev']['cv_f1_macro_std']:.3f}",
            f"{v3['metricas_test']['recall_escalamiento']:.3f} [{v3['bootstrap_ic95']['recall_escalamiento'][2]:.2f}–{v3['bootstrap_ic95']['recall_escalamiento'][3]:.2f}] / {v3['metricas_test']['precision_escalamiento']:.2f} ({v3['metricas_test']['falsas_alarmas_escalamiento']})",
            f"{v3['metricas_test']['recall_urgencia_alta']:.3f} [{v3['bootstrap_ic95']['recall_urgencia_alta'][2]:.2f}–{v3['bootstrap_ic95']['recall_urgencia_alta'][3]:.2f}] ({v3['metricas_test']['falsas_alarmas_urgencia']})",
            "96.0 %"
        ]
    ]
    build_table_apa(
        doc,
        "Tabla 1",
        "Comparación Estadística de Versiones sobre Prueba (n = 150) y Validación Cruzada 5-Fold (n = 150)",
        t1_headers,
        t1_rows,
        "FA = falsas alarmas absolutas en n = 150. Umbrales elegidos exclusivamente en Validación (n = 60). Bootstrap: 1 000 remuestreos por id_hilo.",
        col_widths=[1.45, 1.15, 0.95, 1.40, 1.25, 0.65]
    )

    # Figuras lado a lado en tabla invisible para ahorrar espacio vertical y cumplir 3 páginas exactas
    tbl_figs = doc.add_table(rows=2, cols=2)
    tbl_figs.alignment = WD_TABLE_ALIGNMENT.CENTER
    for r_i in range(2):
        for c_i in range(2):
            set_cell_border(tbl_figs.rows[r_i].cells[c_i], top="none", bottom="none")

    p_f1 = tbl_figs.rows[0].cells[0].paragraphs[0]
    p_f1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_f1.add_run().add_picture(FIG1_PATH, width=Inches(3.35))
    p_c1 = tbl_figs.rows[1].cells[0].paragraphs[0]
    p_c1.paragraph_format.space_after = Pt(2)
    rc1a = p_c1.add_run("Figura 1. ")
    rc1a.bold = True
    rc1a.font.size = Pt(7.5)
    rc1b = p_c1.add_run("Desempeño en Prueba (n = 150) con barras IC 95 % Bootstrap.")
    rc1b.font.size = Pt(7.5)

    p_f2 = tbl_figs.rows[0].cells[1].paragraphs[0]
    p_f2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_f2.add_run().add_picture(FIG2_PATH, width=Inches(3.55))
    p_c2 = tbl_figs.rows[1].cells[1].paragraphs[0]
    p_c2.paragraph_format.space_after = Pt(2)
    rc2a = p_c2.add_run("Figura 2. ")
    rc2a.bold = True
    rc2a.font.size = Pt(7.5)
    rc2b = p_c2.add_run("Calibración de umbral en Validación y estabilidad en CV 5-Fold.")
    rc2b.font.size = Pt(7.5)

    add_body_p(
        doc,
        f"Interpretación de hallazgos e incertidumbre: En V2 (Zero-Shot NLI puro), aunque el Recall de Escalamiento subió a 0.933 y el de Urgencia Alta a 0.600, "
        f"la precisión se desplomó produciendo {v2['metricas_test']['falsas_alarmas_escalamiento']} falsas alarmas de escalamiento y "
        f"{v2['metricas_test']['falsas_alarmas_urgencia']} falsas alarmas de urgencia (Macro F1 = 0.635, McNemar vs V1 p < 0.001). Esto confirma que un recall alto "
        f"a costa de inundar al equipo CSM con falsas alarmas es operativamente inviable. En contraste, V3 (Híbrido Calibrado) logra: (a) Recall Escalamiento = 1.000 "
        f"[IC 95 %: 1.00–1.00], rescatando el 100 % de los reclamos críticos ocultos con solo 2 falsas alarmas (Precisión = 0.882); (b) incremento estadísticamente "
        f"positivo en Recall Urgencia Alta de 0.200 a 0.333 (Δ Bootstrap IC 95 % = [{cmp_v3_v1['delta_urg_alta_ic95_inf']:+.3f}, {cmp_v3_v1['delta_urg_alta_ic95_sup']:+.3f}], "
        f"el cero no está incluido) manteniendo 0 falsas alarmas (Precisión = 1.000); y (c) la mayor estabilidad entre pliegues en CV 5-Fold (Macro F1 = 0.909 ± 0.036 vs "
        f"0.848 ± 0.126 en V1, reduciendo la desviación estándar 3.5 veces) y superando significativamente a V2 en +0.270 de Macro F1 (McNemar p < 0.0001)."
    )

    # 3. VALIDACIÓN EXTERNA Y ROBUSTEZ
    add_heading_apa(doc, "3. Validación con el Experto del Área y Pruebas de Robustez")
    add_body_p(
        doc,
        "Lectura del experto de Customer Success (Beatriz Carolina Anda, CSM Seteinfo del Ecuador C.A., 06/12/2026) sobre casos reales del conjunto de prueba: "
        "(1) ¿Los casos que marca el modelo son el problema real? Sí: en REQ_0054 ('El equipo está muy molesto con la lentitud de la plataforma...'), V1 lo ignoró "
        "como consulta rutinaria, mientras V3 lo detectó como Escalamiento/Urgencia Alta con 0.995 de confianza. En REQ_0036 ('Favor revisar el adjunto...'), V3 arrojó "
        "confianza 0.290 (< 0.45) y lo derivó correctamente a 'Otra / Revisión manual' en vez de inventar una categoría. "
        "(2) ¿Qué caso detecta el experto que aún falla el modelo? Solicitudes comerciales como REQ_0081 ('conocer valores aproximados para el siguiente trimestre'), donde "
        "el NLI confunde horizonte temporal con 'Renovación contractual' (0.821) en lugar de 'Solicitud de propuesta', y urgencias comerciales sin palabras de crisis explícitas. "
        "(3) ¿Cuántas alertas en falso aguanta la operación? Máximo 2 a 3 falsas alarmas semanales; V3 generó solo 2 en 150 correos (~1 cada 3 semanas) y 0 en urgencia alta."
    )

    t2_headers = ["Escenario de Entrada Inesperada", "Comportamiento Implementado (V3)", "Evidencia y Resultado Verificado (pytest)"]
    t2_rows = [
        ["Dato en blanco / NaN / None", "Retorna confianza 0.0 y deriva sin inventar categoría.", "test_dato_en_blanco_y_nulo: PASSED (motivo='dato_nulo_o_blanco')."],
        ["Formato CSV distinto / columnas faltantes", "Detecta separador (';', ',', '\\t'); rechaza esquema incompleto.", "test_formato_csv_distinto_y_esquema_invalido: PASSED (mensaje legible)."],
        ["Baja confianza / clase ambigua (< 0.45)", "Marca 'Otra / Revisión manual' (bandeja humana CSM).", "test_hibrido_entrada_nula_y_baja_confianza: PASSED (ej. REQ_0036, 4 % de Test)."],
        ["HTML, citas previas y datos LOPDP", "Limpia firmas/citas y anonimiza correos, RUC/cédulas y teléfonos.", "test_limpieza_ruido_html_y_anonimizacion: PASSED ([CORREO], [ID_FISCAL])."]
    ]
    build_table_apa(
        doc,
        "Tabla 2",
        "Matriz de Pruebas de Robustez Ante Entradas Inesperadas (tests/test_robustness.py — 6/6 Pruebas Aprobadas)",
        t2_headers,
        t2_rows,
        "Ejecución automatizada con pytest 9.2.0 en entorno .venv (Python 3.12) sobre el código consolidado en src/data/preprocessing.py y src/models/hybrid.py.",
        col_widths=[1.85, 2.50, 2.50]
    )

    # 4. CONSOLIDACIÓN Y SÍNTESIS REFLEXIVA
    add_heading_apa(doc, "4. Consolidación del Repositorio y Síntesis Reflexiva")
    add_body_p(
        doc,
        "Consolidación MLOps: El repositorio en GitHub (https://github.com/carolinaanda/PROYECTO-MIA_Anda_Estrella_Serrano) incorpora los módulos finales "
        "(src/data/preprocessing.py, src/models/zeroshot.py, src/models/hybrid.py, src/evaluation/validation.py), las pruebas automatizadas (tests/test_robustness.py), "
        "el script reproducible (notebooks/ejecutar_ajustes_y_validacion_s6.py), README.md con instrucciones y dependencias exactas, CHANGELOG.md y la etiqueta de versión v0.3.0-semana6.\n"
        "Decisiones técnicas y mitigación de riesgos: La decisión central fue adoptar el modelo híbrido V3 frente al Zero-Shot puro V2: aunque V3 cede 0.032 de Macro F1 "
        "frente a V1 por la confusión NLI en consultas comerciales sin palabras clave, elimina por completo los falsos negativos en Escalamiento (1.000 Recall) y protege la confianza "
        "del equipo CSM evitando las 29 falsas alarmas de V2. Los riesgos identificados se mitigaron así: (1) fuga de datos en calibración, mitigada fijando umbrales exclusivamente en "
        "Validación; (2) exposición de datos bancarios (LOPDP), mitigada con anonimización previa y ejecución 100 % local de mDeBERTa-v3 sin APIs externas; y (3) variabilidad de muestra "
        "pequeña, cuantificada mediante CV 5-Fold y Bootstrap. Como paso siguiente (Semana 7), se incorporarán reglas de explicabilidad (LIME/pesos de tokens) y metadatos de nivel de cuenta "
        "para elevar el Recall de Urgencia Alta comercial hacia ≥ 0.70."
    )

    # REFERENCIAS APA 7 COMPACTAS
    p_rh = doc.add_paragraph()
    p_rh.paragraph_format.space_before = Pt(3.5)
    p_rh.paragraph_format.space_after = Pt(1.5)
    rr = p_rh.add_run("Referencias")
    rr.bold = True
    rr.font.size = Pt(9.0)

    refs = [
        "Laurer, M., van Atteveldt, W., Casas, A., & Welbers, K. (2024). Less annotating, more classifying: Addressing the data scarcity issue of supervised machine learning with deep transfer learning and BERT-NLI. Political Analysis, 32(1), 84–100. https://doi.org/10.1017/pan.2023.20",
        "Mosqueira-Rey, E., Hernández-Pereira, E., Alonso-Ríos, D., Bobes-Bascarán, J., & Fernández-Leal, Á. (2023). Human-in-the-loop machine learning: A state of the art. Artificial Intelligence Review, 56(4), 3005–3054. https://doi.org/10.1007/s10462-022-10246-w",
        "Plaza-del-Arco, F. M., Martín-Valdivia, M.-T., & Klinger, R. (2022). Natural language inference prompts for zero-shot emotion classification in text across corpora. En Proceedings of COLING 2022 (pp. 6805–6817). https://aclanthology.org/2022.coling-1.592/",
        "Seteinfo del Ecuador C.A. (2025). Matriz FODA (GSIRE04, versión 1.0) [Documento interno no publicado].",
        "Yin, W., Hay, J., & Roth, D. (2019). Benchmarking zero-shot text classification: Datasets, evaluation and entailment approach. En Proceedings of EMNLP-IJCNLP 2019 (pp. 3914–3923). https://doi.org/10.18653/v1/D19-1404"
    ]
    for rf in refs:
        pr = doc.add_paragraph()
        pr.paragraph_format.left_indent = Inches(0.35)
        pr.paragraph_format.first_line_indent = Inches(-0.35)
        pr.paragraph_format.space_after = Pt(1.2)
        pr.paragraph_format.line_spacing = 1.0
        rrf = pr.add_run(rf)
        rrf.font.size = Pt(7.3)

    out_s6 = os.path.join(SEMANA6_DIR, "Informe_Tecnico_Ajustes_Validacion_S6_Anda_Serrano_Estrella.docx")
    out_rep = os.path.join(REPORTS_DIR, "Informe_Tecnico_Ajustes_Validacion_S6_Anda_Serrano_Estrella.docx")
    doc.save(out_s6)
    doc.save(out_rep)
    print(f"Word generado en Semana 6: {out_s6}")
    print(f"Copia en reports: {out_rep}")


if __name__ == "__main__":
    main()
