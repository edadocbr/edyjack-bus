# Design

## Context

El repositorio ya separa `core/` (reglas puras, sin dependencias externas y protegidas por `tests/test_arquitectura.py`), `data/` (SQLite con `data/db.py` y repositorios) y `app/` (FastAPI delgado con routers, WebSocket y plantillas Jinja2). `core/ruta.py` expone los 32 paraderos y las funciones `numero_de_paradero(paso)` y `modalidad_de_paso(paso)`, derivadas de un ciclo de 62 pasos; `app/templates/base.html` ya incluye el enlace a `/dashboard`, Tailwind por CDN y el cliente WebSocket compartido. No existe `ml/`, ni artefactos entrenados, ni la vista `/dashboard`. La base `data/buses.db` tiene la tabla `viajes` con estados `EN_CURSO`, `CERRADO` y `CERRADO_PENALIDAD`, fechas ISO y pasos acumulativos del turno. Ver `proposal.md` para la motivación y los cinco deltas de `specs/` para el comportamiento exigido.

## Goals / Non-Goals

**Goals:**

- Mantener todo el cálculo de ML en `ml/`, reutilizando `core.ruta` como única fuente de paraderos y modalidad, y `data/db.py` como única puerta de lectura de la base real.
- Entrenar, evaluar y persistir modelos reales con métricas obtenidas de la ejecución, no valores decorativos.
- Garantizar que `/api/ml/predicciones` y `/dashboard` respondan siempre con datos, generando y entrenando de forma automática cuando falten artefactos.
- Demostrar aprendizaje en vivo incorporando viajes cerrados reales al reentrenar, sin escribir en `data/buses.db`.
- Integrar el dashboard en la navegación existente sin cambiar contratos de los endpoints actuales.

**Non-Goals:**

- Modificar `core/`, el esquema SQLite, los repositorios ni los eventos WebSocket existentes.
- Implementar autenticación, programación periódica de reentrenamiento ni parcelas de datos incremental.
- Proveer Tailwind o Chart.js de forma offline; se usan CDN según el requerimiento.
- Tratar las alertas de evasión como una sanción: son una señal de riesgo para demostración, no una decisión de recaudo.

## Decisions

**1. Paquete `ml/` con funciones puras y un único punto de acceso.** `ml/generar_dataset.py` produce el CSV, `ml/entrenar.py` entrena y persiste, y `ml/predictor.py` ofrece `predecir_demanda`, `alertas_evasion`, `reentrenar` y `asegurar_artefactos`. Un módulo pequeño `ml/caracteristicas.py` concentra la derivación de `[paradero_orden, sentido_binario, hora, dia_semana]` y el agregado por DNI para que entrenamiento e inferencia usen exactamente la misma transformación. Alternativa descartada: repetir la transformación en cada módulo, que permitiría que el modelo entrene con una codificación distinta a la que luego consulta.

**2. Orden y sentido desde `core/`, nunca desde una lista paralela.** Los registros reales se convierten con `numero_de_paradero(paso)` y `modalidad_de_paso(paso)` sobre `paso_subida` (y `paso_bajada` cuando aplique); `hora` y `dia_semana` se obtienen de `fecha_subida`. Alternativa descartada: copiar los 32 nombres en `ml/`, que rompería la regla de catálogo único y crearía divergencias si la ruta cambia.

**3. Histórico reproducible con anclaje de fecha fijo.** El generador usa una semilla constante y una ventana de 30 días anclada a una fecha de referencia del proyecto, de modo que el CSV sea byte-identico entre ejecuciones y las métricas sean comparables. La distribución pondera 07:00-09:00 hacia los paraderos 3, 4 y 6 desde los paraderos 20-31, invierte el flujo en 18:00-20:00, reduce viajes sábado/domingo y asigna penalidades a un grupo reducido de DNIs para alcanzar cerca del 6%. Alternativa descartada: fechas relativas al día de ejecución, que harían imposible reproducción exacta ni pruebas estables.

**4. Modelos concretos y métricas reales.** Demanda usa `MLPRegressor` sobre las cuatro variables codificadas, con separación entrenamiento/evaluación y `random_state` fijo; evasión usa `IsolationForest` con `contamination=0.06` sobre el perfil agregado por DNI, donde `-1` equivale a `RIESGO_EVASION`. Se guardan ambos modelos con `joblib` y `metricas_ml.json` con `mae`, `r2`, `total_registros_entrenamiento`, `total_evasores_detectados` y `fecha_entrenamiento`. Alternativa descartada: PyTorch o un modelo propio, que añadiría una dependencia pesada sin beneficio para 5,000 registros.

