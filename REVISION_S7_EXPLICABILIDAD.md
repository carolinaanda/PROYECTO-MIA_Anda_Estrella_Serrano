# Revisión de código — S7 explicabilidad (g9 Customer Success)

Revisión del repositorio `carolinaanda/PROYECTO-MIA_Anda_Estrella_Serrano` en `main` (`69ccb6f`,
13/12). Es la revisión que quedó pendiente con ustedes, ahora que el repositorio ya está mapeado y
accesible. Leí el código; no corrí su pipeline porque necesita los modelos y los datos, así que lo que
digo de números sale de cómo está escrito, no de una corrida mía.

## Lo que está bien y conviene defender

- La separación en módulos (`data`, `models`, `evaluation`) es limpia y el sustituto lineal para SHAP
  es la decisión correcta: un modelo caja negra no se explica con otro caja negra.
- `validation.py` usa `StratifiedGroupKFold` con `groups=id_hilo` y bootstrap agrupado por hilo. Eso
  es lo que evita que el mismo correo aparezca en entrenamiento y prueba: es el punto que más se
  descuidó en los otros grupos.
- Detectar el proxy `carolina` en el ranking SHAP es un hallazgo real: si el nombre de la persona
  aparece como token importante, o es fuga de información o es un sesgo de la cartera.

## Hallazgos, con archivo y línea

**1. La «fidelidad del 97,3 %» no es fidelidad: es accuracy de entrenamiento** — `src/evaluation/explainability.py:58`

```python
fidelidad = float(np.mean(clf_surr.predict(X) == y))   # X e y son los mismos del .fit()
```

El sustituto se entrena y se evalúa sobre el mismo `X`, así que el número mide qué tan bien memorizó
el sustituto, no cuánto coincide con V3 en datos nuevos. Y la llamada del notebook
(`ejecutar_explicabilidad_s7.py:38`) le pasa `df_test`, de modo que además el sustituto se entrena
sobre el conjunto de prueba. El informe dice «fidelidad 97,3 % en prueba»
(`generar_informe_s7_word.py:214`): tal como está escrito, ese número no sostiene esa frase. Se
arregla con dos líneas: entrenar el sustituto con el conjunto de desarrollo y medir la coincidencia
contra `v3_cat` sobre el de prueba.

**2. Un recall de 1,0 cuando no hay casos** — `src/evaluation/explainability.py:157`

```python
rec_esc = ... if esc_t.sum() > 0 else 1.0
```

Si un segmento no tiene ningún escalamiento real, el código devuelve 1,0 —perfecto— en vez de decir
«no evaluable». En un segmento pequeño eso se lee como equidad cuando en realidad no hay nada medido.
Debe devolver `None` y el informe decir «sin casos».

**3. `LIME` toma la etiqueta equivocada como principal** — `src/evaluation/explainability.py:138`

`exp.available_labels()[0]` no garantiza que sea la clase predicha; `as_list(label=top_label)` puede
estar explicando otra. Lo correcto es pasar explícitamente el índice de la clase que predijo el modelo
para ese correo.

**4. La brecha de equidad puede tumbar el reporte** — `src/evaluation/explainability.py:165`

`resultados_seg["Top-5 (Alto Volumen)"]` se accede directo: si en la partición no cayó ninguna cuenta
del Top-5, la clave no existe y el informe se cae con un `KeyError`. Con 150 casos es probable.

**5. El 97,3 % está escrito a mano en el generador del informe** — `notebooks/generar_informe_s7_word.py:214` y `:271`

El texto del Word dice «fidelidad 97.3 %» como cadena fija, no lo lee del JSON de resultados. Si mañana
el cálculo cambia —y va a cambiar, porque hay que corregirlo—, el informe va a seguir afirmando 97,3 %.
Ese número tiene que venir de la variable, no del teclado.

**6. Solo hay pruebas de robustez** — `tests/test_robustness.py`

Ninguna prueba cubre `explainability.py` ni `validation.py`, que son justamente los módulos de los que
salen las cifras de la S7. Las tres cosas de arriba se detectan con una prueba de tres líneas cada una.

## Planning de interpretabilidad para la S7 (lo que falta)

1. **Sustituto entrenado en desarrollo, evaluado en prueba.** Reportar la fidelidad como acuerdo con
   V3 sobre casos que el sustituto no vio, y decir el número real, aunque baje.
2. **SHAP por clase, no solo global.** Ya lo calculan; el informe muestra solo el ranking global. La
   pregunta del jurado va a ser «¿por qué este correo es Escalamiento?», y eso se responde con la
   clase concreta.
3. **Un caso explicado de punta a punta.** Elegir un correo real, mostrar la predicción, el top de
   tokens SHAP, el LIME y la lectura del experto de Seteinfo sobre si tiene sentido. Eso convierte la
   interpretabilidad en validación, que es lo que pide la S7.
4. **Decidir qué hacer con el proxy `carolina`.** Si es la clienta, es fuga: hay que sacarlo del texto
   antes de vectorizar y volver a medir. Si es coincidencia léxica, hay que decirlo con la cita.
5. **Declarar el límite.** El modelo real es zero-shot/LLM: el SHAP es del sustituto. Eso no es un
   defecto si está escrito, y es un defecto grave si el informe lo deja implícito.
