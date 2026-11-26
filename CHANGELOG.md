# Changelog

Todos los cambios sustanciales de este proyecto se documentan en este archivo.  
El formato está basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.0.0/) y sigue [Semantic Versioning](https://semver.org/lang/es/).

## [0.1.0-semana4] - 2026-11-25

### Agregado
- Estructura modular del proyecto (`data/`, `src/`, `notebooks/`, `configs/`, `tests/`).
- Dataset inicial anonimizado `data/raw/perfil_buzon_CS.csv` (1 646 mensajes, 500 hilos).
- `.gitignore` configurado para excluir documentos académicos, anexos, cachés y futuros datos sensibles (LOPD/NDA).
- `requirements.txt` alineado con el diseño metodológico (Python 3.11, `transformers`, `torch`, `scikit-learn`, `pandas`, `spacy`, `dvc`, `mlflow`, `streamlit`).
- `README.md` con el análisis técnico del proyecto y `VERSIONING.md` con el flujo sobre `main`, Conventional Commits y tags por hito.

### Cambiado
- Separación física de documentos, entregables y materiales de clase fuera del repositorio Git (`DOCUMENTOS_PROYECTO_MIA/`).
