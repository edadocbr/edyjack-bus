# Tasks

## 1. Entorno y dependencias

- [x] 1.1 Crear `requirements.txt` con `fastapi`, `uvicorn[standard]`, `apscheduler`, `pydantic`, `pytest` y `httpx`, y crear `.venv` en la raíz; verificar con `python -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python -c "import fastapi, uvicorn, apscheduler, pydantic, pytest, httpx"`.
- [x] 1.2 Crear el paquete `app/` con `main.py`, `api/`, `esquemas.py`, `errores.py` y `ws.py` sin acoplar `core/` a FastAPI; verificar con `python -m compileall app core data scripts` y con una prueba que importe `app.main` sin errores.

## 2. Dominio y persistencia extendidos

- [x] 2.1 Ampliar `core/modelos.py` con `chofer`, `placa_bus` y `hora_fin_programada` en `Turno` y `nombres` en `Pasajero`, conservando valores por defecto compatibles; verificar con pruebas unitarias nuevas de construcción y validación y con `pytest tests/test_pasajeros.py tests/test_turno.py`.
- [x] 2.2 Actualizar `core/puertos.py` y `data/repositorios.py` para persistir y reconstruir los campos nuevos de turnos y pasajeros; verificar con pruebas de ida y vuelta que lean un turno y un pasajero desde SQLite y conserven la metadata.
- [x] 2.3 Hacer idempotente la migración en `data/db.py` mediante `PRAGMA table_info` y `ALTER TABLE ADD COLUMN`, respaldando `data/buses.db` antes de aplicarla; verificar ejecutando `inicializar` dos veces sobre una copia de la base y comprobando que no hay columnas duplicadas y que pasajeros y viajes previos siguen presentes.
- [x] 2.4 Extender `ServicioPasajeros.registrar_pasajero` con `nombres` y `saldo_inicial >= 0` (registrando una `Recarga` cuando el saldo inicial es positivo) y `ServicioTurno.abrir_turno` con chofer, placa y hora `HH:MM`; verificar con pruebas unitarias del saldo inicial explícito, del registro sin nombres y de la hora de fin inválida, más `pytest tests/test_pasajeros.py tests/test_turno.py`.
- [x] 2.5 Cambiar `ServicioTurno.cerrar_turno` para descontar `min(S/ 3.00, saldo)`, asignar ese monto al viaje y cerrar el turno sin lanzar `SaldoInsuficiente`; verificar actualizando `tests/test_penalidad.py` con el caso de saldo S/ 1.00 y ejecutando `pytest tests/test_penalidad.py tests/test_bajada.py tests/test_integracion.py`.

## 3. Infraestructura HTTP

- [x] 3.1 Configurar `app/main.py` con CORS `allow_origins=["*"]`, inyección del proveedor SQLite y ciclo de vida que inicie y detenga el scheduler; verificar que `TestClient(app).get("/openapi.json")` responde 200 y que `uvicorn app.main:app --host 0.0.0.0 --port 8000` levanta sin errores.
- [x] 3.2 Definir en `app/esquemas.py` los modelos Pydantic de entrada/salida y las funciones de mapeo `ABIERTO → ACTIVO`, `CERRADO → COMPLETADO` y filtro inverso; verificar con pruebas unitarias que cubren ambos sentidos y `CERRADO_PENALIDAD` sin cambios.
- [x] 3.3 Implementar en `app/errores.py` los manejadores de `core/errores.py` (422 para invalidaciones, 409 para conflictos, 404 para no encontrado y turno inactivo, 400 para saldo insuficiente) y un único mapa de códigos `motivo`; verificar con pruebas HTTP que cada familia de error devuelve el código esperado y que el mapa produce `saldo_insuficiente` y `viaje_no_en_curso`.

## 4. Endpoints REST