**5. Bootstrap con bloqueo y escritura atómica.** `asegurar_artefactos()` verifica los tres archivos; si falta cualquiera, genera el CSV si hace falta, entrena y escribe primero en archivos temporales y luego los reemplaza con `os.replace`. Se invoca en el `lifespan` de `app/main.py` y al inicio de los handlers que consumen el módulo, protegido por un `threading.Lock` de módulo para que dos peticiones concurrentes no entrenen dos veces. Alternativa descartada: entrenar solo al arrancar, que dejaría `/dashboard` con error si se borra un artefacto mientras el servidor sigue vivo.

**6. Lectura adaptada al esquema existente, sin migración.** El reentrenamiento consulta `data/buses.db` con `data.db.conectar()` y una lista explícita de columnas de `viajes`, filtrando `estado IN ('CERRADO', 'CERRADO_PENALIDAD')`; normaliza `CERRADO` a `COMPLETADO` igual que hace `app/esquemas.py::estado_viaje_api`, y concatena esos registros con el CSV sintético antes de entrenar. Alternativa descartada: agregar columnas o una tabla nueva de ML, que acoplaría el módulo al esquema operativo.

**7. Capa HTTP delgada y dashboard sin lógica duplicada.** `app/api/ml.py` valida `hora` y `sentido` con los mismos patrones de los routers existentes (`Literal`), delega todo en `ml/predictor.py` y devuelve modelos Pydantic. `app/vistas.py` agrega `GET /dashboard` reutilizando `_pagina` y la plantilla base; `app/static/js/dashboard.js` hace `fetch` a los dos endpoints, dibuja una gráfica de barras de 32 paraderos con Chart.js y refresca KPIs, tabla y gráfica tras reentrenar. Alternativa descartada: calcular alertas o métricas en JavaScript, que duplicaría las reglas de `ml/`.

## Risks / Trade-offs

- **Wheels de numpy/pandas/scikit-learn para Python 3.14** (el `.venv` actual usa 3.14.10) → instalar en `.venv` durante la implementación y fijar versiones compatibles en `requirements.txt` si el resolver falla.
- **Cold start del entrenamiento inicial** → bootstrap una sola vez con bloqueo y artefactos en disco; la primera petición puede tardar unos segundos, las siguientes reutilizan los modelos.
- **Pocos DNIs reales al reentrenar** → `IsolationForest` mantiene `contamination` fijo y las alertas se presentan como riesgo, no como verdad absoluta; se documenta en la vista.
- **Escrituras concurrentes de artefactos** → escritura atómica con archivos temporales dentro de `data/` y sustitución con `os.replace` bajo el mismo bloqueo.
- **Deriva del esquema de `viajes`** → consulta con columnas explícitas y sin `SELECT *`, de modo que un cambio de esquema falla de forma visible en lugar de entrenar con datos mal interpretados.
- **Dependencia de CDN para Tailwind y Chart.js** → la página conserva contenido y datos aunque los estilos o la gráfica no carguen; se valida el HTML y el JSON de la API, no solo la apariencia.
- **Alertas de saturación arbitrarias** → se define operativamente como los cinco mayores valores de la consulta (supuesto registrado en el proposal) para que sea verificable y estable entre ejecuciones.
- **Regresión de arquitectura** → `core/` no importa `ml/`, `pandas`, `sklearn` ni `sqlite3`; la prueba existente `test_arquitectura.py` se ejecuta sin cambios.

## Migration Plan

1. Agregar las cuatro dependencias a `requirements.txt` e instalarlas en `.venv`, verificando las importaciones desde el intérprete del entorno.
2. Crear `ml/` con el generador, las características compartidas, el entrenamiento y el predictor; ejecutar generación y entrenamiento iniciales y comprobar los cuatro artefactos en `data/`.
3. Registrar el router `/api/ml` y la vista `/dashboard` en `app/main.py` y `app/vistas.py`, con el bootstrap ya integrado en el `lifespan`.
4. Verificar con `pytest` la arquitectura, los endpoints y la vista; comprobar manualmente el flujo hora/sentido → gráfica → reentrenamiento con al menos un viaje penalizado real.
5. Reversión: retirar `ml/`, el router, la plantilla y el script, restaurar `requirements.txt` y eliminar los artefactos generados; la base de datos y la API existente no se modifican.
