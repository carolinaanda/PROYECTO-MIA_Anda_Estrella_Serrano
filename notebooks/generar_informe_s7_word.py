"""
Generador del Informe Técnico Semana 7 (Interpretabilidad SHAP/LIME, Model Card y Evaluación Ética)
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
JSON_S7_PATH = os.path.join(WORKSPACE_ROOT, "reports", "resultados_explicabilidad_s7.json")
FIG1_PATH = os.path.join(WORKSPACE_ROOT, "reports", "figures", "figura1_s7_shap_lime.png")
FIG2_PATH = os.path.join(WORKSPACE_ROOT, "reports", "figures", "figura2_s7_equidad_segmentos.png")
SEMANA7_DIR = r"C:\Users\CarolinaAnda\Desktop\OneDrive_2026-11-26\DOCUMENTOS_PROYECTO_MIA\SEMANAS\Semana 7"
REPORTS_DIR = os.path.join(WORKSPACE_ROOT, "reports")

os.makedirs(SEMANA7_DIR, exist_ok=True)


def set_cell_border(cell, **kwargs):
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


def add_body_p(doc, text, space_after=2.8):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.07
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(9.2)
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
            if c_idx == 0:
                p.runs[0].bold = True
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
    with open(JSON_S7_PATH, "r", encoding="utf-8") as f:
        s7 = json.load(f)

    eq = s7["auditoria_equidad_segmentos"]
    cf = s7["analisis_contrafactual_REQ_0081"]

    doc = docx.Document()
    for section in doc.sections:
        section.top_margin = Inches(0.60)
        section.bottom_margin = Inches(0.58)
        section.left_margin = Inches(0.68)
        section.right_margin = Inches(0.68)

    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(9.2)
    style.font.color.rgb = RGBColor(0x20, 0x20, 0x20)

    # Encabezado APA institucional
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
        "Informe Técnico Semana 7: Análisis de Interpretabilidad (SHAP/LIME), Evaluación Ética y Model Card para la Clasificación de Solicitudes de Customer Success"
    )
    r_tit.bold = True
    r_tit.font.size = Pt(11.3)
    r_tit.font.color.rgb = RGBColor(0x0F, 0x2A, 0x4A)

    p_meta = doc.add_paragraph()
    p_meta.paragraph_format.space_after = Pt(4)
    r_meta = p_meta.add_run(
        "Autores: Beatriz Carolina Anda De La Torre, Diana Camila Serrano Puente, José Daniel Estrella Zambrano | "
        "Tutor: David Ponce | Organización: Seteinfo del Ecuador C.A. | Fecha: 13/12/2026"
    )
    r_meta.italic = True
    r_meta.font.size = Pt(8.0)
    r_meta.font.color.rgb = RGBColor(0x44, 0x44, 0x44)

    # 1. DESCRIPCIÓN DEL MODELO EVALUADO
    add_heading_apa(doc, "1. Descripción del Modelo Evaluado y Datos de Interpretabilidad")
    add_body_p(
        doc,
        "Se evaluó la arquitectura híbrida calibrada V3 (src/models/hybrid.py), cuyo objetivo es clasificar automáticamente "
        "las solicitudes entrantes del buzón de Customer Success (CSM) de Seteinfo del Ecuador C.A. en cinco categorías "
        "(Consulta funcional, Renovación contractual, Solicitud de propuesta, Venta cruzada/incremental, Escalamiento) y nivel "
        "de urgencia. V3 combina reglas léxicas determinísticas (Catálogo v1.0) para términos explícitos del dominio Genesys/SocialHub "
        "con respaldo del modelo preentrenado Zero-Shot NLI MoritzLaurer/mDeBERTa-v3-base-mnli-xnli (Laurer et al., 2024) para "
        "casos ambiguos, derivando predicciones con confianza < 0.45 a 'Otra / Revisión manual'. El análisis de explicabilidad y "
        "equidad se ejecutó sobre el conjunto de prueba independiente (n = 150 solicitudes, 75 hilos únicos sin fuga desde "
        "perfil_buzon_CS.csv), alcanzando Macro F1 = 0.905 y Recall Escalamiento = 1.000."
    )

    # 2. ANÁLISIS DE INTERPRETABILIDAD (GLOBAL, INDIVIDUAL, CONTRAFACTUAL)
    add_heading_apa(doc, "2. Análisis de Interpretabilidad (SHAP Global, LIME Local y Contrafactual)")
    add_body_p(
        doc,
        "Siguiendo un enfoque multinivel (global, individual y accionable), se aplicó: (1) SHAP (LinearExplainer sobre un surrogado "
        f"TF-IDF con fidelidad del {s7['fidelidad_surrogado_shap']*100:.2f} % respecto a V3) para medir la importancia media global de tokens; "
        "(2) LIME (LimeTextExplainer, 25 perturbaciones locales directamente sobre mDeBERTa-v3) para auditar casos críticos; y "
        "(3) análisis contrafactual para identificar atajos espurios y verificar qué cambio invierte una decisión."
    )

    # Figuras lado a lado
    tbl_figs = doc.add_table(rows=2, cols=2)
    tbl_figs.alignment = WD_TABLE_ALIGNMENT.CENTER
    for r_i in range(2):
        for c_i in range(2):
            set_cell_border(tbl_figs.rows[r_i].cells[c_i], top="none", bottom="none")

    p_f1 = tbl_figs.rows[0].cells[0].paragraphs[0]
    p_f1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_f1.add_run().add_picture(FIG1_PATH, width=Inches(3.65))
    p_c1 = tbl_figs.rows[1].cells[0].paragraphs[0]
    p_c1.paragraph_format.space_after = Pt(2)
    rc1a = p_c1.add_run("Figura 1. ")
    rc1a.bold = True
    rc1a.font.size = Pt(7.5)
    rc1b = p_c1.add_run("Ranking global SHAP (fidelidad 97.3 %) y explicación local LIME en REQ_0054.")
    rc1b.font.size = Pt(7.5)

    p_f2 = tbl_figs.rows[0].cells[1].paragraphs[0]
    p_f2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_f2.add_run().add_picture(FIG2_PATH, width=Inches(3.15))
    p_c2 = tbl_figs.rows[1].cells[1].paragraphs[0]
    p_c2.paragraph_format.space_after = Pt(2)
    rc2a = p_c2.add_run("Figura 2. ")
    rc2a.bold = True
    rc2a.font.size = Pt(7.5)
    rc2b = p_c2.add_run("Auditoría de equidad entre cuentas Top-5 y medianas/pequeñas.")
    rc2b.font.size = Pt(7.5)

    add_body_p(
        doc,
        "Interpretación de hallazgos clave (dirección, magnitud y concordancia SHAP vs. LIME):\n"
        "• Nivel Global («¿Qué pesa en general?»): Como muestra la Figura 1A, las variables más influyentes son coherentes con el "
        "negocio comercial de Seteinfo: 'cotizacion' (0.099), 'solicitamos' (0.081), 'necesitamos' (0.076), 'licencias' (0.069) y "
        "'adicionales' (0.068). Sin embargo, SHAP reveló una variable sospechosa en el Top-7: 'carolina' (0.061), nombre propio de la "
        "CSM que actúa como proxy del estilo de saludo de clientes frecuentes.\n"
        "• Nivel Individual («¿Por qué a mí?»): En REQ_0054 ('El equipo está muy molesto con la lentitud de la plataforma, necesitamos "
        "una solución urgente'), LIME sobre mDeBERTa-v3 (Figura 1B) muestra que 'urgente' (+0.255), 'solución' (+0.183), 'necesitamos' (+0.106) "
        "y 'molesto' (+0.048) empujaron positivamente hacia Escalamiento, mientras 'equipo' (-0.042) restó peso. En contraste, el surrogado SHAP "
        "atribuyó casi todo el peso a 'necesitamos' (+1.685) por su alta frecuencia lineal, evidenciando que LIME captura mejor la semántica "
        "contextual de adjetivos raros ('molesto', 'urgente') en el transformer.\n"
        "• Nivel Accionable y Detección de Atajo (Contrafactual en REQ_0081): En REQ_0081 ('Quisiéramos conocer los valores aproximados para el "
        "siguiente trimestre considerando nuevos canales'), V3 predijo erróneamente 'Renovación contractual' (0.826) en vez de 'Solicitud de propuesta' (0.045). "
        "LIME identificó el atajo: 'trimestre' (+0.209) y 'nuevos' (+0.151). Al eliminar 'para el siguiente trimestre', la predicción revirtió "
        f"hacia 'Solicitud de propuesta' ({cf['sin_atajo_trimestre']['probs']['Solicitud de propuesta']:.3f}) activando revisión manual (< 0.45); en cambio, "
        "mantener 'siguiente trimestre' incluso cambiando 'valores' por 'cotización' mantuvo el error (Renovación = 0.854)."
    )

    # 3. EVALUACIÓN ÉTICA Y AUDITORÍA DE SESGOS
    add_heading_apa(doc, "3. Identificación de Riesgos Éticos y Auditoría de Equidad")
    add_body_p(
        doc,
        "Fundamentado en la LOPDP del Ecuador, el EU AI Act (riesgo mínimo) y los principios de IA responsable (Mehrabi et al., 2021), "
        "se verificaron cuatro dimensiones éticas críticas:\n"
        "1. Sesgo y Equidad por Segmento: La Figura 2 audita el desempeño entre cuentas grandes de alto volumen (Top-5, n = 38: Macro F1 = 0.934) "
        f"y cuentas medianas/pequeñas (n = 112: Macro F1 = 0.897). La brecha es acotada (Δ = {eq['brecha_f1_macro']:.3f}) y ambos segmentos alcanzan "
        "Recall = 1.000 en Escalamiento, evitando discriminación en atención crítica, aunque los textos menos estandarizados de cuentas pequeñas "
        "presentan 3.7 pp menos de F1.\n"
        "2. Privacidad: Las explicaciones y recibos no exponen cédulas, correos ni teléfonos reales (enmascarados como [CORREO], [TELEFONO], [ID_FISCAL]); "
        "no obstante, el hallazgo de 'carolina' obliga a anonimizar también nombres de colaboradores internos ([CSM]).\n"
        "3. Opacidad y Explicabilidad: Sin LIME, el CSM no distinguiría si una etiqueta provino de regla exacta o de un atajo temporal ('trimestre').\n"
        "4. Supervisión y Uso Indebido: Existe riesgo de sesgo de automatización (aceptar sin leer) o uso punitivo para medir desempeño individual de CSM; "
        "por ello, el sistema opera bajo supervisión humana obligatoria (Human-in-the-Loop) y reportes estrictamente agregados."
    )

    # 4. MODEL CARD INTEGRADA
    add_heading_apa(doc, "4. Model Card Integrada del Sistema (V3 Híbrido Calibrado)")
    mc_headers = ["Componente", "Especificación Transparente para Stakeholders (Seteinfo / UDLA)"]
    mc_rows = [
        ["1. Propósito del modelo", "Clasificación automática de solicitudes de Customer Success (5 tipos de gestión y urgencia) para priorizar cuentas y generar KPIs agregados en Seteinfo."],
        ["2. Datos utilizados", "Exportación anonimizada perfil_buzon_CS.csv (ago-oct 2026; 1 646 mensajes / 500 hilos); muestra n = 300 particionada por id_hilo (Prueba n = 150)."],
        ["3. Métricas principales", "Prueba (n = 150): Macro F1 = 0.905 [IC 95 %: 0.859–0.940]; Recall Escalamiento = 1.000 (2 falsas alarmas); Recall Urgencia Alta = 0.333 (0 FA); Cobertura = 96.0 %."],
        ["4. Explicabilidad", "SHAP global (fidelidad 97.3 %): dominan términos comerciales ('cotizacion', 'licencias'); detecta proxy 'carolina'. LIME local revela sensibilidad contextual y atajo 'trimestre'."],
        ["5. Riesgos y limitaciones", "Atajos temporales en NLI (REQ_0081), menor Recall en urgencia comercial sin crisis explícita (0.333) y brecha de 3.7 pp en cuentas medianas/pequeñas."],
        ["6. Uso recomendado", "SÍ: apoyo a priorización y bandeja de revisión CSM (< 0.45). NO: respuestas automáticas al cliente, soporte técnico ni evaluación individual de empleados."]
    ]
    build_table_apa(
        doc,
        "Tabla 1",
        "Model Card Estandarizada del Clasificador Híbrido Calibrado V3",
        mc_headers,
        mc_rows,
        "Estructurada según la guía de transparencia de Mitchell et al. (2019) y lineamientos de IA responsable del curso.",
        col_widths=[1.45, 5.45]
    )

    # 5. ESTRATEGIAS DE MITIGACIÓN, APRENDIZAJES Y PROPUESTAS CONCRETAS DE AJUSTE
    add_heading_apa(doc, "5. Aprendizajes Derivados, Estrategias de Mitigación y Propuestas de Ajuste")
    add_body_p(
        doc,
        "Aprendizajes clave: El ejercicio cuestionó dos supuestos iniciales: (a) que el texto anonimizado de correos estaba libre de "
        "identificadores influyentes (SHAP probó que el nombre 'carolina' pesa 0.061), y (b) que el modelo Zero-Shot NLI comprendía por igual "
        "cotizaciones futuras y renovaciones (LIME y el contrafactual demostraron el atajo 'trimestre' → Renovación). Esto confirma que la "
        "explicabilidad es indispensable antes del despliegue operativo.\n"
        "Ajustes técnicos y mitigaciones concretas (próxima iteración Semana 8): (1) Ampliar src/data/preprocessing.py con una lista de "
        "nombres internos para enmascarar [CSM] y remover saludos protocolarios antes de NLI; (2) Reformular las hipótesis del Catálogo v1.2 "
        "desacoplando horizontes temporales ('cotización o presupuesto para próximos meses o trimestres' en TG-05); (3) Incorporar la explicación "
        "LIME (top-3 palabras) junto al puntaje de confianza en la interfaz Streamlit para que el CSM audite cada alerta en segundos; y "
        "(4) Monitorear mensualmente la brecha de Macro F1 entre cuentas Top-5 y el resto (< 0.05) como indicador continuo de equidad."
    )

    # REFERENCIAS APA 7 COMPACTAS
    p_rh = doc.add_paragraph()
    p_rh.paragraph_format.space_before = Pt(3)
    p_rh.paragraph_format.space_after = Pt(1.2)
    rr = p_rh.add_run("Referencias")
    rr.bold = True
    rr.font.size = Pt(8.8)

    refs = [
        "Laurer, M., van Atteveldt, W., Casas, A., & Welbers, K. (2024). Less annotating, more classifying: Addressing the data scarcity issue of supervised machine learning with deep transfer learning and BERT-NLI. Political Analysis, 32(1), 84–100. https://doi.org/10.1017/pan.2023.20",
        "Mehrabi, N., Morstatter, F., Saxena, N., Lerman, K., & Galstyan, A. (2021). A survey on bias and fairness in machine learning. ACM Computing Surveys, 54(6), Artículo 115. https://doi.org/10.1145/3457607",
        "Mitchell, M., Wu, S., Zaldivar, A., Barnes, P., Vasserman, L., Hutchinson, B., Spitzer, E., Raji, I. D., & Gebru, T. (2019). Model cards for model reporting. En Proceedings of FAT* 2019 (pp. 220–229). ACM. https://doi.org/10.1145/3287560.3287596",
        "Ribeiro, M. T., Singh, S., & Guestrin, C. (2016). \"Why should I trust you?\": Explaining the predictions of any classifier. En Proceedings of ACM SIGKDD 2016 (pp. 1135–1144). https://doi.org/10.1145/2939672.2939778"
    ]
    for rf in refs:
        pr = doc.add_paragraph()
        pr.paragraph_format.left_indent = Inches(0.35)
        pr.paragraph_format.first_line_indent = Inches(-0.35)
        pr.paragraph_format.space_after = Pt(1.0)
        pr.paragraph_format.line_spacing = 1.0
        rrf = pr.add_run(rf)
        rrf.font.size = Pt(7.2)

    out_s7 = os.path.join(SEMANA7_DIR, "Informe_Tecnico_Explicabilidad_Etica_S7_Anda_Serrano_Estrella.docx")
    out_rep = os.path.join(REPORTS_DIR, "Informe_Tecnico_Explicabilidad_Etica_S7_Anda_Serrano_Estrella.docx")
    doc.save(out_s7)
    doc.save(out_rep)
    print(f"Word generado en Semana 7: {out_s7}")
    print(f"Copia en reports: {out_rep}")


if __name__ == "__main__":
    main()