- [x] 4.1 Implementar `POST /api/pasajeros`, `GET /api/pasajeros`, `GET /api/pasajeros/{dni}` y `POST /api/pasajeros/{dni}/recargar` usando solo servicios de `core/`; verificar con pruebas HTTP el registro con saldo inicial, el DNI duplicado, el listado con indicador `en_curso`, el detalle con 10 viajes recientes y la recarga inválida.
- [x] 4.2 Implementar `POST /api/turnos/iniciar`, `GET /api/turnos/activo`, `POST /api/turnos/{id}/avanzar-paradero` y `POST /api/turnos/{id}/finalizar`, validando que `id` corresponda al turno activo; verificar con pruebas HTTP los giros 32→33 y 63→64, la consulta con pasajeros a bordo, el rechazo por `id` ajeno y el conteo de viajes penalizados al finalizar.
- [x] 4.3 Implementar `POST /api/lectora/subida` y `POST /api/lectora/bajada` sin descontar al subir y devolviendo la bajada como `COMPLETADO`; verificar con pruebas HTTP la subida con saldo justo S/ 3.00, los rechazos por saldo, DNI no registrado, viaje previo y ausencia de turno, además de las tarifas de 6 y 25 tramos.
- [x] 4.4 Implementar `GET /api/viajes` con filtros opcionales y combinables `turno_id`, `dni` y `estado`, traduciendo `COMPLETADO` al estado interno; verificar con pruebas HTTP la consulta sin filtros, por turno, por estado y una combinación sin resultados.

## 5. Sincronización WebSocket

- [x] 5.1 Implementar `app/ws.py` con el gestor de conexiones y el endpoint `/ws/bus` que envía `estado_actual` al conectar; verificar con dos clientes WebSocket que ambos reciben el mismo snapshot inicial, incluido el caso sin turno activo.
- [x] 5.2 Emitir desde los routers `turno_iniciado`, `paradero_actualizado`, `subida_registrada`, `subida_rechazada`, `bajada_registrada`, `bajada_rechazada` y `turno_finalizado` con el sobre `{"tipo", "datos"}`; verificar con pruebas WebSocket un caso por tipo, incluidos los rechazos con `motivo` correcto.
- [x] 5.3 Hacer la difusión segura desde hilos externos y retirar conexiones desconectadas sin afectar a las demás; verificar con una prueba que cierre un cliente y confirme que el otro sigue recibiendo eventos y que el gestor ya no intenta escribir en el cerrado.

## 6. Cierre automático

- [x] 6.1 Programar `BackgroundScheduler` con `ZoneInfo("America/Lima")` e intervalo de 15 segundos en el ciclo de vida, con una función de verificación inyectable; verificar con `pytest tests/test_scheduler.py` los casos antes de la hora, a la hora exacta, después y con el servidor en UTC, sin penalidades duplicadas en ejecuciones repetidas.
- [x] 6.2 Difundir `turno_finalizado` desde el job del scheduler al cerrar automáticamente; verificar con una prueba WebSocket que el evento llegue a los clientes conectados y que el turno quede CERRADO con sus viajes penalizados.

## 7. Datos iniciales y verificación integral

- [x] 7.1 Crear `scripts/seed.py` idempotente que registre 10 pasajeros con DNIs de 8 dígitos, nombres y saldos variados (7 con saldo >= S/ 10.00 y 3 con saldo < S/ 3.00) usando servicios de `core/`; verificar ejecutándolo dos veces y comprobando por `GET /api/pasajeros` que siguen siendo 10 y que los saldos esperados se mantienen.
- [x] 7.2 Añadir una prueba de extremo a extremo con `TestClient` que recorra inicio de turno, subida, avance, bajada y cierre manual comprobando saldos, estados y eventos WebSocket; verificar con `pytest tests/test_api_integracion.py`.
- [x] 7.3 Verificar el acceso en red local arrancando `uvicorn app.main:app --host 0.0.0.0 --port 8000`, consultando `GET /api/turnos/activo` desde una segunda laptop y confirmando que un cliente WebSocket en esa laptop recibe los eventos en vivo.
- [x] 7.4 Ejecutar la suite completa y la validación del cambio; verificar con `pytest` (incluidas todas las pruebas nuevas) y `openspec validate api-websockets-turnos --strict`.
