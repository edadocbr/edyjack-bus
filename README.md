# EDYJACK-BUS

Tarea para la UNMSM de demostración aplicado al curso de **Diseño de Sistemas de Información (DSI)**.

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-REST%20%2B%20WebSockets-009688?style=flat-square&logo=fastapi&logoColor=white)
![OpenSpec](https://img.shields.io/badge/OpenSpec-spec--driven-7C3AED?style=flat-square)
![Pytest](https://img.shields.io/badge/Pytest-226%20tests-6ABF69?style=flat-square&logo=pytest&logoColor=white)
![Modo](https://img.shields.io/badge/modo-demo%20acad%C3%A9mica-amber?style=flat-square)

## De qué trata

`Edyjack-bus` es un **sistema inteligente de recaudo electrónico**, con **monitoreo en tiempo real**, **control automatizado de evasión** y **predicción de demanda** para transporte público urbano. El modelo está construido sobre los **32 paraderos reales de la Av. Universitaria (Lima)**, desde `Av. La Paz / Costanera` en San Miguel hasta `Av. Manuel Prado / Km 22` en Carabayllo, con un recorrido bidireccional continuo: **`IDA` 1→32** y **`VUELTA` 32→1**, gobernado por un contador incremental `paso_actual` que nunca se reinicia al girar en terminales.

La demostración se opera desde dos laptops en red local: la Laptop 1 ejecuta el servidor, el panel del chofer, la puerta delantera, la gestión de pasajeros y el dashboard inteligente; la Laptop 2 usa solo un navegador para la puerta trasera. Todas las pantallas se sincronizan por WebSocket sin recargar.

> [!IMPORTANT]
> El sentido se deriva del contador acumulativo: pasos `1..32` son `IDA`, pasos `33..62` son `VUELTA` y el paso `63` vuelve al paradero `1` en `IDA`. Por eso `tramos = paso_bajada - paso_subida` sigue siendo positivo después del giro en el terminal norte.

### Alcance Técnico

- **Dominio puro y verificable:** `core/` concentra entidades, validaciones, reglas de tarifa, penalidades y el ciclo del turno sin importar FastAPI, SQLite, Pandas ni librerías de ML. `tests/test_arquitectura.py` prohíbe explícitamente esas dependencias.
- **Ruta canónica:** `core/ruta.py` define los 32 paraderos con número, nombre, distrito, `lat` y `lng`; `indice_ciclo(paso)` implementa el ciclo continuo de 62 pasos.
- **Recaudo en dos eventos:** la subida valida DNI, saldo mínimo y ausencia de viaje `EN_CURSO` sin cobrar; la bajada calcula tramos, aplica la tarifa escalonada y descuenta una sola vez.
- **Tiempo real:** `/ws/bus` envía `estado_actual` al conectar y difunde ocho eventos tipados; el frontend reacciona al instante y el mapa Leaflet se redimensiona cuando el panel del turno deja de estar oculto.
- **Inteligencia Artificial:** `ml/` entrena `MLPRegressor` e `IsolationForest` con histórico sintético y viajes reales cerrados, expone predicciones y permite reentrenamiento en vivo sin modificar la base de datos.
- **Calidad:** la suite cubre dominio, migraciones SQLite, endpoints, WebSocket, scheduler, plantillas, mapa y modelos con más de 225 pruebas automatizadas.

## Metodología Spec-Driven Development (SDD)

El proyecto se construyó con **OpenSpec** y **OpenCode** bajo el esquema `spec-driven`. Cada iteración siguió el flujo:

`propose` → `specs` → `design` → `tasks` → `apply` → `archive`

| Etapa | Artefacto OpenSpec | Resultado |
|---|---|---|
| `propose` | `proposal.md` | Motivo, cambios, capacidades nuevas/modificadas e impacto. |
| `specs` | `specs/<capacidad>/spec.md` | Requisitos observables con escenarios `WHEN/THEN`, sin nombres internos. |
| `design` | `design.md` | Decisiones de arquitectura y límites entre capas. |
| `tasks` | `tasks.md` | Checklist ejecutable, una verificación por regla crítica. |
| `apply` | Código + `tests/` | Implementación guiada por tareas y validación con `openspec validate --strict`. |
| `archive` | `openspec/changes/archive/` | Cambio cerrado y deltas sincronizados a las specs maestras. |

### Cambios iterativos archivados

| Fecha | Cambio archivado | Aporte principal |
|---|---|---|
| `2026-11-29` | `dominio-ruta-tarifas` | Catálogo de 32 paraderos, turno con `paso_actual`, viajes, tarifas, saldos y penalidades en `core/` + SQLite. |
| `2026-11-30` | `api-websockets-turnos` | Capa FastAPI, 11 endpoints REST, contratos Pydantic, `/ws/bus`, cierre automático con APScheduler y seed idempotente. |
| `2026-11-30` | `interfaz-dos-laptops` | Vistas Jinja2, Tailwind por CDN, JavaScript Vanilla, lectoras, panel del chofer y gestión de pasajeros en dos laptops. |
| `2026-11-30` | `modulo-inteligente-ml` | Histórico sintético de 5,000 viajes, modelos de demanda y evasión, `/api/ml/*` y `/dashboard`. |
| `2026-11-30` | `mejoras-ui-mapa-realtime` | Respuestas `response.ok`, errores `detail` exactos, eventos en vivo en todas las vistas y mapa Leaflet del recorrido. |

### Especificaciones maestras vigentes

Las 19 especificaciones consolidadas en `openspec/specs/` son la fuente de verdad del comportamiento observable:

| Dominio | Especificaciones |
|---|---|
| Ruta y negocio | `ruta-paraderos`, `turno-conductor`, `pasajeros-saldo`, `viajes-tarifas`, `cierre-automatico-turno` |
| API y sincronización | `api-pasajeros`, `api-turnos`, `api-viajes`, `api-ml`, `sincronizacion-websocket` |
| Interfaz | `interfaz-web`, `interfaz-lectoras`, `interfaz-control-turno`, `interfaz-pasajeros`, `mapa-ruta-interactivo` |
| Inteligencia Artificial | `dashboard-ml`, `ml-datos-sinteticos`, `ml-modelos`, `ml-inferencia` |

> [!NOTE]
> Los cambios están archivados, pero sus deltas ya fueron sincronizados a `openspec/specs/`. Para consultar el estado del sistema se usa la spec maestra; para entender por qué cambió se usa el `proposal.md` y el `design.md` del archivo correspondiente.

## Stack

| Categoría | Tecnología |
|---|---|
| Backend & Tiempo Real | Python 3, FastAPI, Uvicorn, WebSockets, APScheduler |
| Persistencia | SQLite |
| Frontend & Mapas | Jinja2, Tailwind CSS, JavaScript Vanilla, Leaflet.js, Chart.js |
| Machine Learning | Scikit-learn `MLPRegressor` e `IsolationForest`, Pandas, NumPy, Joblib |
| Testing & Calidad | Pytest con +225 pruebas automatizadas |

## Arquitectura y Estructura del Proyecto

La separación es estricta: `core/` no conoce frameworks, `data/` traduce el dominio a SQLite, `app/` es una capa web delgada, `ml/` consume el catálogo canónico sin acoplarse a la interfaz y `openspec/` documenta la evolución del sistema.

```text
edyjack-bus/
├── core/                              # Núcleo de dominio: puro, sin frameworks
│   ├── modelos.py                     # Dataclasses, enums, validación de DNI/monto/HH:MM
│   ├── errores.py                     # Errores de dominio con motivo estable
│   ├── puertos.py                     # Contratos de repositorios y transacciones
│   ├── ruta.py                        # 32 paraderos, coordenadas e indice_ciclo(paso)
│   ├── tarifas.py                     # TRAMOS_TARIFAS, PENALIDAD, SALDO_MINIMO_SUBIDA
│   └── servicios.py                   # ServicioTurno, ServicioPasajeros, ServicioViajes
├── data/                              # Persistencia SQLite desacoplada de FastAPI
│   ├── db.py                          # Esquema, migraciones idempotentes y seed de paraderos
│   └── repositorios.py                # RepositoriosSQLite y proveedor transaccional
├── app/                               # Capa web: HTTP, WebSocket, vistas y scheduler
│   ├── main.py                        # FastAPI, lifespan, routers, estáticos y /ws/bus
│   ├── api/                           # routers de pasajeros, turnos, viajes y ml
│   ├── ws.py                          # GestorConexiones y difusión de eventos
│   ├── scheduler.py                   # Cierre automático cada 15 s en America/Lima
│   ├── estado.py                      # armado de estado_actual para HTTP y WS
│   ├── templates/                     # Jinja2: base, control_turno, lectoras, pasajeros, dashboard
│   └── static/js/                     # bus.js, lectoras.js, control-turno.js, mapa-ruta.js, dashboard.js
├── ml/                                # Inteligencia artificial sin contaminar core/
│   ├── generar_dataset.py             # 5,000 viajes sintéticos, semilla fija
│   ├── caracteristicas.py             # vectores de demanda y perfil de evasión por DNI
│   ├── entrenar.py                    # MLPRegressor + IsolationForest, escritura atómica
│   └── predictor.py                   # inferencia, alertas y reentrenamiento
├── scripts/
│   └── seed.py                        # 10 pasajeros de prueba, idempotente
├── tests/
│   └── test_*.py                      # Dominio, API, WS, scheduler, vistas, mapa y ML
├── openspec/
│   ├── config.yaml                    # schema: spec-driven + contexto y reglas del proyecto
│   ├── specs/                         # 19 especificaciones maestras vigentes
│   └── changes/archive/               # 5 cambios iterativos completados y archivados
├── GUIA_PRUEBAS.md                    # Guion manual de demo en 2 laptops
├── requirements.txt                   # Dependencias de ejecución y pruebas
└── README.md                          # Este documento
```

```text
Lectora web → FastAPI → Servicio de dominio (core) → Repositorio SQLite (data)
            → GestorConexiones (/ws/bus) → vistas y mapa sin recarga
```

## Reglas de Negocio e Inteligencia Artificial

### Tarifas escalonadas

`tramos = paso_bajada - paso_subida`. El contador `paso_actual` es continuo, por lo que un viaje que cruza el terminal norte mantiene tramos positivos.

| Tramos | Tarifa |
|---:|---|
| `0` | `S/ 0.00` |
| `1` a `6` | `S/ 1.00` |
| `7` a `12` | `S/ 1.50` |
| `13` a `18` | `S/ 2.00` |
| `19` a `24` | `S/ 2.50` |
| `25` o más | `S/ 3.00` |

### Control, evasión y cierre de turno

| Regla | Comportamiento implementado |
|---|---|
| Identificación | DNI de exactamente 8 dígitos; alta y recarga validadas en `core/modelos.py`. |
| Saldo mínimo de subida | `>= S/ 3.00`. La subida no descuenta ni retiene; el cobro ocurre al bajar. |
| Bloqueo anti-evasión | Un DNI no puede tener dos viajes `EN_CURSO`; el segundo escaneo se rechaza. |
| Bajada | Descuenta la tarifa por tramos; si el saldo no cubre la tarifa, se rechaza sin saldo negativo. |
| Cierre manual | `POST /api/turnos/{id}/finalizar` cierra viajes pendientes y muestra el resumen de penalidades. |
| Cierre automático | APScheduler verifica cada 15 s en `America/Lima` la hora `HH:MM` programada y emite `turno_finalizado`. |
| Penalidad | `S/ 3.00` por viaje `EN_CURSO`, limitado a `min(S/ 3.00, saldo)`; el estado queda `CERRADO_PENALIDAD`. |

### Arquitectura de los modelos

| Modelo | Entrada | Salida | Artefacto |
|---|---|---|---|
| `MLPRegressor` | `paradero_orden`, `sentido_binario`, `hora`, `dia_semana` | Demanda proyectada para los 32 paraderos y 5 alertas de saturación | `data/modelo_demanda.joblib` |
| `IsolationForest` | `total_viajes`, `cantidad_evasiones`, `tasa_evasion`, `tramos_promedio` por DNI | Perfiles en `RIESGO_EVASION` ordenados por tasa | `data/modelo_evasion.joblib` |

El conjunto de entrenamiento combina 5,000 viajes sintéticos de 30 días con los viajes reales `CERRADO`/`CERRADO_PENALIDAD` de `data/buses.db`. Las métricas `MAE`, `R²`, registros y alertas se guardan en `data/metricas_ml.json`. Si faltan los artefactos, arranque o consulta los regeneran automáticamente. `POST /api/ml/reentrenar` sobrescribe los artefactos de forma atómica y **no modifica la base de datos**.

## Instalación, Ejecución y Demo en 2 Laptops

### Instalación

Desde la raíz del proyecto (`edyjack-bus/`):

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
PYTHONPATH=. python scripts/seed.py
```

En Windows:

```bat
.venv\Scripts\activate
python -m pip install -r requirements.txt
PYTHONPATH=. python scripts/seed.py
```

> [!NOTE]
> `scripts/seed.py` es idempotente: si el DNI ya existe, lo omite y **no corrige su saldo**. Si quieres una base exacta para la demo, consulta el procedimiento de limpieza en [GUIA_PRUEBAS.md](GUIA_PRUEBAS.md).

### Pruebas

```bash
python -m pytest -q
```

Salida verificada: `226 passed, 1 warning`. La advertencia corresponde a la deprecación de `httpx`/`starlette.testclient` y no afecta el funcionamiento.

> [!TIP]
> Si `python -m pytest` muestra `No module named pytest`, activa primero el entorno virtual con `source .venv/bin/activate` y vuelve a ejecutar el comando.

### Ejecución en local

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Espera a ver `Application startup complete`. El primer arranque puede tardar unos segundos porque `asegurar_artefactos()` genera el histórico y entrena los modelos si aún no existen.

### Demo en 2 laptops

Ambas laptops deben estar en la misma Wi-Fi/hotspot y el puerto `8000` debe estar permitido por el firewall.

| Pantalla | Laptop | URL |
|---|---|---|
| Inicio / control de turno y mapa | Laptop 1 (servidor) | `http://127.0.0.1:8000/control-turno` |
| Puerta delantera (subida) | Laptop 1 | `http://127.0.0.1:8000/puerta-delantera` |
| Pasajeros y recargas | Laptop 1 | `http://127.0.0.1:8000/pasajeros` |
| Dashboard inteligente | Laptop 1 | `http://127.0.0.1:8000/dashboard` |
| Puerta trasera (bajada) | Laptop 2 (navegador) | `http://<IP_LAPTOP_1>:8000/puerta-trasera` |

Obtén la IP de la Laptop 1 con:

```bash
ip -4 addr show scope global
```

> [!IMPORTANT]
> Tailwind CSS, Leaflet y Chart.js se cargan desde CDN. Sin Internet la lógica sigue funcionando, pero la interfaz puede verse sin estilos y el mapa o la gráfica no se dibujarán. El guion completo de validación, incluidos rechazos, giros, penalidades y reentrenamiento, está en [GUIA_PRUEBAS.md](GUIA_PRUEBAS.md).

## Endpoints y Accesos Clave

| Recurso | Método | Descripción |
|---|---|---|
| `/control-turno` | GET | Panel del chofer, grilla de 32 paraderos y mapa Leaflet. |
| `/puerta-delantera` | GET | Lectora de subida con foco automático en DNI. |
| `/puerta-trasera` | GET | Lectora de bajada y manifiesto en vivo. |
| `/pasajeros` | GET | Registro, recarga, saldos e historial filtrable. |
| `/dashboard` | GET | Predicción de demanda, alertas y reentrenamiento. |
| `/api/turnos/iniciar` | POST | Abre turno con chofer, placa y hora fin programada. |
| `/api/turnos/{id}/avanzar-paradero` | POST | Incrementa `paso_actual` y difunde `paradero_actualizado`. |
| `/api/lectora/subida` | POST | Registra subida o difunde `subida_rechazada`. |
| `/api/lectora/bajada` | POST | Cobra la tarifa o difunde `bajada_rechazada`. |
| `/api/ml/predicciones` | GET | Demanda por paradero con filtros `hora` y `sentido`. |
| `/api/ml/reentrenar` | POST | Reentrena con sintético + viajes reales. |
| `/ws/bus` | WebSocket | Estado inicial y eventos `turno_iniciado`, `estado_actual`, `paradero_actualizado`, `turno_finalizado`, `subida_registrada`, `bajada_registrada`, `subida_rechazada`, `bajada_rechazada`. |
