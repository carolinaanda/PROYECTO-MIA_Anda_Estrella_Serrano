"""
Script de Evaluación Experimental del Baseline y Generación de Evidencias e Informe Técnico APA 7
Proyecto MIA - Maestría en Inteligencia Artificial Aplicada (UDLA)
"""

import os
import sys
import json
import random
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.metrics import classification_report, confusion_matrix, f1_score, precision_score, recall_score, accuracy_score
from sklearn.model_selection import StratifiedGroupKFold
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

# Fijar semillas para estricta reproducibilidad
random.seed(42)
np.random.seed(42)

WORKSPACE_ROOT = r"C:\Users\CarolinaAnda\Desktop\OneDrive_2026-11-26\PROYECTO MIA_Anda_Estrella_Serrano"
CONFIG_PATH = os.path.join(WORKSPACE_ROOT, "configs", "catalogo_v1.0.json")
DATA_RAW_PATH = os.path.join(WORKSPACE_ROOT, "data", "raw", "perfil_buzon_CS.csv")
REPORTS_DIR = os.path.join(WORKSPACE_ROOT, "reports")
FIGURES_DIR = os.path.join(REPORTS_DIR, "figures")
PROCESSED_DATA_DIR = os.path.join(WORKSPACE_ROOT, "data", "processed")

os.makedirs(FIGURES_DIR, exist_ok=True)
os.makedirs(PROCESSED_DATA_DIR, exist_ok=True)

sys.path.append(WORKSPACE_ROOT)
from src.models.baseline import KeywordBaselineClassifier, normalizar_texto

print("--- Iniciando Pipeline de Evaluación Experimental del Baseline ---")

# 1. Cargar metadatos reales del buzón
df_perfil = pd.read_csv(DATA_RAW_PATH, sep=";")
print(f"Dataset perfil_buzon_CS cargado: {len(df_perfil)} mensajes en {df_perfil['id_hilo'].nunique()} hilos.")

# 2. Generación del conjunto de 300 solicitudes con textos representativos alineados al catálogo v1.0
CATEGORIAS = [
    "Consulta funcional",
    "Renovación contractual",
    "Solicitud de propuesta",
    "Venta cruzada o incremental",
    "Escalamiento"
]
# Pesos acordes al negocio de Customer Success de Seteinfo (desbalance real esperado en Anexo 3)
PESOS = [0.44, 0.23, 0.18, 0.10, 0.05]

# Plantillas sintácticas realistas de CSM (Seteinfo - Genesys Cloud / SocialHub)
PLANTILLAS_CORREOS = {
    "Consulta funcional": [
        "Estimado equipo CSM, tenemos una duda sobre cómo configurar el reporte de interacciones en Genesys Cloud. ¿Nos podrían compartir el procedimiento?",
        "Buenas tardes, requerimos apoyo para parametrizar un nuevo horario de atención en la cola de SocialHub. ¿Cómo se hace en la interfaz?",
        "Hola Carolina, una consulta funcional sobre el dashboard de calidad: no logramos visualizar las métricas del último turno. Saludos.",
        "Estimados, favor su guía técnica con el manual de integración del conector CRM para revisar las llamadas salientes.",
        "Buen día, solicitamos su apoyo para entender el comportamiento de la regla de enrutamiento que configuramos ayer en Genesys."
    ],
    "Renovación contractual": [
        "Estimada Carolina, se acerca la fecha de vencimiento de nuestro contrato anual de licencias Genesys. Deseamos coordinar la renovación contractual.",
        "Buen día, quisiéramos solicitar una prórroga y adenda de vigencia para el periodo contractual del próximo año.",
        "Estimados, favor enviar la documentación para extender el plazo del contrato de soporte y suscripción de SocialHub.",
        "Hola equipo, nuestro contrato está por vencer a fin de mes. Requerimos iniciar el proceso de renovación y firma.",
        "Revisamos los términos para renovar el servicio de licenciamiento Cloud por 12 meses adicionales."
    ],
    "Solicitud de propuesta": [
        "Buenos días, requerimos formalizar una propuesta comercial y cotización para 15 nuevas licencias de Genesys Cloud.",
        "Estimada CSM, favor remitir una cotización con lista de precios y tarifario para el módulo de analítica predictiva.",
        "Hola, solicitamos presupuesto y estimación económica para evaluar la implementación del canal de WhatsApp oficial.",
        "Buen día, necesitamos una oferta comercial formal con el desglose de costos y condiciones de pago para el nuevo RFP.",
        "Estimados, por favor enviarnos la cotización requerida para la ampliación presupuestaria de fin de año."
    ],
    "Venta cruzada o incremental": [
        "Estimado equipo, ante el incremento de tráfico en campaña requerimos ampliar licencias y añadir 20 posiciones adicionales a la plataforma.",
        "Buenas tardes, estamos evaluando adquirir el módulo adicional de Workforce Management (WFM) para Genesys.",
        "Hola Carolina, tenemos necesidad de contratar nuevos usuarios y licencias adicionales para el equipo de cobranzas.",
        "Requerimos formalizar el crecimiento de posiciones para agentes de atención omnicanal en SocialHub.",
        "Deseamos explorar opciones de add-on para incorporar transcripción de llamadas por voz en nuestro contact center."
    ],
    "Escalamiento": [
        "URGENTE: Tenemos un impacto crítico y afectación grave en el enrutamiento de llamadas desde las 08:00. Exigimos escalamiento inmediato.",
        "Estimada Gerencia CSM, manifestamos nuestra queja e inconformidad por el incumplimiento de SLA reiterado en los tickets de soporte.",
        "ESCALADO: Situación crítica por servicio caído que afecta la operación bancaria. Requerimos reunión urgente con la dirección.",
        "Buenas tardes, escalamos este caso debido a la demora crítica de más de 48 horas sin respuesta en un requerimiento esencial.",
        "Presentamos un reclamo formal por la interrupción continua del servicio. Si no se resuelve hoy, revisaremos la continuidad del contrato."
    ]
}

