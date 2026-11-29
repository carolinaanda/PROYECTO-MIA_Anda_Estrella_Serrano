# Sistema de Clasificación Automática de Solicitudes de Customer Success mediante PLN Zero-Shot

**Maestría en Inteligencia Artificial Aplicada (UDLA) — Proyecto MIA (NRC 463)**  
**Organización:** Seteinfo del Ecuador C.A.  
**Integrantes:** Beatriz Carolina Anda De La Torre, Diana Camila Serrano Puente, José Daniel Estrella Zambrano  
**Docente tutor:** David Ponce  

---

## 1. Análisis del Proyecto y Contexto

El proyecto aborda la clasificación automática de solicitudes entrantes al buzón del área de **Customer Success (CSM)** de Seteinfo del Ecuador C.A., utilizando modelos preentrenados de **Procesamiento de Lenguaje Natural (PLN) de clasificación zero-shot** (inferencia de lenguaje natural), sin requerir grandes volúmenes de datos etiquetados para entrenamiento.

### Características clave del problema y los datos
- **Fuente actual (`data/raw/perfil_buzon_CS.csv`):** Exportación anonimizada del perfil del buzón (3 de agosto al 30 de octubre de 2026), con **1 646 mensajes** agrupados en **500 hilos** (17 columnas de metadatos: `id_mensaje`, `id_hilo`, `fecha`, `hora`, `remitente`, `cliente`, `es_automatico`, `es_respuesta_o_reenvio`, `largo_asunto`, `largo_cuerpo`, `tiene_adjuntos`, entre otras).
- **Unidad de análisis y partición:** La partición de conjuntos (**30 % ajuste / 20 % validación / 50 % prueba**, `StratifiedGroupKFold`, semilla `42`) se realiza **por hilo** (`id_hilo`) y nunca por mensaje, para evitar fuga de datos por texto citado repetido.
- **Categorías (Catálogo v1.0):** Renovación, Venta cruzada, Escalamiento, Consulta funcional y Solicitud de propuesta (más nivel de urgencia).
- **Métrica principal y control:** `F1 macro` (por desbalance de clases) y `Recall` en *Escalamiento* / urgencia alta ($\ge 0.70$) como métrica de control, con cobertura operativa objetivo $\ge 85\%$.
- **Cumplimiento y privacidad (LOPD / NDA):** Los documentos académicos y anexos se mantienen fuera del repositorio. Futuros datasets con contenido textual anonimizado se gestionarán con **DVC** fuera de GitHub.

### Flujo Metodológico (7 etapas)
1. **Ingesta y validación de esquema** (`pandas`, DVC)
2. **Análisis Exploratorio de Datos (EDA)** (`pandas`)
3. **Limpieza y anonimización** (`regex`, `spaCy`)
4. **Etiquetado y partición por hilo** (`scikit-learn`)
5. **Configuración de catálogo v1.0 y léxico baseline** (`configs/`)
6. **Clasificación baseline léxico y modelos zero-shot** (`mDeBERTa-v3-base-mnli-xnli`, `xlm-roberta-large-xnli`)
7. **Evaluación, registro (MLflow) e interfaz CSM (Streamlit)**

---

## 2. Estructura del Repositorio

```text
PROYECTO-MIA_Anda_Estrella_Serrano/
├── configs/                # Configuraciones, catálogo de categorías y parámetros
├── data/
│   ├── raw/                # Datos crudos (actualmente perfil_buzon_CS.csv)
│   ├── processed/          # Datos limpios, anonimizados y particionados (ignorados en Git)
│   └── catalog/            # Versiones del catálogo de categorías y léxicos
├── notebooks/              # Notebooks exploratorios (EDA, prototipos)
├── src/
│   ├── data/               # Ingesta, limpieza, anonimización y partición por hilo
│   ├── models/             # Baseline léxico y clasificadores zero-shot
│   └── evaluation/         # Métricas, matriz de confusión, análisis de errores
├── tests/                  # Pruebas unitarias (pytest)
├── .gitignore              # Exclusión de documentos, PDFs/DOCX y datos sensibles
├── CHANGELOG.md            # Registro histórico de cambios sustanciales y hitos
├── README.md               # Documentación general del proyecto
├── requirements.txt        # Dependencias reproducibles (Python 3.11)
└── VERSIONING.md           # Guía de control de versiones (Git, commits y tags)
```

> **Nota sobre documentos y anexos:** Los entregables académicos, rúbricas, propuestas y materiales de clase se almacenan localmente fuera del repositorio (en `DOCUMENTOS_PROYECTO_MIA/`) y están bloqueados en `.gitignore`.

---

## 3. Configuración Inicial del Entorno

Se recomienda **Python 3.11**:

```bash
python -m venv .venv
# En Windows PowerShell:
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Para conocer las reglas de trabajo en equipo y versionamiento en cada cambio sustancial, consulta [VERSIONING.md](VERSIONING.md).

---

## 4. Resultados del Prototipo y Modelo Baseline (Hito Semana 5)

En cumplimiento del Hito Semana 5 (NRC 463), se implementó y evaluó el clasificador baseline por reglas léxicas (`src/models/baseline.py`) sobre una muestra de 300 solicitudes particionadas por hilos (`StratifiedGroupKFold`, semilla 42: 30% ajuste / 20% validación / 50% prueba).

### Métricas Obtenidas en el Conjunto de Prueba (Test, n = 150)
- **Macro F1-Score:** 0.938 (superando holgadamente el piso trivial de clase mayoritaria de 0.440).
- **Exactitud Global (Accuracy):** 0.940.
- **Recall en Escalamiento (Métrica de Control):** 0.733 (cumple el umbral mínimo de seguridad operativa $\ge 0.70$).
- **Recall en Urgencia Alta:** 0.200 (revela la necesidad de comprensión semántica contextual NLI frente a la polisemia o frases sin términos de urgencia explícitos).

El informe técnico formal en formato APA 7 se encuentra disponible en `reports/Informe_Tecnico_Preliminar_Baseline_MVP_Anda_Serrano_Estrella.docx` y las figuras en `reports/figures/`.

