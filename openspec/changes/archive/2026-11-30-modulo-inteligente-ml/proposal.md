# Proposal

## Why

La demostración ya permite operar el recaudo desde dos laptops y la barra de navegación incluye un enlace a `/dashboard`, pero hoy no existe ese módulo: no hay datos históricos, modelos entrenados ni métricas que mostrar. Incorporar analítica predictiva y detección de evasión alimentada por los viajes reales de `data/buses.db` cierra esa brecha y permite demostrar aprendizaje en vivo sin acoplar dependencias de ML al dominio en `core/`.

## What Changes

- Agregar `numpy`, `pandas`, `scikit-learn` y `joblib` a `requirements.txt` e instalarlos en `.venv`, manteniendo `core/` sin dependencias externas.
- Crear `ml/` con un generador de histórico sintético de 5,000 viajes sobre los 32 paraderos reales de la Av. Universitaria, en sentidos `IDA` y `VUELTA`, durante 30 días, con patrones de horas punta de mañana y tarde, menor flujo fin de semana y cerca de 6% de cierres por penalidad concentrados en ciertos perfiles de DNI.
- Entrenar un `MLPRegressor` de demanda a partir de `[paradero_orden, sentido_binario, hora, dia_semana]` y un `IsolationForest` de evasión sobre el comportamiento agregado por DNI (`total_viajes`, `cantidad_evasiones`, `tasa_evasion`, `tramos_promedio`), persistiendo ambos modelos y las métricas reales de evaluación.
- Implementar un servicio en `ml/` que consulte el catálogo de paraderos desde `core/` y los viajes cerrados de `data/buses.db` adaptándose al esquema SQLite vigente, exponga predicciones por paradero con alertas de saturación, liste DNIs en `RIESGO_EVASION` y reentrene combinando histórico sintético y viajes reales.
- Agregar `GET /api/ml/predicciones` (con `hora` y `sentido` opcionales) y `POST /api/ml/reentrenar` sin alterar los contratos de la API existente.
- Agregar `GET /dashboard` como vista Jinja2 con Tailwind CSS y Chart.js por CDN: tarjetas KPI, selector de hora y sentido, gráfica de los 32 paraderos, tabla de pasajeros en riesgo y botón **"Reentrenar IA con Viajes Reales"**.
- Arranque y consulta resistentes: si faltan `data/modelo_demanda.joblib`, `data/modelo_evasion.joblib` o `data/metricas_ml.json`, el sistema genera el histórico y entrena los modelos automáticamente antes de responder, sin mostrar estados vacíos.
- **Supuestos**: sin parámetros, la consulta usa la hora actual y el sentido `IDA`; se marcan como saturados los cinco paraderos con mayor demanda proyectada de la consulta; el histórico sintético usa una semilla fija para que las métricas sean reproducibles; la ventana de fin de semana comprende sábado y domingo.

## Capabilities

### New Capabilities

- `ml-datos-sinteticos`: generación reproducible del histórico de viajes simulados con cobertura de los 32 paraderos, ambos sentidos, patrones horarios limeños y penalidades.
- `ml-modelos`: entrenamiento, persistencia y evaluación de los modelos de demanda y evasión, incluida la disponibilidad automática de los artefactos y las métricas.
- `ml-inferencia`: producción de predicciones, alertas de saturación y alertas de evasión, y actualización de los modelos con viajes reales acumulados.
- `api-ml`: contrato HTTP de consulta de predicciones y de reentrenamiento en vivo.
- `dashboard-ml`: comportamiento observable de la vista `/dashboard` y su interacción con los datos del módulo inteligente.

### Modified Capabilities

Ninguna: `interfaz-web` ya exige el enlace a `/dashboard` y sus requerimientos no cambian; la nueva página se especifica como capacidad propia.

## Impact

- **Código**: nuevo paquete `ml/` (`generar_dataset.py`, `entrenar.py`, `predictor.py`), nuevo router `app/api/ml.py`, nueva vista `app/vistas.py`, plantilla `app/templates/dashboard.html`, script `app/static/js/dashboard.js` y registro de routers en `app/main.py`.
- **Dominio**: `core/` permanece intacto y sin dependencias de terceros; `ml/` reutiliza `core.ruta` como fuente canónica de paraderos y modalidad, y `data/db.py` para leer la base SQLite existente.
- **Datos**: se crean `data/historico_viajes.csv`, `data/modelo_demanda.joblib`, `data/modelo_evasion.joblib` y `data/metricas_ml.json`; `data/buses.db` se consulta en modo lectura, sin migraciones ni cambios de esquema.
- **Dependencias**: se agregan cuatro paquetes a `requirements.txt` y se instalan en `.venv`; Tailwind y Chart.js se cargan por CDN, sin toolchain de frontend.
- **API existente**: no se modifican `/api/turnos`, `/api/pasajeros`, `/api/lectora/*`, `/api/viajes` ni `/ws/bus`.
- **Pruebas**: nuevos tests de generación, entrenamiento, inferencia, reentrenamiento, endpoints y vista, además de la verificación de arquitectura que prohíbe dependencias externas en `core/`.