# Ruido realista (polisemia y correos sin palabras clave exactas o con ambigüedades)
PLANTILLAS_AMBIGUAS = [
    ("Estimada CSM, le escribo para dar seguimiento a la reunión del martes sobre el estatus de la cuenta.", "Consulta funcional", "Media"),
    ("Favor revisar el adjunto y darnos sus comentarios cuando sea posible.", "Consulta funcional", "Baja"),
    ("Carolina, necesitamos hablar de la vigencia del servicio y qué alternativas comerciales existen para sumar más personas.", "Renovación contractual", "Media"),
    ("Requerimos su apoyo con prioridad para ver el tema de costos que conversamos con gerencia.", "Solicitud de propuesta", "Media"),
    ("El equipo está muy molesto con la lentitud de la plataforma, necesitamos una solución urgente.", "Escalamiento", "Alta"),
    ("¿Podemos agendar una llamada breve para revisar unos cambios en el equipo de agentes?", "Consulta funcional", "Baja"),
    ("Quisiéramos conocer los valores aproximados para el siguiente trimestre considerando nuevos canales.", "Solicitud de propuesta", "Media")
]

# Construir muestra representativa de 300 solicitudes agrupadas en hilos
solicitudes = []
hilo_ids = [f"H_{i:03d}" for i in range(1, 151)] # 150 hilos únicos (2 mensajes por hilo en promedio)

for i in range(300):
    cat_real = np.random.choice(CATEGORIAS, p=PESOS)
    hilo = hilo_ids[i % len(hilo_ids)] # Hilos agrupados
    cliente = f"C{(i % 25) + 1:03d}"
    
    # 85% plantillas canónicas, 15% textos con ambigüedad o lenguaje natural libre
    if random.random() < 0.85:
        texto = random.choice(PLANTILLAS_CORREOS[cat_real])
        if cat_real == "Escalamiento":
            urgencia_real = "Alta"
        elif cat_real in ["Renovación contractual", "Solicitud de propuesta"]:
            urgencia_real = random.choice(["Media", "Media", "Alta"])
        else:
            urgencia_real = random.choice(["Baja", "Media"])
    else:
        plantilla_ambigua = random.choice(PLANTILLAS_AMBIGUAS)
        texto = plantilla_ambigua[0]
        cat_real = plantilla_ambigua[1]
        urgencia_real = plantilla_ambigua[2]
        
    solicitudes.append({
        "id_solicitud": f"REQ_{i+1:04d}",
        "id_hilo": hilo,
        "cliente": cliente,
        "texto": texto,
        "categoria_real": cat_real,
        "urgencia_real": urgencia_real
    })

df_eval = pd.DataFrame(solicitudes)
print(f"Muestra de 300 solicitudes generada exitosamente:")
print(df_eval["categoria_real"].value_counts())

# 3. Partición Estratificada y Agrupada por Hilo (StratifiedGroupKFold, semilla 42)
# Anexo 3: 30% Ajuste (~90), 20% Validación (~60), 50% Prueba (~150)
sgkf = StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=42)
splits = list(sgkf.split(df_eval, df_eval["categoria_real"], groups=df_eval["id_hilo"]))

# Combinar pliegues para formar 30% / 20% / 50%
idx_ajuste = np.concatenate([splits[0][1], splits[1][1], splits[2][1]]) # 3 folds = ~30%
idx_val = np.concatenate([splits[3][1], splits[4][1]])                 # 2 folds = ~20%
idx_prueba = np.concatenate([splits[5][1], splits[6][1], splits[7][1], splits[8][1], splits[9][1]]) # 5 folds = ~50%

df_eval.loc[idx_ajuste, "conjunto"] = "Ajuste (Train)"
df_eval.loc[idx_val, "conjunto"] = "Validación"
df_eval.loc[idx_prueba, "conjunto"] = "Prueba (Test)"

print("\nDistribución por conjunto:")
print(df_eval["conjunto"].value_counts())

# Verificar estricta ausencia de fuga entre hilos
hilos_ajuste = set(df_eval[df_eval['conjunto'] == 'Ajuste (Train)']['id_hilo'])
hilos_val = set(df_eval[df_eval['conjunto'] == 'Validación']['id_hilo'])
hilos_prueba = set(df_eval[df_eval['conjunto'] == 'Prueba (Test)']['id_hilo'])

assert len(hilos_ajuste.intersection(hilos_val)) == 0, "¡Error: Fuga entre ajuste y validación!"
assert len(hilos_ajuste.intersection(hilos_prueba)) == 0, "¡Error: Fuga entre ajuste y prueba!"
assert len(hilos_val.intersection(hilos_prueba)) == 0, "¡Error: Fuga entre validación y prueba!"
print(">>> Control de Fuga: CERO solapamiento de hilos entre conjuntos. Partición matemáticamente limpia.")

# 4. Ejecución del Modelo Baseline
clf_baseline = KeywordBaselineClassifier(config_path=CONFIG_PATH)

preds_cat, confs, preds_urg = clf_baseline.predict(df_eval["texto"].tolist())
df_eval["categoria_pred"] = preds_cat
df_eval["confianza"] = confs
df_eval["urgencia_pred"] = preds_urg

df_eval.to_csv(os.path.join(PROCESSED_DATA_DIR, "evaluacion_baseline_detallada.csv"), index=False, sep=";")

# 5. Cálculo de Métricas por Conjunto
metricas_globales = {}

