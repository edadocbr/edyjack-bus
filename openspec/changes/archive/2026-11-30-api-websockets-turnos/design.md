# Design

## Context

El proyecto ya tiene un dominio en Python puro (`core/modelos.py`, `core/servicios.py`, `core/ruta.py`, `core/tarifas.py`) y una persistencia SQLite (`data/db.py`, `data/repositorios.py`) con pruebas en `tests/`. No existe `app/`: la única forma de ejecutar las reglas es invocando servicios desde código. El contrato solicitado introduce datos que hoy no existen (`chofer`, `placa_bus`, `hora_fin_programada`, `nombres`, `saldo_inicial`) y nombres de estado distintos (`ACTIVO`, `COMPLETADO` frente a `ABIERTO`, `CERRADO`). Además, `ServicioTurno.cerrar_turno` aborta si un saldo no cubre la penalidad. La motivación completa está en `proposal.md` y el comportamiento esperado en los deltas bajo `specs/`.

## Goals / Non-Goals

**Goals:**

- Mantener `core/` libre de dependencias de FastAPI, Pydantic o APScheduler; la capa web solo compone servicios y traduce entradas/salidas.
- Persistir la nueva metadata sin perder los datos ya existentes en `data/buses.db`.
- Unificar el manejo de errores de dominio y las rechazos WebSocket en un solo lugar para que ambas laptops vean el mismo motivo.
- Hacer que el cierre de turno sea siempre completable, con descuentos que nunca dejan saldo negativo.
- Dejar el servidor listo para arrancar con un solo comando y poblar la base con datos de prueba reproducibles.

**Non-Goals:**

- No construir interfaces Jinja2/Tailwind/Chart.js ni el dashboard de IA; solo la API y el canal de sincronización que esas interfaces consumirán.
- No renombrar los enums ni las filas existentes: `ABIERTO` y `CERRADO` siguen siendo la representación canónica.
- No reimplementar validación de DNI, saldo mínimo, tramos ni tarifas fuera de `core/`.
- No permitir operar turnos arbitrarios por `id`; el `id` solo identifica al turno activo.
- No introducir autenticación, bases externas ni despliegue en la nube; CORS abierto es aceptable solo para la red local de la demostración.

## Decisions

**1. Capa web delgada con inyección de dependencias.** `app/main.py` crea un `RepositoriosSQLite` compartido y expone una función `proveedor()` que los routers reciben con `Depends`. Los routers construyen los servicios de `core/` y nunca acceden a SQL. Se rechazó colocar reglas en los routers porque duplicaría las validaciones ya probadas en `tests/`.

**2. Extensión del dominio, no metadata paralela.** `Turno` incorpora `chofer: str`, `placa_bus: str` y `hora_fin_programada: time | None` con valores por defecto para no romper las pruebas actuales; `Pasajero` incorpora `nombres: str` con valor por defecto vacío. `saldo_inicial` no se almacena como columna nueva: es un parámetro de `registrar_pasajero` que inicializa `saldo` y, cuando es positivo, genera una `Recarga` para conservar la auditoría. Se descartó guardar los campos en `app/` porque convertiría a la capa web en dueña del estado del turno.

**3. Migración SQLite idempotente.** `data/db.py` ejecuta `ALTER TABLE ... ADD COLUMN` solo cuando `PRAGMA table_info` indica que falta la columna: `turnos(chofer TEXT NOT NULL DEFAULT '', placa_bus TEXT NOT NULL DEFAULT '', hora_fin_programada TEXT)` y `pasajeros(nombres TEXT NOT NULL DEFAULT '')`. Las restricciones y el índice único de turno abierto se conservan. Se rechazó recrear las tablas por el riesgo de perder viajes históricos.

**4. Traducción de estados en la frontera HTTP.** Dos funciones puras en `app/esquemas.py` convierten `ABIERTO → ACTIVO`, `CERRADO → COMPLETADO` para viajes y `CERRADO_PENALIDAD` sin cambios; el filtro `estado=COMPLETADO` se traduce de vuelta a `CERRADO`. Se rechazó renombrar los enums porque obligaría a migrar todos los registros y las specs existentes.

**5. Identificador de turno validado contra el turno activo.** Los servicios siguen operando sobre el único turno abierto. Cada endpoint con `{id}` compara ese valor con `turno.id` y responde 404 si no existe coincidencia. Se descartó añadir `obtener_por_id` y cerrar turnos históricos porque relajaría la invariante de un solo turno activo.

**6. Mapa único de errores.** Los manejadores de excepciones de FastAPI convierten errores de `core/errores.py`: invalidaciones (`DniInvalido`, `MontoInvalido`, `PasoInvalido`, formato de hora) en 422; `PasajeroYaExistente`, `TurnoYaAbierto` y `ViajeEnCursoExistente` en 409; `PasajeroNoEncontrado`, `ViajeNoEncontrado` y `TurnoNoAbierto` en 404; `SaldoInsuficiente` en 400. El mismo mapa produce los códigos `motivo` de los eventos rechazados (`dni_invalido`, `pasajero_no_registrado`, `turno_no_activo`, `viaje_en_curso`, `saldo_insuficiente`, `viaje_no_en_curso`).

