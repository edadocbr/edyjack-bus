# Proposal

## Why

El dominio (`core/`, `data/` y SQLite) ya resuelve el recaudo, la ruta de 32 paraderos, las tarifas y las penalidades, pero hoy solo es usable desde pruebas: no existe una capa HTTP ni un canal en vivo para operar el bus desde dos laptops en red local. Sin ese servidor, la demostración distribuida exige duplicar reglas de negocio en la interfaz y no hay forma de sincronizar puerta delantera, puerta trasera y panel del chofer.

## What Changes

- Crear `app/` como capa web delgada: FastAPI + Uvicorn con CORS abierto, `app/main.py`, routers en `app/api/`, esquemas Pydantic y composición de los servicios existentes de `core/`.
- Exponer los endpoints REST de pasajeros, turnos, lectoras e historial solicitados, traduciendo los errores de `core/errores.py` a respuestas HTTP (sin reimplementar validaciones de dominio).
- Extender el dominio y la persistencia con la metadata que el contrato HTTP requiere y que hoy no existe: `chofer`, `placa_bus` y `hora_fin_programada` en `Turno`; `nombres` y `saldo_inicial` en `Pasajero`, con migración idempotente de `data/buses.db`.
- Mapear la nomenclatura de la API (`ACTIVO`, `COMPLETADO`) a los estados canónicos de `core/` (`ABIERTO`, `CERRADO`) solo en la frontera HTTP, sin renombrar enums ni registros existentes.
- Ajustar el cierre de turno para que siempre finalize: la penalidad de S/ 3.00 se descuenta hasta agotar el saldo, sin dejar valores negativos ni abortar el cierre por `SaldoInsuficiente`.
- Añadir `/ws/bus` con un gestor de conexiones que envía el estado inicial y difunde eventos JSON tipados (`turno_iniciado`, `paradero_actualizado`, `subida_registrada`, `subida_rechazada`, `bajada_registrada`, `bajada_rechazada`, `turno_finalizado`).
- Programar con APScheduler una verificación cada 15 segundos en `America/Lima` que cierra automáticamente el turno vencido y emite `turno_finalizado`.
- Incorporar `requirements.txt`, entorno local `.venv` y `scripts/seed.py` idempotente con 10 pasajeros de prueba (7 con saldo >= S/ 10.00 y 3 con saldo < S/ 3.00) para cubrir éxitos, rechazos y penalidades.

## Capabilities

### New Capabilities

- `api-pasajeros`: registro con DNI de 8 dígitos, nombres y saldo inicial no negativo; listado con saldo e indicador de viaje `EN_CURSO`; detalle con historial reciente; recarga con monto positivo.
- `api-turnos`: inicio con chofer, placa y hora fin programada `HH:MM`; consulta del estado completo del turno activo; avance de paradero con inversión automática en terminales; cierre manual con penalidades.
- `api-viajes`: lectura de puerta delantera y trasera (subida y bajada) y consulta del historial con filtros por `turno_id`, `dni` y `estado`.
- `sincronizacion-websocket`: conexión `/ws/bus`, estado inicial enviado al conectar y eventos tipados para todas las operaciones del turno, incluidos rechazos.
- `cierre-automatico-turno`: verificación periódica de la hora programada en `America/Lima`, cierre automático y difusión del evento de finalización.

### Modified Capabilities

- `pasajeros-saldo`: el registro pasa a admitir nombres y saldo inicial explícito mayor o igual a S/ 0.00, en lugar de fijar siempre S/ 0.00.
- `turno-conductor`: el turno incorpora chofer, placa y hora fin programada, y su cierre deja de fallar cuando el saldo es inferior a la penalidad.
- `viajes-tarifas`: el cierre con penalidad descuenta como máximo el saldo disponible y garantiza que el turno se cierre incluso si algún pasajero no puede cubrir S/ 3.00.

## Impact

- Código: nuevos paquetes `app/` y `scripts/`; cambios acotados en `core/modelos.py`, `core/servicios.py`, `core/puertos.py`, `data/db.py` y `data/repositorios.py`.
- Datos: migración idempotente del esquema SQLite existente, preservando pasajeros, turnos y viajes ya registrados.
- APIs: 11 endpoints REST bajo `/api` y un WebSocket en `/ws/bus`, accesibles desde `0.0.0.0:8000` por CORS habilitado.
- Dependencias: `fastapi`, `uvicorn[standard]`, `apscheduler`, `pydantic`, `pytest` y `httpx`, instaladas en `.venv`.
- Pruebas: cobertura nueva de endpoints, eventos WebSocket, scheduler, seed y de las reglas de dominio modificadas, sin perder las pruebas actuales de `tests/`.
