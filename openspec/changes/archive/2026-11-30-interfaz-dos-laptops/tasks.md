# Tasks

## 1. Dependencias y estructura web

- [x] 1.1 Agregar `jinja2` a `requirements.txt` e instalarlo en `.venv`; verificar con `.venv/bin/python -c "import jinja2; print(jinja2.__version__)"` que la importación funciona.
- [x] 1.2 Crear `app/templates/`, `app/static/js/` y un módulo de vistas con `Jinja2Templates` y `StaticFiles`, montar los estáticos en `/static`, registrar las rutas `GET /` (redirección a `/control-turno`), `/puerta-delantera`, `/puerta-trasera`, `/control-turno` y `/pasajeros` en `app/main.py`; verificar que `.venv/bin/python -c "from app.main import app"` funciona y que `GET /` devuelve redirección 307 a `/control-turno`.

## 2. Plantilla base y cliente WebSocket compartido

- [x] 2.1 Crear `app/templates/base.html` con Tailwind CSS por CDN, barra de navegación superior con los enlaces a las cuatro vistas y a `/dashboard`, indicador de estado del canal y bloques reutilizables; verificar que las cuatro rutas devuelven 200 y que el HTML contiene `/dashboard`.
- [x] 2.2 Crear `app/static/js/bus.js` con construcción de URL desde `window.location.host` (`ws://`/`wss://`), reconexión con backoff acotado, despacho de los ocho tipos de evento y restauración desde `estado_actual`; verificar en DevTools que la conexión apunta a `ws://<host.visitado>/ws/bus` al abrir desde `localhost:8000` y desde la IP de la Laptop 1, sin recarga manual tras cortar el servidor.
- [x] 2.3 Agregar `tests/test_interfaz_web.py` con `TestClient` para redirección, rutas HTML, navegación y disponibilidad de `/static/js/bus.js`; verificar con `.venv/bin/python -m pytest -q tests/test_interfaz_web.py` que todas pasan.

## 3. Puerta delantera: lectora de subida

- [x] 3.1 Crear `app/templates/puerta_delantera.html` y su JavaScript para mostrar en tiempo real chofer, placa, hora fin, paradero con orden 1-32, nombre y distrito, modalidad `IDA`/`VUELTA`, `paso_actual` y cantidad a bordo desde `estado_actual`; verificar en navegador con un turno activo y tras un avance del chofer.
- [x] 3.2 Implementar campo DNI de 8 dígitos con `autofocus` permanente, envío con `Enter` a `POST /api/lectora/subida` y tarjeta verde con nombre, paradero de subida y saldo obtenido de `GET /api/pasajeros/{dni}`; verificar una subida real y comprobar que no se descuenta tarifa.
- [x] 3.3 Implementar el mapa de motivos y tarjeta roja con los textos exactos `DNI no registrado`, `Saldo insuficiente`, `Viaje EN_CURSO activo` y `No hay turno activo`, limpieza y reenfoque a los 2,5 segundos y descarte de respuestas tardías; verificar los cuatro rechazos en navegador y con una prueba que cubra cada código de motivo.
- [x] 3.4 Agregar `tests/test_interfaz_lectora.py` con pruebas de render de la plantilla y de estado vacío sin turno; verificar con `.venv/bin/python -m pytest -q tests/test_interfaz_lectora.py` que pasan.

## 4. Puerta trasera: lectora de bajada

- [x] 4.1 Crear `app/templates/puerta_trasera.html` y su JavaScript para sincronizar vía `/ws/bus` el paradero actual, modalidad y `paso_actual` sin recargar; verificar que un avance en `/control-turno` se refleja en la Laptop 2 en menos de un segundo.
- [x] 4.2 Implementar campo DNI con `autofocus` y envío con `Enter` a `POST /api/lectora/bajada`, mostrando paradero y paso de subida frente a los de bajada, tramos, tarifa (S/ 1.00 a S/ 3.00) y saldo restante en verde desde `GET /api/pasajeros/{dni}`; verificar el caso de subida en paso 5 y bajada en paso 10 con S/ 1.00 y saldo actualizado.
- [x] 4.3 Implementar alerta roja para bajada sin viaje `EN_CURSO` o sin turno activo, con el mismo ciclo de limpieza y reenfoque de 2,5 segundos; verificar que un DNI sin viaje muestra el motivo y que el saldo permanece sin cambios.
- [x] 4.4 Ampliar `tests/test_interfaz_lectora.py` con render de la vista trasera y validación del texto de rechazo de bajada; verificar con `.venv/bin/python -m pytest -q tests/test_interfaz_lectora.py` que pasan.

