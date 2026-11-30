# Tasks

## 1. Coordenadas de los 32 paraderos y propagación al cliente

- [x] 1.1 Ampliar `Paradero` en `core/modelos.py` con `lat: float` y `lng: float`, y completar los 32 registros de `core/ruta.py` con los extremos `[-12.0846, -77.0928]` y `[-11.8689, -77.0324]` y aproximaciones reales intermedias; verificar con `pytest tests/test_ruta.py` y una prueba nueva que valide 32 pares de coordenadas y los extremos exactos.
- [x] 1.2 Agregar `lat REAL`/`lng REAL` a `ESQUEMA`, a `MIGRACIONES` y convertir la siembra en un *upsert* que actualice solo coordenadas por número en `data/db.py`; verificar con `pytest tests/test_db.py` y una prueba nueva sobre una base creada con el esquema anterior.
- [x] 1.3 Incluir `lat` y `lng` en el catálogo que `app/vistas.py` entrega a las plantillas; verificar con `pytest tests/test_interfaz_control_turno.py` y una prueba nueva que compruebe 32 pares en el HTML de `/control-turno`.
- [x] 1.4 Confirmar que las reglas de negocio no cambian: ejecutar `pytest tests/test_subida.py tests/test_bajada.py tests/test_tarifas.py tests/test_penalidad.py tests/test_turno.py tests/test_arquitectura.py` y verificar que todas pasan.

## 2. Respuestas y mensajes de las lectoras

- [x] 2.1 Agregar en `app/static/js/lectoras.js` los helpers para extraer campos de respuestas planas o anidadas (`viaje`, `datos`, `data`, `resultado`) y para obtener el `detail` exacto de FastAPI como cadena o lista; verificar con una prueba de estática que compruebe `respuesta.ok` y la ausencia de comparaciones `status === 200`.
- [x] 2.2 Actualizar el script inline de `app/templates/puerta_delantera.html` para tratar `respuesta.ok` (200 y 201) como éxito y mostrar tarjeta verde con nombre, paradero de subida y saldo `S/ XX.XX` consultado por DNI; verificar con una prueba de estática y con `pytest tests/test_interfaz_lectora.py tests/test_api_lectora.py`.
- [x] 2.3 Actualizar el script inline de `app/templates/puerta_trasera.html` para mostrar en tarjeta verde pasos de subida y bajada, tramos, tarifa (`monto`) y saldo restante, con montos `S/ XX.XX` y soporte plano/anidado; verificar con una prueba de estática y con `pytest tests/test_api_lectora.py tests/test_esquemas.py`.
- [x] 2.4 Hacer que ambos formularios muestren en tarjeta roja el `detail` exacto para 400, 404, 409 y 422, reservando «No se pudo completar la operación» solo a fallos de red; verificar con `pytest tests/test_errores_http.py` y una prueba de estática sobre el texto extraído.
- [x] 2.5 Añadir en `/puerta-delantera` receptores de `subida_registrada` y `bajada_registrada` que actualicen `#a-bordo` sin tocarlo en el handler HTTP; verificar con una prueba de estática y con `pytest tests/test_ws_eventos.py`.

## 3. Sincronización reactiva en todas las vistas

- [x] 3.1 Mantener `app/static/js/bus.js` con los ocho nombres de eventos y el despacho `bus:<tipo>` intactos; verificar con `pytest tests/test_interfaz_web.py tests/test_ws.py`.
- [x] 3.2 Reforzar `app/static/js/control-turno.js` para agregar/quitar filas de `Pasajeros a bordo` en cuanto llegan `subida_registrada` y `bajada_registrada`, sin esperar al siguiente paradero, y vaciar la tabla en `turno_finalizado`; verificar con una prueba de estática y con `pytest tests/test_interfaz_control_turno.py tests/test_ws_eventos.py`.
- [x] 3.3 Añadir en `app/templates/puerta_trasera.html` receptores de `subida_registrada`, `bajada_registrada` y `turno_finalizado` que mantengan el contador `#a-bordo` y la tabla `#listado-pasajeros` al instante; verificar con una prueba de estática y con `pytest tests/test_interfaz_lectora.py`.
- [x] 3.4 Suscribir `pasajeros.js` a `subida_registrada`, `bajada_registrada` y `turno_finalizado`, agrupando la recarga de saldos e historial y conservando el filtro activo; verificar con una prueba de estática y con `pytest tests/test_interfaz_pasajeros.py tests/test_api_pasajeros.py`.
- [x] 3.5 Verificar con dos clientes WebSocket simultáneos (`tests/test_ws_eventos.py` o prueba nueva) que una subida y una bajada se entregan a todas las vistas sin recarga; documentar el resultado como parte de la verificación de esta tarea.

## 4. Mapa interactivo de la ruta en `/control-turno`

- [x] 4.1 Agregar un bloque `head` en `app/templates/base.html`, cargar Leaflet CSS/JS por CDN solo en `app/templates/control_turno.html` e incluir el contenedor `#mapa-ruta`; verificar con una prueba de estática y con `pytest tests/test_interfaz_web.py tests/test_interfaz_control_turno.py`.
- [x] 4.2 Sustituir `const PARADEROS` por `window.PARADEROS = {{ paraderos | tojson }};` en las plantillas que usan el catálogo, conservando los 32 nombres y distritos; verificar con `pytest tests/test_interfaz_lectora.py` y una prueba de estática sobre las cuatro plantillas.
- [x] 4.3 Crear `app/static/js/mapa-ruta.js` con `window.MapaRuta.inicializar(paraderos)` y `moverBus(numero, modalidad)`: polilínea de 32 puntos, marcadores con tooltip/popup de número, nombre y distrito, y marcador destacado del bus con `IDA`/`VUELTA`; verificar con una prueba de estática y revisión manual de los 32 marcadores en el navegador.
- [x] 4.4 Conectar `control-turno.js` con `MapaRuta` desde `render(turno)` y desde `paradero_actualizado`, incluido el avance por botón; verificar con una prueba de estática y con `pytest tests/test_ws.py tests/test_api_turnos.py`.
- [x] 4.5 Comprobar degradación segura cuando `window.L` no está disponible: el panel sigue operativo y no se lanzan errores; verificar con una prueba de estática sobre la guarda de inicialización.

## 5. Verificación final de integración

- [x] 5.1 Ejecutar la suite completa con `pytest` y verificar que pasan todas las pruebas existentes, incluidas las de reglas de negocio, API, WebSocket, esquemas y ML.
- [x] 5.2 Verificar manualmente en dos laptops del mismo `window.location.host` que subida, bajada, avance y cierre se reflejan sin recarga en delantera, trasera, control de turno y pasajeros, con el mapa moviéndose en cada avance.
- [x] 5.3 Ejecutar `openspec validate mejoras-ui-mapa-realtime --strict` y confirmar que los cinco deltas y `tasks.md` quedan válidos.
