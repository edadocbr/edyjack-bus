# Tasks

## 1. Dependencias y estructura del módulo

- [x] 1.1 Agregar `numpy`, `pandas`, `scikit-learn` y `joblib` a `requirements.txt` e instalarlos en `.venv` con `.venv/bin/python -m pip install -r requirements.txt`; verificar con `.venv/bin/python -c "import numpy, pandas, sklearn, joblib; print('ok')"` que las cuatro importaciones funcionan.
- [x] 1.2 Crear `ml/__init__.py` y `ml/caracteristicas.py` con la codificación compartida `[paradero_orden, sentido_binario, hora, dia_semana]`, el agregado por DNI y la conversión de pasos a paradero/sentido usando `core.ruta`; verificar con una prueba que el paso 33 corresponde al paradero 31 en `VUELTA` y que un perfil agregado expone `total_viajes`, `cantidad_evasiones`, `tasa_evasion` y `tramos_promedio`.
- [x] 1.3 Confirmar que `core/` sigue sin importar librerías de terceros ejecutando `.venv/bin/python -m pytest -q tests/test_arquitectura.py` sin modificar la prueba ni los módulos de `core/`.

## 2. Generador de histórico sintético

- [x] 2.1 Implementar `ml/generar_dataset.py` con semilla fija, ventana de 30 días anclada a una fecha de referencia, 5,000 registros y columnas de fecha, hora, día, DNI, paradero, sentido, tramos, estado y monto, tomando los 32 paraderos desde `core.ruta`; verificar que `data/historico_viajes.csv` tenga 5,000 filas, paraderos entre 1 y 32 y sentidos `IDA`/`VUELTA`.
- [x] 2.2 Implementar los patrones de demanda: pico 07:00-09:00 desde paraderos 20-31 hacia 3, 4 y 6, pico 18:00-20:00 en `VUELTA`, reducción sábado/domingo y 5%-7% de `CERRADO_PENALIDAD` concentrado en un grupo reducido de DNIs; verificar las cuatro condiciones con agregaciones del CSV generado.
- [x] 2.3 Agregar `tests/test_generar_dataset.py` con casos de reproducible byte a byte, cobertura de extremos, hora punta, fin de semana, proporción de penalidades y concentración por DNI; verificar con `.venv/bin/python -m pytest -q tests/test_generar_dataset.py` que todas pasan.

## 3. Entrenamiento de modelos y métricas

- [x] 3.1 Implementar en `ml/entrenar.py` la agregación de demanda por `[paradero_orden, sentido_binario, hora, dia_semana]`, la partición entrenamiento/evaluación y el `MLPRegressor` con semilla fija, persistiendo `data/modelo_demanda.joblib`; verificar que el artefacto existe y que las predicciones son finitas y no negativas para entradas válidas.
- [x] 3.2 Implementar el `IsolationForest` sobre los perfiles agregados por DNI, la clasificación `NORMAL`/`RIESGO_EVASION`, el cálculo real de `mae` y `r2` y la escritura de `data/metricas_ml.json` con las cinco claves exigidas; verificar que los valores son coherentes con una ejecución real y que un DNI con penalidades reiteradas se clasifica en riesgo.
- [x] 3.3 Agregar `tests/test_entrenar.py` que entrene en un directorio temporal, compruebe ambos `.joblib`, valide las claves y tipos de las métricas y confirme que `total_evasores_detectados` coincide con la clasificación obtenida; verificar con `.venv/bin/python -m pytest -q tests/test_entrenar.py` que pasa.

## 4. Servicio de inferencia, reentrenamiento y bootstrap