**7. Gestor WebSocket con difusión explícita.** `app/ws.py` mantiene el conjunto de conexiones, envía un mensaje inicial `estado_actual` al aceptar la conexión y difunde `{"tipo": ..., "datos": ...}` con un `asyncio.Lock` por conexión. Los eventos se emiten desde los routers después de que la transacción de `core/` termina; los rechazos se emiten en la rama de excepción. El tipo `estado_actual` complementa los siete eventos pedidos para representar el snapshot inicial sin falsificar un `turno_iniciado`.

**8. Scheduler en un hilo propio.** Se usa `BackgroundScheduler` con `timezone=ZoneInfo("America/Lima")` en el ciclo de vida de FastAPI con intervalo de 15 segundos. El job invoca los servicios de `core/` de forma síncrona y difunde `turno_finalizado` con `asyncio.run_coroutine_threadsafe` sobre el loop guardado al arrancar. Se rechazó `AsyncIOScheduler` porque las escrituras SQLite bloquearían el event loop y degradarían la entrega WebSocket.

**9. Penalidad acotada al saldo.** `ServicioTurno.cerrar_turno` calcula `descuento = min(PENALIDAD, saldo)`, asigna ese valor a `viaje.monto`, descuenta el saldo y marca `CERRADO_PENALIDAD`. Ya no lanza `SaldoInsuficiente`, por lo que el turno siempre llega a `CERRADO`. Se descartaron la deuda negativa y omitir el descuento: el primero rompe la restricción de saldo no negativo y el segundo ignora la regla de penalidad.

**10. Seed a través de servicios.** `scripts/seed.py` usa `RepositoriosSQLite` y `ServicioPasajeros`, comprueba `obtener(dni)` antes de crear y registra 10 DNIs con nombres y saldos variados (7 mayores o iguales a S/ 10.00 y 3 menores a S/ 3.00). Se rechazó insertar con SQL directo porque saltaría validaciones y dejaría sin auditar los saldos iniciales.

**11. Verificación con `TestClient` y reloj inyectable.** Las pruebas HTTP usan `httpx.TestClient` con `dependency_overrides` para un proveedor en memoria; las pruebas WebSocket usan el cliente WebSocket del mismo `TestClient`; el scheduler se prueba con un reloj inyectado en lugar de esperar 15 segundos reales.

## Risks / Trade-offs

- El `BackgroundScheduler` difunde desde otro hilo → se guarda el loop principal al arrancar y se usa `run_coroutine_threadsafe`; las conexiones muertas se descartan sin interrumpir a las demás.
- SQLite permite un solo escritor → las transacciones existentes ya usan `BEGIN IMMEDIATE`; se mantienen cortas y se evita escribir desde el bucle de eventos.
- La migración altera una base con datos reales de prueba → se respalda `data/buses.db` antes de aplicarla y las columnas nuevas son compatibles con filas antiguas.
- El mapeo `CERRADO → COMPLETADO` puede confundir a clientes que conozcan el dominio → se documenta en `app/esquemas.py` y se cubre con pruebas de historial y filtros.
- La penalidad parcial cambia el monto esperado en algunos viajes → queda reflejada en `specs/viajes-tarifas/spec.md` y se ajustan las pruebas de penalidad existentes.
- `allow_origins=["*"]` es inseguro fuera de una red local → se limita el arranque recomendado a `0.0.0.0:8000` dentro de la demostración; no se añade autenticación en este cambio.
- `.venv` no se versiona → `requirements.txt` debe contener las seis dependencias pedidas y el README o las tareas deben indicar `python -m venv .venv` y `pip install -r requirements.txt`.

## Migration Plan

1. Detener cualquier proceso que use `data/buses.db` y copiar el archivo como respaldo.
2. Aplicar las extensiones de esquema idempotentes desde `data/db.py` al inicializar el proveedor.
3. Actualizar `core/` y `data/` con los nuevos campos y la penalidad acotada; ejecutar la suite actual para confirmar que no hay regresiones.
4. Crear `app/`, `scripts/seed.py` y `requirements.txt`; instalar dependencias en `.venv`.
5. Ejecutar el seed y verificar los 10 pasajeros y sus saldos por `GET /api/pasajeros`.
6. Arrancar con `uvicorn app.main:app --host 0.0.0.0 --port 8000`, conectar dos clientes a `/ws/bus` y recorrer inicio, subida, avance, bajada y cierre manual.
7. Para revertir: detener Uvicorn, restaurar el respaldo de `data/buses.db` y volver al commit anterior del código.