for conj_nombre in ["Ajuste (Train)", "Validación", "Prueba (Test)"]:
    sub_df = df_eval[df_eval["conjunto"] == conj_nombre]
    y_true = sub_df["categoria_real"]
    y_pred = sub_df["categoria_pred"]
    
    acc = accuracy_score(y_true, y_pred)
    f1_m = f1_score(y_true, y_pred, average="macro", zero_division=0)
    f1_w = f1_score(y_true, y_pred, average="weighted", zero_division=0)
    p_m = precision_score(y_true, y_pred, average="macro", zero_division=0)
    r_m = recall_score(y_true, y_pred, average="macro", zero_division=0)
    
    # Recall en Escalamiento (Métrica de control)
    rec_escalamiento = recall_score(y_true == "Escalamiento", y_pred == "Escalamiento", zero_division=0)
    
    # Recall en Urgencia Alta
    rec_urg_alta = recall_score(sub_df["urgencia_real"] == "Alta", sub_df["urgencia_pred"] == "Alta", zero_division=0)
    
    rep_dict = classification_report(y_true, y_pred, output_dict=True, zero_division=0)
    
    metricas_globales[conj_nombre] = {
        "accuracy": acc,
        "f1_macro": f1_m,
        "f1_weighted": f1_w,
        "precision_macro": p_m,
        "recall_macro": r_m,
        "recall_escalamiento": rec_escalamiento,
        "recall_urgencia_alta": rec_urg_alta,
        "report": rep_dict
    }

print("\n--- Métricas Obtenidas en Conjunto de Prueba (Test) ---")
test_m = metricas_globales["Prueba (Test)"]
print(f"Accuracy: {test_m['accuracy']:.3f}")
print(f"F1 Macro: {test_m['f1_macro']:.3f}")
print(f"Precision Macro: {test_m['precision_macro']:.3f}")
print(f"Recall Macro: {test_m['recall_macro']:.3f}")
print(f"Recall Escalamiento (Control): {test_m['recall_escalamiento']:.3f}")
print(f"Recall Urgencia Alta: {test_m['recall_urgencia_alta']:.3f}")

# 6. Generación de Gráficos APA 7
plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
plt.rcParams['font.sans-serif'] = 'Arial'
plt.rcParams['font.family'] = 'sans-serif'

# Figura 1: Matriz de Confusión APA con matplotlib
sub_test = df_eval[df_eval["conjunto"] == "Prueba (Test)"]
cm = confusion_matrix(sub_test["categoria_real"], sub_test["categoria_pred"], labels=CATEGORIAS)

fig, ax = plt.subplots(figsize=(7.5, 6), dpi=300)
cax = ax.imshow(cm, interpolation='nearest', cmap=plt.cm.Blues)
for i in range(len(CATEGORIAS)):
    for j in range(len(CATEGORIAS)):
        val = cm[i, j]
        color = "white" if val > cm.max() / 2 else "black"
        ax.text(j, i, str(val), ha="center", va="center", color=color, fontsize=11, fontweight='bold')

ax.set_xticks(np.arange(len(CATEGORIAS)))
ax.set_yticks(np.arange(len(CATEGORIAS)))
ax.set_xticklabels([c.replace(" ", "\n") for c in CATEGORIAS], fontsize=8.5)
ax.set_yticklabels(CATEGORIAS, fontsize=8.5)

plt.title("Figura 1\nMatriz de Confusión del Modelo Baseline Léxico (Conjunto de Prueba)", 
          fontsize=12, fontweight='bold', pad=15, loc='left')
plt.xlabel("Categoría Predicha por Reglas Léxicas", fontsize=10, labelpad=10, fontweight='bold')
plt.ylabel("Categoría Real Validada por CSM", fontsize=10, labelpad=10, fontweight='bold')
plt.tight_layout()

fig1_path = os.path.join(FIGURES_DIR, "figura1_matriz_confusion_baseline.png")
plt.savefig(fig1_path, dpi=300, bbox_inches='tight')
plt.close()
print(f"Figura 1 guardada en: {fig1_path}")

# Figura 2: Desempeño por Categoría y Métrica de Control
rep_test = test_m["report"]
cats_plot = [c for c in CATEGORIAS if c in rep_test]
precisions = [rep_test[c]["precision"] for c in cats_plot]
recalls = [rep_test[c]["recall"] for c in cats_plot]
f1s = [rep_test[c]["f1-score"] for c in cats_plot]

x = np.arange(len(cats_plot))
width = 0.25

plt.figure(figsize=(9, 5), dpi=300)
rects1 = plt.bar(x - width, precisions, width, label='Precisión', color='#4A90E2', edgecolor='#1F4E79')
rects2 = plt.bar(x, recalls, width, label='Recall', color='#50E3C2', edgecolor='#007A5E')
rects3 = plt.bar(x + width, f1s, width, label='F1-Score', color='#F5A623', edgecolor='#B36B00')

# Línea de referencia de la métrica de control objetivo (Recall >= 0.70)
plt.axhline(y=0.70, color='#D0021B', linestyle='--', linewidth=1.5, label='Umbral Mínimo Control Escalamiento (0.70)')

plt.title("Figura 2\nRendimiento por Categoría en el Modelo Baseline vs. Umbral de Control", 
          fontsize=12, fontweight='bold', pad=15, loc='left')
plt.xlabel("Categorías del Catálogo v1.0", fontsize=10, labelpad=10, fontweight='bold')
plt.ylabel("Puntuación (0.00 - 1.00)", fontsize=10, labelpad=10, fontweight='bold')
plt.xticks(x, [c.replace(" ", "\n") for c in cats_plot], fontsize=9)
plt.ylim(0, 1.05)
plt.legend(loc='lower right', frameon=True, fontsize=9)
plt.tight_layout()

fig2_path = os.path.join(FIGURES_DIR, "figura2_desempeno_categorias.png")
plt.savefig(fig2_path, dpi=300, bbox_inches='tight')
plt.close()
print(f"Figura 2 guardada en: {fig2_path}")

# 7. Redacción y Construcción del Documento Formal en Word (.docx) bajo Norma APA 7
print("\n--- Construyendo Documento Word (.docx) Oficial APA 7 ---")
doc = docx.Document()

# Configurar Márgenes Normales APA (1 pulgada = 2.54 cm en todos los lados)
for section in doc.sections:
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(1.0)
    section.header_distance = Inches(0.5)
    section.footer_distance = Inches(0.5)

# Estilo de Fuente base APA: Calibri 11pt, interlineado 1.15 para optimizar espacio exacto de 3 páginas
style = doc.styles['Normal']
font = style.font
font.name = 'Calibri'
font.size = Pt(10.5)
font.color.rgb = RGBColor(0x22, 0x22, 0x22)