- [x] 4.1 Implementar en `ml/predictor.py` las funciones de predicción para los 32 paraderos con hora y sentido efectivos, las alertas de saturación de los cinco mayores valores y el listado de DNIs en `RIESGO_EVASION` ordenado por tasa; verificar que una consulta `08:00`/`IDA` devuelve 32 registros ordenados del 1 al 32 y cinco alertas coherentes.
- [x] 4.2 Implementar la lectura de viajes cerrados de `data/buses.db` con columnas explícitas y estados `CERRADO`/`CERRADO_PENALIDAD`, derivando paradero y sentido desde `core.ruta`, y el reentrenamiento que combina el CSV con esos viajes sin escribir en la base; verificar con una base temporal que `total_registros_entrenamiento` crece respecto al histórico sintético y que la base permanece sin cambios.
- [x] 4.3 Implementar `asegurar_artefactos()` con `threading.Lock`, generación del CSV si falta, entrenamiento cuando falta cualquiera de los tres artefactos y escritura atómica con `os.replace`; invocarlo en el `lifespan` de `app/main.py` y al inicio de los handlers del módulo; verificar que, tras borrar solo `data/metricas_ml.json`, una consulta al predictor recrea el archivo y responde con datos.
- [x] 4.4 Agregar `tests/test_predictor.py` con casos de predicción por sentido, omisión de parámetros, sentido inválido, alertas de evasión, reentrenamiento con y sin viajes reales y bootstrap con artefactos incompletos; verificar con `.venv/bin/python -m pytest -q tests/test_predictor.py` que pasan.

## 5. Endpoints REST del módulo inteligente

- [x] 5.1 Crear `app/api/ml.py` con modelos Pydantic de respuesta, parámetros `hora: int | None` y `sentido: Literal["IDA", "VUELTA"] | None`, los endpoints `GET /api/ml/predicciones` y `POST /api/ml/reentrenar`, y registrar el router en `app/main.py` sin tocar los routers existentes; verificar con `TestClient` que ambas rutas aparecen junto a `/api/viajes` y `/api/turnos`.
- [x] 5.2 Agregar `tests/test_api_ml.py` que valide respuesta 200 con 32 predicciones y las cuatro secciones, filtro `hora=18&sentido=VUELTA`, rechazo 422 para sentido inválido, bootstrap cuando faltan artefactos y dos reentrenamientos consecutivos con métricas actualizadas; verificar con `.venv/bin/python -m pytest -q tests/test_api_ml.py` que pasan.

## 6. Vista `/dashboard`

- [x] 6.1 Agregar la ruta `GET /dashboard` en `app/vistas.py` reutilizando `_pagina`, el catálogo de paraderos y `app/templates/base.html`; verificar con `TestClient` que devuelve 200, contiene la navegación y muestra el botón **"Reentrenar IA con Viajes Reales"**.
- [x] 6.2 Crear `app/templates/dashboard.html` y `app/static/js/dashboard.js` con Tailwind y Chart.js por CDN, cuatro tarjetas KPI, selector de hora y sentido, gráfica de barras de 32 paraderos con resaltado de saturados, tabla de evasores con estado vacío y manejo de errores del reentrenamiento; verificar en navegador que la carga inicial dibuja 32 barras y que cambiar hora/sentido redibuja la gráfica.
- [x] 6.3 Agregar `tests/test_interfaz_dashboard.py` con comprobaciones del HTML, el enlace de navegación, la presencia del script estático, el texto del botón y los contenedores de KPIs, gráfica y tabla; verificar con `.venv/bin/python -m pytest -q tests/test_interfaz_dashboard.py` que pasan.

## 7. Verificación integral

- [x] 7.1 Ejecutar `uvicorn app.main:app --host 0.0.0.0 --port 8000`, abrir `/dashboard`, cambiar hora y sentido, y pulsar **"Reentrenar IA con Viajes Reales"** tras registrar un viaje penalizado real; verificar que las métricas y las alertas se refrescan sin recargar la página y que `data/buses.db` no se modifica.
- [x] 7.2 Ejecutar `.venv/bin/python -m pytest -q` completa y verificar que la nueva suite y las pruebas existentes de DNI, saldo, tramos, tarifas, penalidad, API y WebSocket pasan sin regresiones.
