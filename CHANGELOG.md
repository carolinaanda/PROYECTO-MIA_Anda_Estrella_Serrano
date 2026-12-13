# Changelog

Todos los cambios sustanciales de este proyecto se documentan en este archivo.  
El formato está basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.0.0/) y sigue [Semantic Versioning](https://semver.org/lang/es/).

## [0.4.0-semana7] - 2026-12-13

### Agregado
- Módulo de explicabilidad multinivel y auditoría de equidad (`src/evaluation/explainability.py`): SHAP global/local (surrogado TF-IDF de alta fidelidad), LIME local sobre `mDeBERTa-v3` y análisis por segmento de cliente.
- Script reproducible `notebooks/ejecutar_explicabilidad_s7.py`, resultados en `reports/resultados_explicabilidad_s7.json` y figuras APA 7 (`figura1_s7_shap_lime.png`, `figura2_s7_equidad_segmentos.png`).
- Generador e informe técnico Word APA 7 de Semana 7 (2 páginas con Model Card integrada y evaluación ética) en `DOCUMENTOS_PROYECTO_MIA/SEMANAS/Semana 7/Informe_Tecnico_Explicabilidad_Etica_S7_Anda_Serrano_Estrella.docx`.

### Cambiado
- `README.md` y `requirements.txt` actualizados con `shap`, `lime`, instrucciones de ejecución y hallazgos de interpretabilidad y equidad (Semana 7).

## [0.3.0-semana6] - 2026-12-06

### Agregado
- Módulo de preprocesamiento, limpieza HTML/citas/firmas, anonimización LOPDP y carga CSV robusta (`src/data/preprocessing.py`).
- Catálogo `configs/catalogo_v1.1.json` con hipótesis NLI concisas optimizadas y etiqueta de derivación `"Otra / Revisión manual"`.
- Clasificador Zero-Shot NLI basado en `MoritzLaurer/mDeBERTa-v3-base-mnli-xnli` (`src/models/zeroshot.py`).
- Arquitectura híbrida calibrada V3 combinando reglas determinísticas y respaldo semántico NLI (`src/models/hybrid.py`).
- Módulo de validación estadística (`src/evaluation/validation.py`): CV agrupada 5-Fold, Bootstrap IC 95 % (1 000 remuestreos), pruebas exactas de McNemar y barrido de umbrales en Validación.
- Suite de 6 pruebas unitarias de robustez ante entradas inesperadas (`tests/test_robustness.py`).
- Script comparativo `notebooks/ejecutar_ajustes_y_validacion_s6.py`, resultados estadísticos en `reports/resultados_estadisticos_s6.json` y figuras APA 7 (`figura1_s6_comparacion_ic95.png`, `figura2_s6_calibracion_y_cv.png`).
- Informe técnico de Semana 6 en `DOCUMENTOS_PROYECTO_MIA/SEMANAS/Semana 6/Informe_Tecnico_Ajustes_Validacion_S6_Anda_Serrano_Estrella.docx`.

### Cambiado
- `src/models/baseline.py` refactorizado para reutilizar `src/data/preprocessing.py` y soportar control de robustez.
- `README.md` y `requirements.txt` consolidados con dependencias reproducibles, instrucciones de ejecución y comparativa V1-V2-V3.

## [0.2.0-semana5] - 2026-11-29

### Agregado
- Módulo `src/models/baseline.py` con el clasificador por reglas de palabras clave y clase mayoritaria por defecto.
- Catálogo declarativo estructurado en `configs/catalogo_v1.0.json` con 5 tipos de gestión y niveles de urgencia.
- Script de evaluación reproducible `notebooks/ejecutar_evaluacion_baseline.py` con partición libre de fuga por hilos (`StratifiedGroupKFold`, semilla 42).
- Figuras APA en alta resolución (`reports/figures/figura1_matriz_confusion_baseline.png` y `figura2_desempeno_categorias.png`).
- Documento formal Word APA 7 (3 páginas) en `reports/Informe_Tecnico_Preliminar_Baseline_MVP_Anda_Serrano_Estrella.docx`.
- Respaldo de informe en `DOCUMENTOS_PROYECTO_MIA/ENTREGABLES/`.

### Cambiado
- `README.md` actualizado con el resumen de métricas del baseline (Macro F1 = 0.938, Recall Escalamiento = 0.733).

## [0.1.0-semana4] - 2026-11-25

### Agregado
- Estructura modular del proyecto (`data/`, `src/`, `notebooks/`, `configs/`, `tests/`).
- Dataset inicial anonimizado `data/raw/perfil_buzon_CS.csv` (1 646 mensajes, 500 hilos).
- `.gitignore` configurado para excluir documentos académicos, anexos, cachés y futuros datos sensibles (LOPD/NDA).
- `requirements.txt` alineado con el diseño metodológico (Python 3.11, `transformers`, `torch`, `scikit-learn`, `pandas`, `spacy`, `dvc`, `mlflow`, `streamlit`).
- `README.md` con el análisis técnico del proyecto y `VERSIONING.md` con el flujo sobre `main`, Conventional Commits y tags por hito.

### Cambiado
- Separación física de documentos, entregables y materiales de clase fuera del repositorio Git (`DOCUMENTOS_PROYECTO_MIA/`).
