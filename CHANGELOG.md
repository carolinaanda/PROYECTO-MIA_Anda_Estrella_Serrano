# Changelog

Todos los cambios sustanciales de este proyecto se documentan en este archivo.  
El formato está basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.0.0/) y sigue [Semantic Versioning](https://semver.org/lang/es/).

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
