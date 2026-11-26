# Guía de Control de Versionamiento

Este documento define las reglas de versionamiento para mantener trazabilidad, orden y reproducibilidad entre los tres integrantes del equipo, trabajando directamente sobre la rama **`main`**.

---

## 1. Flujo de Trabajo en `main`

- **`main`**: Rama única del repositorio. Todo cambio que se publique debe estar probado y dejar el proyecto en un estado consistente.

### Flujo diario recomendado
```bash
# 1. Sincronizar cambios del equipo antes de empezar
git checkout main
git pull origin main

# 2. Trabajar, probar y registrar commits atómicos
git add <archivos>
git commit -m "feat(data): implementar particion por hilo con StratifiedGroupKFold"

# 3. Subir avances a main
git push origin main
```

---

## 2. Convención de Commits (Conventional Commits)

Cada commit debe indicar claramente **qué tipo de cambio** introduce:

| Prefijo | Cuándo usarlo | Ejemplo |
|---|---|---|
| `feat:` | Nueva funcionalidad o módulo de código | `feat(models): implementar baseline lexico por palabras clave` |
| `fix:` | Corrección de errores en código o scripts | `fix(data): corregir manejo de asuntos vacios en limpieza` |
| `data:` | Cambios en datasets, punteros `.dvc` o catálogo | `data(raw): agregar perfil_buzon_CS.csv anonimizado` |
| `exp:` | Experimentos, ajuste de umbrales o plantillas | `exp(zeroshot): evaluar mDeBERTa-v3 con plantilla de hipotesis E3` |
| `docs:` | Cambios en `README.md`, `CHANGELOG.md`, docstrings | `docs: actualizar resultados de baseline en README` |
| `test:` | Pruebas unitarias o de validación de datos | `test(data): validar ausencia de fuga entre hilos en split` |
| `chore:` | Configuración, `.gitignore`, dependencias | `chore: fijar versiones en requirements.txt` |

---

## 3. Versionado de Hitos (Tags) y `CHANGELOG.md`

En cada **cambio sustancial** (ej. cierre de semana, baseline funcional, primera evaluación zero-shot, despliegue de interfaz):
1. Actualiza `CHANGELOG.md` documentando qué se agregó, cambió o corrigió.
2. Haz `commit` en `main`.
3. Crea un **tag anotado** siguiendo el formato `v<MAJOR>.<MINOR>.<PATCH>-<hito>` y súbelo al remoto:
   ```bash
   git tag -a v0.2.0-semana5 -m "Hito Semana 5: EDA y modelo baseline ejecutado"
   git push origin main --tags
   ```
   - `v0.1.0-semana4`: Reorganización del repositorio, separación de documentos y estructura base.
   - `v0.2.0-semana5`: EDA completo, partición v1 por hilo y modelo baseline en MLflow.
   - `v0.3.0-semana6`: Experimentación zero-shot (E1–E5) y selección de umbrales.
   - `v1.0.0-entrega`: Sistema completo con interfaz Streamlit y contenedor Docker.

---

## 4. Qué NO se debe subir al repositorio remoto

- **Nunca subir** documentos académicos (`.pdf`, `.docx`, `.xlsx`, `.pptx`) ni materiales de clase.
- **Nunca subir** correos sin anonimizar ni tablas de correspondencia de clientes/personas (cumplimiento LOPD y NDA con Seteinfo).
- **Nunca subir** archivos temporales, cachés (`__pycache__/`, `.venv/`, `mlruns/`) ni secretos (`.env`).
