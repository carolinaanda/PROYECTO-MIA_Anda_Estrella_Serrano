# Sistema de Clasificación Automática de Solicitudes de Customer Success mediante PLN Zero-Shot

**Maestría en Inteligencia Artificial Aplicada (UDLA) — Proyecto MIA (NRC 463)**  
**Organización:** Seteinfo del Ecuador C.A.  
**Integrantes:** Beatriz Carolina Anda De La Torre, Diana Camila Serrano Puente, José Daniel Estrella Zambrano  
**Docente tutor:** David Ponce  

---

## 1. Análisis del Proyecto y Contexto

El proyecto aborda la clasificación automática de solicitudes entrantes al buzón del área de **Customer Success (CSM)** de Seteinfo del Ecuador C.A. en cinco categorías de gestión (*Consulta funcional*, *Renovación contractual*, *Solicitud de propuesta*, *Venta cruzada o incremental*, *Escalamiento*) y nivel de urgencia (*Alta*, *Media*, *Baja*), combinando reglas determinísticas y **Procesamiento de Lenguaje Natural (PLN) Zero-Shot NLI** (`MoritzLaurer/mDeBERTa-v3-base-mnli-xnli`) sin requerir grandes históricos etiquetados.

### Características clave del problema y los datos
- **Fuente (`data/raw/perfil_buzon_CS.csv`):** Exportación anonimizada del perfil del buzón (3 de agosto al 30 de octubre de 2026), con **1 646 mensajes** agrupados en **500 hilos** (17 columnas de metadatos).
- **Partición libre de fuga (*Zero-Leakage*):** Muestra representativa de 300 solicitudes particionada estrictamente **por hilo (`id_hilo`)** mediante `StratifiedGroupKFold` (semilla `42`): **30 % ajuste (`n=90`) / 20 % validación (`n=60`) / 50 % prueba (`n=150`)**.
- **Métricas y control:** `Macro F1` como métrica principal; `Recall` en *Escalamiento* y *Urgencia Alta* ($\ge 0.70$) como control operativo manteniendo cobertura $\ge 85\%$ y bajas falsas alarmas.
- **Cumplimiento LOPD / NDA:** Preprocesamiento con anonimización previa (`[CORREO]`, `[TELEFONO]`, `[ID_FISCAL]`, `[CONTRATO]`) y ejecución 100 % local del modelo sin enviar datos a APIs externas. Documentos académicos excluidos mediante `.gitignore`.

---

## 2. Estructura del Repositorio

```text
PROYECTO-MIA_Anda_Estrella_Serrano/
├── configs/
│   ├── catalogo_v1.0.json          # Catálogo inicial (Baseline S5)
│   └── catalogo_v1.1.json          # Catálogo ajustado con hipótesis NLI concisas y umbrales
├── data/
│   ├── raw/perfil_buzon_CS.csv     # Metadatos anonimizados del buzón
│   ├── processed/                  # Evaluaciones y cachés locales (ignorados en Git)
│   └── catalog/
├── notebooks/
│   ├── ejecutar_evaluacion_baseline.py      # Pipeline experimental S5 (V1)
│   ├── ejecutar_ajustes_y_validacion_s6.py  # Comparación V1-V2-V3 y validación estadística S6
│   └── generar_informe_s6_word.py           # Generador de entregable APA 7 (S6)
├── reports/
│   ├── figuras/ & figures/         # Gráficos APA 7 en alta resolución (300 DPI)
│   └── resultados_estadisticos_s6.json      # Métricas, IC 95% Bootstrap, CV 5-Fold y McNemar
├── src/
│   ├── data/preprocessing.py       # Limpieza HTML/citas/firmas, anonimización y validación CSV
│   ├── models/baseline.py          # V1: Clasificador léxico determinístico
│   ├── models/zeroshot.py          # V2: Clasificador Zero-Shot NLI (mDeBERTa-v3)
│   ├── models/hybrid.py            # V3: Arquitectura híbrida calibrada (Reglas + NLI)
│   └── evaluation/validation.py    # Bootstrap IC 95%, CV 5-Fold, McNemar y calibración
├── tests/
│   └── test_robustness.py          # Pruebas unitarias de robustez ante entradas inesperadas
├── .gitignore                      # Exclusión de documentos (.docx/.pdf), .venv y datos sensibles
├── CHANGELOG.md                    # Bitácora histórica de cambios y versiones
├── README.md                       # Documentación técnica y guía de ejecución
├── requirements.txt                # Dependencias reproducibles
└── VERSIONING.md                   # Flujo de control de versiones (Conventional Commits + tags)
```