## 5. Control de turno: panel del chofer y simulador

- [x] 5.1 Implementar en `app/templates/control_turno.html` el formulario de inicio con chofer, placa y hora `HH:MM` enlazado a `POST /api/turnos/iniciar`, con transición a la vista de recorrido y visualización del error de hora inválida; verificar que al iniciar se muestra el paradero 1 en IDA.
- [x] 5.2 Renderizar los 32 paraderos desde `core.ruta.catalogo()` y resaltar el actual según modalidad; verificar en navegador los casos paso 1, transición 32→33 (paradero 31, VUELTA) y 63→64 (paradero 2, IDA).
- [x] 5.3 Implementar el botón **"Avanzar al Siguiente Paradero"** contra `POST /api/turnos/{id}/avanzar-paradero` y actualizar por `paradero_actualizado`; verificar que ambas lectoras cambian de paradero sin recarga.
- [x] 5.4 Implementar la tabla de pasajeros a bordo cruzando `pasajeros_a_bordo` con `GET /api/pasajeros` y actualizándola con `subida_registrada`, `bajada_registrada` y `turno_finalizado`; verificar que una subida agrega DNI, nombre y paradero de subida y que una bajada lo retira.
- [x] 5.5 Implementar el botón **"Finalizar Turno Ahora"** contra `POST /api/turnos/{id}/finalizar` y el resumen de evasores con S/ 3.00 por penalidad o S/ 0.00 sin pendientes, atendiendo también el evento del cierre automático; verificar los casos de dos evasores (S/ 6.00) y ninguno (S/ 0.00) con pruebas de integración.
- [x] 5.6 Agregar `tests/test_interfaz_control_turno.py` para el formulario inicial sin turno, la presencia de los 32 paraderos y el resumen de penalidades; verificar con `.venv/bin/python -m pytest -q tests/test_interfaz_control_turno.py` que pasan.

## 6. Gestión de pasajeros, recargas e historial

- [x] 6.1 Implementar en `app/templates/pasajeros.html` el formulario de registro (`POST /api/pasajeros`) y la tabla con DNI, nombres, saldo y badge `EN_CURSO`; verificar alta correcta, error por DNI duplicado y badge en un pasajero con viaje activo.
- [x] 6.2 Implementar el modal de recarga rápida contra `POST /api/pasajeros/{dni}/recargar` con actualización de saldo en la fila; verificar S/ 10.00 → S/ 15.50 tras S/ 5.50 y rechazo de monto cero.
- [x] 6.3 Implementar el historial con filtro `TODOS`, `EN_CURSO`, `COMPLETADO`, `CERRADO_PENALIDAD` usando `GET /api/viajes`; verificar que cada filtro muestra solo su estado y que `TODOS` es el valor inicial.
- [x] 6.4 Agregar `tests/test_interfaz_pasajeros.py` para render de la vista, presencia de los cuatro filtros y errores de alta/recarga; verificar con `.venv/bin/python -m pytest -q tests/test_interfaz_pasajeros.py` que pasan.

## 7. Verificación integral de la demostración en dos laptops

- [x] 7.1 Ejecutar el servidor con `uvicorn app.main:app --host 0.0.0.0 --port 8000`, sembrar pasajeros con `scripts/seed.py` y validar en la Laptop 1 el flujo iniciar turno → subir → avanzar → bajar → finalizar con penalidad, observando los textos y saldos en pantalla.
- [x] 7.2 Validar desde la Laptop 2 en `http://<IP_LAPTOP_1>:8000/puerta-trasera` la sincronización del paradero y la bajada en vivo, sin recargar ni configurar la URL del WebSocket; verificar en DevTools que no hay errores de conexión.
- [x] 7.3 Ejecutar `.venv/bin/python -m pytest -q` y verificar que toda la suite existente y la nueva pasa sin regresiones en las reglas de negocio de DNI, saldo mínimo, viaje `EN_CURSO`, tramos/tarifa y penalidad.