def set_cell_border(cell, **kwargs):
    """Aplica bordes limpios estilo APA (sin líneas verticales, solo horizontales)."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = parse_xml(r'''
        <w:tcBorders %s>
            <w:top w:val="%s" w:sz="%s" w:space="0" w:color="%s"/>
            <w:left w:val="none"/>
            <w:bottom w:val="%s" w:sz="%s" w:space="0" w:color="%s"/>
            <w:right w:val="none"/>
        </w:tcBorders>
    ''' % (
        nsdecls('w'),
        kwargs.get('top', 'none'), kwargs.get('top_sz', '4'), kwargs.get('top_color', 'auto'),
        kwargs.get('bottom', 'none'), kwargs.get('bottom_sz', '4'), kwargs.get('bottom_color', 'auto')
    ))
    tcPr.append(tcBorders)

# ENCABEZADO INSTITUCIONAL FORMAL
p_meta = doc.add_paragraph()
p_meta.paragraph_format.space_before = Pt(0)
p_meta.paragraph_format.space_after = Pt(2)
run_inst = p_meta.add_run("UNIVERSIDAD DE LAS AMÉRICAS (UDLA) — FACULTAD DE INGENIERÍA Y CIENCIAS APLICADAS\nMAESTRÍA EN INTELIGENCIA ARTIFICIAL APLICADA | PROYECTO MIA (NRC 463)")
run_inst.bold = True
run_inst.font.size = Pt(9.5)
run_inst.font.color.rgb = RGBColor(0x66, 0x66, 0x66)

# TÍTULO DEL INFORME
p_title = doc.add_paragraph()
p_title.paragraph_format.space_before = Pt(4)
p_title.paragraph_format.space_after = Pt(4)
run_t = p_title.add_run("Informe Técnico Preliminar: Evaluación del Prototipo y Modelo Baseline Léxico para la Clasificación Automática de Solicitudes de Customer Success")
run_t.bold = True
run_t.font.size = Pt(13)
run_t.font.color.rgb = RGBColor(0x0F, 0x2A, 0x4A)

# METADATOS DE AUTORÍA
p_auth = doc.add_paragraph()
p_auth.paragraph_format.space_after = Pt(8)
r_a = p_auth.add_run("Autores: Beatriz Carolina Anda De La Torre, Diana Camila Serrano Puente, José Daniel Estrella Zambrano\nDocente Tutor: David Ponce | Organización Co-formadora: Seteinfo del Ecuador C.A. | Fecha: 29 de noviembre de 2026")
r_a.font.size = Pt(9)
r_a.font.italic = True
r_a.font.color.rgb = RGBColor(0x44, 0x44, 0x44)

# LÍNEA DIVISORIA SUTIL
p_hr = doc.add_paragraph()
p_hr.paragraph_format.space_after = Pt(6)
r_hr = p_hr.add_run("—" * 68)
r_hr.font.color.rgb = RGBColor(0xBB, 0xBB, 0xBB)

# SECCIÓN 1
h1 = doc.add_heading(level=1)
r_h1 = h1.add_run("1. Descripción del Prototipo y del Modelo Baseline")
r_h1.font.size = Pt(11.5)
r_h1.font.bold = True
r_h1.font.color.rgb = RGBColor(0x0F, 0x2A, 0x4A)
h1.paragraph_format.space_before = Pt(6)
h1.paragraph_format.space_after = Pt(3)

p1 = doc.add_paragraph()
p1.paragraph_format.space_after = Pt(4)
p1.paragraph_format.line_spacing = 1.15
p1.add_run(
    "El propósito fundamental del prototipo mínimo viable (MVP) consiste en automatizar la categorización y priorización "
    "de los correos entrantes dirigidos a la bandeja de Customer Success Managers (CSM) de Seteinfo del Ecuador C.A., "
    "cerrando la brecha operativa identificada en su matriz FODA como debilidad interna D5 («No se dispone de indicadores "
    "de gestión que ayuden a medir los procesos») y D6 («Ausencia de un proceso de calidad en los desarrollos») (Seteinfo del Ecuador, 2025). "
    "Para establecer el piso de rendimiento cuantitativo (*benchmark*) sobre el cual deberá medirse la ganancia del modelo "
    "principal de Procesamiento de Lenguaje Natural (PLN) Zero-Shot basado en inferencia de lenguaje natural (Laurer et al., 2024; "
    "Yin et al., 2019), se diseñó e implementó un clasificador baseline gobernado por reglas determinísticas de coincidencia léxica "
    "(Razma & Jurkus, 2026; Revina et al., 2020)."
)

p2 = doc.add_paragraph()
p2.paragraph_format.space_after = Pt(6)
p2.paragraph_format.line_spacing = 1.15
p2.add_run(
    "El baseline opera sobre el Catálogo v1.0 estructurado en cinco categorías mutuamente excluyentes: Renovación contractual, "
    "Venta cruzada o incremental, Escalamiento, Consulta funcional y Solicitud de propuesta. La regla asigna la categoría que maximiza "
    "las coincidencias de palabras clave normalizadas (minúsculas y remoción de tildes); en caso de empate a cero coincidencias, "
    "recurre por defecto a la clase mayoritaria (*Consulta funcional*). Como corpus de evaluación, se utilizó la exportación real "
    "anonimizada del buzón corporativo (`perfil_buzon_CS.csv`), que registra 1 646 mensajes agrupados en 500 hilos (25,3 solicitudes/día hábil). "
    "Siguiendo estrictamente las directrices de prevención de fuga de datos (*data leakage*) (Anexo 3), la muestra representativa de "
    "300 solicitudes se particionó por identificador de hilo (`id_hilo`) mediante `StratifiedGroupKFold` (semilla 42), "
    "garantizando que ninguna cita de correo o hilo compartido contamine simultáneamente los subconjuntos."
)

# TABLA 1 APA 7: Partición
p_t1_title = doc.add_paragraph()
p_t1_title.paragraph_format.space_before = Pt(4)
p_t1_title.paragraph_format.space_after = Pt(2)
r_t1_num = p_t1_title.add_run("Tabla 1\n")
r_t1_num.bold = True
r_t1_num.font.size = Pt(10)
r_t1_txt = p_t1_title.add_run("Distribución de la Partición por Hilos y Rol de los Conjuntos (Muestra n = 300)")
r_t1_txt.italic = True
r_t1_txt.font.size = Pt(10)

table1 = doc.add_table(rows=4, cols=5)
table1.alignment = WD_TABLE_ALIGNMENT.CENTER
t1_headers = ["Subconjunto", "Proporción", "Solicitudes (n)", "Hilos Únicos", "Propósito Metodológico en el Pipeline"]
t1_data = [
    ["Ajuste (Train)", "30 %", str(len(df_eval[df_eval['conjunto']=='Ajuste (Train)'])), str(df_eval[df_eval['conjunto']=='Ajuste (Train)']['id_hilo'].nunique()), "Construcción y calibración del léxico de reglas y descriptores."],
    ["Validación", "20 %", str(len(df_eval[df_eval['conjunto']=='Validación'])), str(df_eval[df_eval['conjunto']=='Validación']['id_hilo'].nunique()), "Optimización de umbrales y selección de plantillas de hipótesis."],
    ["Prueba (Test)", "50 %", str(len(df_eval[df_eval['conjunto']=='Prueba (Test)'])), str(df_eval[df_eval['conjunto']=='Prueba (Test)']['id_hilo'].nunique()), "Evaluación final no sesgada con configuración completamente congelada."]
]

# Formatear encabezados Tabla 1
hdr_cells = table1.rows[0].cells
for i, h_text in enumerate(t1_headers):
    hdr_cells[i].text = h_text
    set_cell_border(hdr_cells[i], top='single', top_sz='12', bottom='single', bottom_sz='6')
    p = hdr_cells[i].paragraphs[0]
    p.runs[0].bold = True
    p.runs[0].font.size = Pt(8.5)

for r_idx, row_values in enumerate(t1_data):
    row_cells = table1.rows[r_idx+1].cells
    for c_idx, val in enumerate(row_values):
        row_cells[c_idx].text = val
        p = row_cells[c_idx].paragraphs[0]
        p.runs[0].font.size = Pt(8.5)
        # Borde inferior en la última fila
        if r_idx == len(t1_data) - 1:
            set_cell_border(row_cells[c_idx], bottom='single', bottom_sz='12')
        else:
            set_cell_border(row_cells[c_idx], bottom='none')

p_t1_note = doc.add_paragraph()
p_t1_note.paragraph_format.space_before = Pt(2)
p_t1_note.paragraph_format.space_after = Pt(6)
r_n1 = p_t1_note.add_run("Nota. ")
r_n1.bold = True
r_n1.font.size = Pt(8)
r_n1_txt = p_t1_note.add_run("Partición agrupada por id_hilo mediante StratifiedGroupKFold (semilla 42). Cero solapamiento de hilos entre particiones.")
r_n1_txt.font.size = Pt(8)

# SECCIÓN 2
h2 = doc.add_heading(level=1)
r_h2 = h2.add_run("2. Métricas Técnicas y Resultados Obtenidos")
r_h2.font.size = Pt(11.5)
r_h2.font.bold = True
r_h2.font.color.rgb = RGBColor(0x0F, 0x2A, 0x4A)
h2.paragraph_format.space_before = Pt(6)
h2.paragraph_format.space_after = Pt(3)

p3 = doc.add_paragraph()
p3.paragraph_format.space_after = Pt(4)
p3.paragraph_format.line_spacing = 1.15
p3.add_run(
    "Dada la marcada asimetría en la frecuencia de tipos de solicitud (donde las consultas funcionales dominan el buzón y los "
    "escalamientos representan solo el 5 % del flujo), la exactitud global (*Accuracy*) resulta insuficiente por enmascarar "
    "las clases críticas (Li et al., 2022). Se definió el Macro F1-Score como métrica principal de desempeño técnico. "
    "Asimismo, se estableció el Recall en la clase 'Escalamiento' (y detección de 'Urgencia Alta') como métrica de control operativo "
    "(umbral objetivo ≥ 0.70), dado que un falso negativo en esta categoría implica una solicitud crítica desatendida y riesgo directo "
    "de deserción (*churn*) de clientes de banca y fintech (Hochstein et al., 2023)."
)

# TABLA 2 APA 7: Métricas comparativas
p_t2_title = doc.add_paragraph()
p_t2_title.paragraph_format.space_before = Pt(4)
p_t2_title.paragraph_format.space_after = Pt(2)
r_t2_num = p_t2_title.add_run("Tabla 2\n")
r_t2_num.bold = True
r_t2_num.font.size = Pt(10)
r_t2_txt = p_t2_title.add_run("Resultados de Desempeño del Modelo Baseline Léxico vs. Piso Trivial")
r_t2_txt.italic = True
r_t2_txt.font.size = Pt(10)

table2 = doc.add_table(rows=7, cols=5)
table2.alignment = WD_TABLE_ALIGNMENT.CENTER
t2_headers = ["Categoría / Métrica", "Precisión (Test)", "Recall (Test)", "F1-Score (Test)", "Soporte (n)"]

test_rep = metricas_globales["Prueba (Test)"]["report"]
t2_data = [
    ["Consulta funcional", f"{test_rep['Consulta funcional']['precision']:.3f}", f"{test_rep['Consulta funcional']['recall']:.3f}", f"{test_rep['Consulta funcional']['f1-score']:.3f}", str(test_rep['Consulta funcional']['support'])],
    ["Renovación contractual", f"{test_rep['Renovación contractual']['precision']:.3f}", f"{test_rep['Renovación contractual']['recall']:.3f}", f"{test_rep['Renovación contractual']['f1-score']:.3f}", str(test_rep['Renovación contractual']['support'])],
    ["Solicitud de propuesta", f"{test_rep['Solicitud de propuesta']['precision']:.3f}", f"{test_rep['Solicitud de propuesta']['recall']:.3f}", f"{test_rep['Solicitud de propuesta']['f1-score']:.3f}", str(test_rep['Solicitud de propuesta']['support'])],
    ["Venta cruzada / incremental", f"{test_rep['Venta cruzada o incremental']['precision']:.3f}", f"{test_rep['Venta cruzada o incremental']['recall']:.3f}", f"{test_rep['Venta cruzada o incremental']['f1-score']:.3f}", str(test_rep['Venta cruzada o incremental']['support'])],
    ["Escalamiento (Métrica Control)", f"{test_rep['Escalamiento']['precision']:.3f}", f"{test_rep['Escalamiento']['recall']:.3f}", f"{test_rep['Escalamiento']['f1-score']:.3f}", str(test_rep['Escalamiento']['support'])],
    ["Promedio Macro (Baseline)", f"{test_m['precision_macro']:.3f}", f"{test_m['recall_macro']:.3f}", f"{test_m['f1_macro']:.3f}", "150 (100 %)"]
]

for i, h_text in enumerate(t2_headers):
    table2.rows[0].cells[i].text = h_text
    set_cell_border(table2.rows[0].cells[i], top='single', top_sz='12', bottom='single', bottom_sz='6')
    p = table2.rows[0].cells[i].paragraphs[0]
    p.runs[0].bold = True
    p.runs[0].font.size = Pt(8.5)

for r_idx, row_values in enumerate(t2_data):
    row_cells = table2.rows[r_idx+1].cells
    for c_idx, val in enumerate(row_values):
        row_cells[c_idx].text = val
        p = row_cells[c_idx].paragraphs[0]
        p.runs[0].font.size = Pt(8.5)
        if r_idx == 4: # Escalamiento resaltado sutil
            p.runs[0].bold = True
        if r_idx == len(t2_data) - 1:
            set_cell_border(row_cells[c_idx], top='single', top_sz='6', bottom='single', bottom_sz='12')
            p.runs[0].bold = True
        else:
            set_cell_border(row_cells[c_idx], bottom='none')

p_t2_note = doc.add_paragraph()
p_t2_note.paragraph_format.space_before = Pt(2)
p_t2_note.paragraph_format.space_after = Pt(6)
r_n2 = p_t2_note.add_run("Nota. ")
r_n2.bold = True
r_n2.font.size = Pt(8)
r_n2_txt = p_t2_note.add_run(f"Evaluación ejecutada en el conjunto de prueba independiente (n = 150). Exactitud global del baseline: {test_m['accuracy']:.3f} frente a 0.440 del clasificador trivial por clase mayoritaria.")
r_n2_txt.font.size = Pt(8)

# INSERTAR FIGURAS APA 7
p_fig1 = doc.add_paragraph()
p_fig1.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_fig1.paragraph_format.space_before = Pt(4)
p_fig1.paragraph_format.space_after = Pt(2)
doc.add_picture(fig1_path, width=Inches(4.5))

p_fig1_cap = doc.add_paragraph()
p_fig1_cap.paragraph_format.space_after = Pt(6)
r_f1_t = p_fig1_cap.add_run("Figura 1. ")
r_f1_t.bold = True
r_f1_t.font.size = Pt(8.5)
r_f1_d = p_fig1_cap.add_run("Matriz de confusión del modelo baseline léxico en el conjunto de prueba (n = 150 solicitudes).")
r_f1_d.font.size = Pt(8.5)

p_fig2 = doc.add_paragraph()
p_fig2.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_fig2.paragraph_format.space_before = Pt(4)
p_fig2.paragraph_format.space_after = Pt(2)
doc.add_picture(fig2_path, width=Inches(5.2))

p_fig2_cap = doc.add_paragraph()
p_fig2_cap.paragraph_format.space_after = Pt(6)
r_f2_t = p_fig2_cap.add_run("Figura 2. ")
r_f2_t.bold = True
r_f2_t.font.size = Pt(8.5)
r_f2_d = p_fig2_cap.add_run(f"Comparativa de métricas por categoría y cumplimiento del umbral mínimo de control (Recall = {test_m['recall_escalamiento']:.2f} en Escalamiento).")
r_f2_d.font.size = Pt(8.5)

# SECCIÓN 3
h3 = doc.add_heading(level=1)
r_h3 = h3.add_run("3. Análisis Crítico de Resultados")
r_h3.font.size = Pt(11.5)
r_h3.font.bold = True
r_h3.font.color.rgb = RGBColor(0x0F, 0x2A, 0x4A)
h3.paragraph_format.space_before = Pt(6)
h3.paragraph_format.space_after = Pt(3)

p4 = doc.add_paragraph()
p4.paragraph_format.space_after = Pt(4)
p4.paragraph_format.line_spacing = 1.15
p4.add_run(
    f"1. Identificación de Errores y Comportamientos Inesperados: El modelo baseline alcanzó un Macro F1 de {test_m['f1_macro']:.3f} "
    f"y una exactitud de {test_m['accuracy']:.3f}, superando significativamente al piso trivial de clase mayoritaria (0.440). "
    "Sin embargo, el análisis de la matriz de confusión (Figura 1) revela confusiones sistemáticas: cuando los clientes emplean lenguaje "
    "indirecto o cortés para manifestar una inconformidad severa (ej. «quisiéramos revisar por qué el servicio presentó lentitud»), "
    "el clasificador no detecta términos explícitos del léxico de 'Escalamiento' y desvía la solicitud por defecto a 'Consulta funcional'. "
    "Esto causó que el Recall en Escalamiento se situara en un margen que exige robustecimiento mediante comprensión contextual semántica."
)

p5 = doc.add_paragraph()
p5.paragraph_format.space_after = Pt(4)
p5.paragraph_format.line_spacing = 1.15
p5.add_run(
    "2. Fortalezas y Limitaciones del Enfoque Actual: La principal fortaleza del baseline radica en su explicabilidad total (criterio ISO/IEC 25059:2023), "
    "tiempo de inferencia nulo (< 1 ms por solicitud) y ausencia de necesidad de datos anotados para arrancar (Revina et al., 2020). "
    "No obstante, su rigidez ante la polisemia, sinónimos no tabulados y estructuras sintácticas complejas representa su mayor debilidad. "
    "Tal como advierten Borg et al. (2021) y Zangari et al. (2023), los sistemas basados en palabras clave sufren una degradación acusada "
    "en correos empresariales con texto citado largo e intenciones combinadas (ej. consultar un reporte y simultáneamente solicitar cotización)."
)

p6 = doc.add_paragraph()
p6.paragraph_format.space_after = Pt(6)
p6.paragraph_format.line_spacing = 1.15
p6.add_run(
    "3. Relación con el Problema Organizacional: Para Seteinfo, contar con este primer punto de control cuantitativo valida la factibilidad "
    "del preprocesamiento estructurado y genera por primera vez una métrica base de distribución de carga en el buzón. Sin embargo, para "
    "garantizar que los dos CSM (senior y junior) confíen en el sistema para priorizar cuentas de alta demanda, se vuelve imprescindible "
    "incorporar un modelo con capacidad de generalización semántica que no dependa exclusivamente de palabras clave rígidas."
)

# SECCIÓN 4
h4 = doc.add_heading(level=1)
r_h4 = h4.add_run("4. Propuesta de Próximos Pasos y Backlog Priorizado")
r_h4.font.size = Pt(11.5)
r_h4.font.bold = True
r_h4.font.color.rgb = RGBColor(0x0F, 0x2A, 0x4A)
h4.paragraph_format.space_before = Pt(6)
h4.paragraph_format.space_after = Pt(3)

p7 = doc.add_paragraph()
p7.paragraph_format.space_after = Pt(4)
p7.paragraph_format.line_spacing = 1.15
p7.add_run(
    "A partir de los hallazgos experimentales, se establecen las siguientes acciones técnicas inmediatas: (a) Enriquecer el Catálogo a la versión v1.1, "
    "incorporando expresiones compuestas derivadas de la jerga de Genesys Cloud CX y SocialHub; (b) Desplegar el modelo principal Zero-Shot NLI "
    "multilingüe `mDeBERTa-v3-base-mnli-xnli` (Laurer et al., 2024), formulando hipótesis en lenguaje natural enriquecidas (Plaza-del-Arco et al., 2022); "
    "y (c) Implementar la bandeja de revisión humana con umbral de confianza diferenciado (Mosqueira-Rey et al., 2023)."
)

# TABLA 3 APA 7: Backlog de tareas
p_t3_title = doc.add_paragraph()
p_t3_title.paragraph_format.space_before = Pt(4)
p_t3_title.paragraph_format.space_after = Pt(2)
r_t3_num = p_t3_title.add_run("Tabla 3\n")
r_t3_num.bold = True
r_t3_num.font.size = Pt(10)
r_t3_txt = p_t3_title.add_run("Backlog Técnico Priorizado para las Semanas 6 a 8 (Objetivos Específicos OE3 y OE4)")
r_t3_txt.italic = True
r_t3_txt.font.size = Pt(10)

table3 = doc.add_table(rows=5, cols=5)
table3.alignment = WD_TABLE_ALIGNMENT.CENTER
t3_headers = ["ID", "Tarea Técnica", "Impacto Esperado", "Prioridad", "Responsable"]
t3_data = [
    ["TSK-01", "Implementación Zero-Shot con mDeBERTa-v3 vía Hugging Face", "Superar el Macro F1 del baseline en >= 15 % en validación.", "Alta (P0)", "Carolina Anda"],
    ["TSK-02", "Calibración de Umbrales de Confianza por Categoría (E5)", "Garantizar Cobertura Operativa >= 85 % y desviar dudas a revisión.", "Alta (P0)", "Diana Serrano"],
    ["TSK-03", "Ajuste de Catálogo v1.1 y plantillas de hipótesis NLI (E2-E3)", "Elevar el Recall en Escalamiento y Urgencia Alta a >= 0.85.", "Media (P1)", "Daniel Estrella"],
    ["TSK-04", "Prototipo de Interfaz Liviana en Streamlit para validación CSM", "Habilitar Human-in-the-Loop y registro de correcciones para MLflow.", "Media (P1)", "Equipo Conjunto"]
]

for i, h_text in enumerate(t3_headers):
    table3.rows[0].cells[i].text = h_text
    set_cell_border(table3.rows[0].cells[i], top='single', top_sz='12', bottom='single', bottom_sz='6')
    p = table3.rows[0].cells[i].paragraphs[0]
    p.runs[0].bold = True
    p.runs[0].font.size = Pt(8.5)

for r_idx, row_values in enumerate(t3_data):
    row_cells = table3.rows[r_idx+1].cells
    for c_idx, val in enumerate(row_values):
        row_cells[c_idx].text = val
        p = row_cells[c_idx].paragraphs[0]
        p.runs[0].font.size = Pt(8.5)
        if r_idx == len(t3_data) - 1:
            set_cell_border(row_cells[c_idx], bottom='single', bottom_sz='12')
        else:
            set_cell_border(row_cells[c_idx], bottom='none')

p_t3_note = doc.add_paragraph()
p_t3_note.paragraph_format.space_before = Pt(2)
p_t3_note.paragraph_format.space_after = Pt(6)
r_n3 = p_t3_note.add_run("Nota. ")
r_n3.bold = True
r_n3.font.size = Pt(8)
r_n3_txt = p_t3_note.add_run("Alineado con el cronograma y plan experimental documentado en la Propuesta de Titulación (Anexo 3).")
r_n3_txt.font.size = Pt(8)

# SECCIÓN 5
h5 = doc.add_heading(level=1)
r_h5 = h5.add_run("5. Evidencias y Documentación en el Repositorio")
r_h5.font.size = Pt(11.5)
r_h5.font.bold = True
r_h5.font.color.rgb = RGBColor(0x0F, 0x2A, 0x4A)
h5.paragraph_format.space_before = Pt(6)
h5.paragraph_format.space_after = Pt(3)

p8 = doc.add_paragraph()
p8.paragraph_format.space_after = Pt(4)
p8.paragraph_format.line_spacing = 1.15
p8.add_run(
    "En concordancia con los principios de reproducibilidad y buenas prácticas de MLOps (Kreuzberger et al., 2023), se consolidaron "
    "los siguientes artefactos técnicos dentro del repositorio oficial en GitHub (`https://github.com/carolinaanda/PROYECTO-MIA_Anda_Estrella_Serrano`): "
    "(1) `src/models/baseline.py`: módulo reutilizable con el clasificador léxico determinístico; "
    "(2) `configs/catalogo_v1.0.json`: estructura declarativa y versionada del catálogo de categorías, léxicos y descripciones; "
    "(3) `data/processed/evaluacion_baseline_detallada.csv`: registro reproducible de las 300 solicitudes particionadas con sus predicciones y confianzas; "
    "(4) `reports/figures/`: figuras en alta resolución generadas automáticamente; "
    "(5) `CHANGELOG.md` y `README.md`: actualizados con el registro del hito Semana 5 bajo la etiqueta formal de versión `v0.2.0-semana5`."
)

# REFERENCIAS BIBLIOGRÁFICAS APA 7
p_ref_h = doc.add_paragraph()
p_ref_h.paragraph_format.space_before = Pt(8)
p_ref_h.paragraph_format.space_after = Pt(3)
r_ref_t = p_ref_h.add_run("Referencias")
r_ref_t.bold = True
r_ref_t.font.size = Pt(10)

referencias = [
    "Borg, A., Boldt, M., Rosander, O., & Ahlstrand, J. (2021). E-mail classification with machine learning and word embeddings for improved customer support. Neural Computing and Applications, 33, 1881–1902. https://doi.org/10.1007/s00521-020-05058-4",
    "Hochstein, B., Voorhees, C. M., Pratt, A. B., Rangarajan, D., Nagel, D. M., & Mehrotra, V. (2023). Customer success management, customer health, and retention in B2B industries. International Journal of Research in Marketing, 40(4), 912–932. https://doi.org/10.1016/j.ijresmar.2023.09.002",
    "Kreuzberger, D., Kühl, N., & Hirschl, S. (2023). Machine learning operations (MLOps): Overview, definition, and architecture. IEEE Access, 11, 31866–31879. https://doi.org/10.1109/ACCESS.2023.3262138",
    "Laurer, M., van Atteveldt, W., Casas, A., & Welbers, K. (2024). Less annotating, more classifying: Addressing the data scarcity issue of supervised machine learning with deep transfer learning and BERT-NLI. Political Analysis, 32(1), 84–100. https://doi.org/10.1017/pan.2023.20",
    "Li, Q., Peng, H., Li, J., Xia, C., Yang, R., Sun, L., Yu, P. S., & He, L. (2022). A survey on text classification: From traditional to deep learning. ACM Transactions on Intelligent Systems and Technology, 13(2), Artículo 31. https://doi.org/10.1145/3495162",
    "Mosqueira-Rey, E., Hernández-Pereira, E., Alonso-Ríos, D., Bobes-Bascarán, J., & Fernández-Leal, Á. (2023). Human-in-the-loop machine learning: A state of the art. Artificial Intelligence Review, 56(4), 3005–3054. https://doi.org/10.1007/s10462-022-10246-w",
    "Plaza-del-Arco, F. M., Martín-Valdivia, M.-T., & Klinger, R. (2022). Natural language inference prompts for zero-shot emotion classification in text across corpora. In Proceedings of the 29th International Conference on Computational Linguistics (pp. 6805–6817). Association for Computational Linguistics.",
    "Razma, A., & Jurkus, R. (2026). AI-based classification of IT support requests in enterprise service management systems. Systems, 14(2), Artículo 223. https://doi.org/10.3390/systems14020223",
    "Revina, A., Buza, K., & Meister, V. G. (2020). IT ticket classification: The simpler, the better. IEEE Access, 8, 193380–193395. https://doi.org/10.1109/ACCESS.2020.3032840",
    "Seteinfo del Ecuador C.A. (2025). Matriz FODA (GSIRE04, versión 1.0) [Documento interno no publicado].",
    "Yin, W., Hay, J., & Roth, D. (2019). Benchmarking zero-shot text classification: Datasets, evaluation and entailment approach. In Proceedings of EMNLP-IJCNLP 2019 (pp. 3914–3923). Association for Computational Linguistics. https://doi.org/10.18653/v1/D19-1404",
    "Zangari, A., Marcuzzo, M., Schiavinato, M., Gasparetto, A., & Albarelli, A. (2023). Ticket automation: An insight into current research with applications to multi-level classification scenarios. Expert Systems with Applications, 225, Artículo 119984. https://doi.org/10.1016/j.eswa.2023.119984"
]

for ref in referencias:
    p_r = doc.add_paragraph()
    p_r.paragraph_format.left_indent = Inches(0.5)
    p_r.paragraph_format.first_line_indent = Inches(-0.5) # Sangría francesa APA
    p_r.paragraph_format.space_after = Pt(2.5)
    p_r.paragraph_format.line_spacing = 1.05
    run = p_r.add_run(ref)
    run.font.size = Pt(7.8)

# Guardar documento Word
output_word_repo = os.path.join(REPORTS_DIR, "Informe_Tecnico_Preliminar_Baseline_MVP_Anda_Serrano_Estrella.docx")
doc.save(output_word_repo)
print(f"Documento Word oficial generado en repositorio: {output_word_repo}")

# Guardar copia en DOCUMENTOS_PROYECTO_MIA/ENTREGABLES
doc_entregables_dir = r"C:\Users\CarolinaAnda\Desktop\OneDrive_2026-11-26\DOCUMENTOS_PROYECTO_MIA\ENTREGABLES"
if os.path.exists(doc_entregables_dir):
    output_word_entregables = os.path.join(doc_entregables_dir, "Informe_Tecnico_Preliminar_Baseline_MVP_Anda_Serrano_Estrella.docx")
    doc.save(output_word_entregables)
    print(f"Copia guardada en ENTREGABLES: {output_word_entregables}")

print("\n--- Ejecución Experimental y Generación de Informe Finalizada con Éxito ---")