---

## 3. Dependencias e Instrucciones de Ejecución

Se recomienda **Python 3.11 o 3.12** en entorno virtual aislado:

```powershell
# 1. Crear y activar entorno virtual
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Instalar dependencias (CPU PyTorch + Transformers + Scikit-Learn + Pytest)
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt

# 3. Ejecutar pruebas unitarias de robustez (6 pruebas automatizadas)
python -m pytest tests/test_robustness.py -v

# 4. Ejecutar comparación controlada V1-V2-V3, validación estadística y gráficos APA 7
python notebooks/ejecutar_ajustes_y_validacion_s6.py

# 5. Ejecutar análisis de explicabilidad (SHAP, LIME, contrafactual) y auditoría de equidad
python notebooks/ejecutar_explicabilidad_s7.py
```

Para consultar las reglas de control de versiones del equipo, revisa [VERSIONING.md](VERSIONING.md).

---

## 4. Resultados de Validación y Evolución del Prototipo

### Hito Semana 6 (`v0.3.0-semana6`) — Comparación sobre Prueba (`n = 150`, misma partición S5)

| Versión (Umbral Validado) | Macro F1 [IC 95 %] | CV 5-Fold (Media ± DE) | Recall Esc. [IC 95 %] (FA) | Recall Urg. Alta [IC 95 %] (FA) | Cobertura |
|---|---|---|---|---|---|
| **V1: Baseline Léxico S5** | 0.938 [0.889–0.974] | 0.848 ± 0.126 | 0.733 [0.50–0.93] (0) | 0.200 [0.07–0.36] (0) | 100.0 % |
| **V2: Zero-Shot NLI Puro** ($\tau=0.40$) | 0.635 [0.543–0.708] | 0.617 ± 0.045 | 0.933 [0.79–1.00] (8) | 0.600 [0.40–0.77] (29) | 90.0 % |
| **V3: Híbrido Calibrado** ($\tau_{rev}=0.45$, $\tau_{urg}=0.90$) | **0.905** [0.859–0.940] | **0.909 ± 0.036** | **1.000** [1.00–1.00] (2) | **0.333** [0.17–0.50] (0) | **96.0 %** |

* **Hallazgos estadísticos clave:** La arquitectura híbrida **V3** rescata el **100 % de los escalamientos** (vs. 73.3 % en V1) con solo 2 falsas alarmas (`Precisión = 0.882`), incrementa significativamente el **Recall de Urgencia Alta** (+13.3 pp, $\Delta$ IC 95 % $[+0.032, +0.250]$) con **0 falsas alarmas** (frente a 29 de V2), y reduce **3.5 veces la desviación estándar** entre pliegues en CV 5-Fold (`0.036` vs `0.126` en V1).
* **Robustez verificada:** `6/6` pruebas unitarias aprobadas en [tests/test_robustness.py](tests/test_robustness.py) (entradas vacías/NaN, formatos CSV alternativos, anonimización LOPDP y derivación a `"Otra / Revisión manual"`).

### Hito Semana 7 (`v0.4.0-semana7`) — Interpretabilidad (SHAP/LIME), Equidad y Model Card
* **SHAP Global (fidelidad 97.33 %):** Identifica como impulsores principales términos comerciales legítimos (`cotizacion`, `solicitamos`, `licencias`, `adicionales`) y detecta como proxy de saludo el nombre propio `carolina` (`0.0605`).
* **LIME Local y Contrafactual:** En `REQ_0054`, LIME sobre `mDeBERTa-v3` confirma la sensibilidad semántica a `urgente (+0.255)`, `solución (+0.183)` y `molesto (+0.048)`. En `REQ_0081`, revela el atajo temporal `trimestre (+0.209)` que empujaba erróneamente hacia *Renovación contractual*.
* **Auditoría de Equidad:** Brecha de `0.0368` en Macro F1 entre cuentas Top-5 (`0.934`) y resto de cuentas (`0.897`), manteniendo `1.000` de Recall en *Escalamiento* en ambos segmentos.
