# Design

## Context

La motivación está en `proposal.md`; los comportamientos exigidos están en los deltas de `specs/`. El estado actual relevante es:

- `core/modelos.py` define `Paradero` con `numero`, `nombre` y `distrito`; `core/ruta.py:4-37` contiene el catálogo canónico de 32 registros y la función de paso ping-pong. `core/` es Python puro y no puede importar frameworks (`tests/test_arquitectura.py`).
- `data/db.py` siembra `paraderos` con `INSERT OR IGNORE` y ya tiene un mecanismo de migraciones por columnas (`MIGRACIONES`). No hay columnas de coordenadas.
- `app/vistas.py:16-19` construye el catálogo que reciben las plantillas; `app/templates/control_turno.html` renderiza una grilla de 32 tarjetas; no existe contenedor `#mapa-ruta`.
- `app/static/js/bus.js` ya despacha los ocho eventos del canal como `bus:<tipo>`; las vistas los consumen de forma parcial. `lectoras.js:62-72` devuelve `{respuesta, datos}` y las plantillas deciden el feedback; `lectoras.js:118-122` convierte cualquier excepción en «No se pudo completar la operación».
- Las subidas responden 201 y las bajadas 200 con `ViajeVista` plano; los errores llevan `detail` (cadena o lista) y `motivo` (`app/errores.py`).
- Las pruebas de interfaz comparan cadenas e identificadores literales, no ejecutan JavaScript en navegador: hay que conservar los ocho nombres de eventos, `window.location.host`, los ID del DOM y los textos existentes.

## Goals / Non-Goals

**Goals:**

- Un único adaptador de respuesta en el cliente que trate `respuesta.ok` como éxito y aplane estructuras planas/anidadas.
- Coordenadas como dato de dominio puro, propagadas a persistencia y a las vistas sin acoplar `core/` a FastAPI ni a Leaflet.
- Un consumidor por vista que reaccione a los eventos del canal sin recargas, con una sola fuente de verdad para los contadores de a bordo.
- Mapa interactivo en `/control-turno` con polilínea, 32 marcadores y bus en vivo.

**Non-Goals:**

- Cambiar reglas de negocio, tarifas, penalidades, códigos HTTP ni la forma de los mensajes `/ws/bus`.
- Agregar endpoints nuevos o dependencias Python; el mapa usa CDN y degrada sin romper el panel si no carga.
- Modificar el dashboard de IA ni los artefactos de ML.
- Exigir precisión cartográfica de los 30 paraderos intermedios: se usan aproximaciones reales sobre la Av. Universitaria y se documentan en un único lugar.

## Decisions

### 1. Coordenadas en `core/`, migración en `data/`

`Paradero` pasa a ser un `dataclass(frozen=True)` con `lat: float` y `lng: float`; `core/ruta.py` las provee como literales. Extremos: paradero 1 `[-12.0846, -77.0928]`, paradero 32 `[-11.8689, -77.0324]`. Los valores intermedios se concentran en la tabla de `PARADEROS`, sin cálculo en tiempo de ejecución, para que el orden y la modalidad sigan siendo idénticos.

En SQLite, `ESQUEMA` declara `lat REAL`/`lng REAL`, `MIGRACIONES` agrega ambas columnas a bases ya creadas y la siembra pasa de `INSERT OR IGNORE` a un *upsert* que solo actualiza `lat`/`lng` por número, preservando nombres y distritos editados. `app/vistas.py` incluye `lat`/`lng` en el diccionario `PARADEROS` que reciben las plantillas. No se amplía `ParaderoVista` ni el payload de `/ws/bus`: el cliente resuelve la posición del bus con `numero` contra el catálogo local, evitando cambios en contratos ya cubiertos por pruebas.

**Alternativas consideradas:** endpoint `/api/paraderos` (descartada: nueva API y petición adicional innecesaria); incrustar coordenadas solo en la plantilla (descartada: contradice el catálogo canónico y dejaría `core/` sin la verdad); derivar coordenadas por interpolación lineal (descartada: no serían ubicaciones reales).

### 2. Adaptador de respuestas en `lectoras.js`

Se añaden helpers exportados: `valor(datos, claves)` para buscar un campo en la raíz o en contenedores habituales (`viaje`, `datos`, `data`, `resultado`), y `mensajeError(datos)` que prioriza `detail` (cadena o lista de errores de Pydantic) y solo usa `motivo` como último recurso. `configurarFeedback` delega la decisión de éxito/error a la función `ejecutar` de cada plantilla; esa función comprueba `respuesta.ok` en lugar de `status === 200` y devuelve `{texto, estilo}`. La excepción genérica «No se pudo completar la operación» queda reservada a fallos de red, nunca a respuestas HTTP con cuerpo.

La delantera consulta `GET /api/pasajeros/<dni>` para el saldo y la trasera para el saldo restante, reutilizando el mismo adaptador. Los montos se formatean con `Lectoras.formatearMonto` (`S/ XX.XX`).

**Alternativas consideradas:** cambiar la API para envolver las respuestas (descartada: ruptura de contrato y de pruebas); mantener un mapa de motivos en el cliente como fuente principal (descartada: el requisito es el `detail` exacto).

### 3. Eventos del canal como única fuente de los contadores

`bus.js` conserva su lista de ocho tipos y su despacho `bus:<tipo>`; no se modifica el protocolo. Cada vista registra receptores al inicializarse:

- `/puerta-delantera` y `/puerta-trasera`: `subida_registrada` incrementa `#a-bordo` y `bajada_registrada` lo decrementa; el éxito HTTP del formulario **solo** muestra la tarjeta, para evitar doble conteo. `turno_iniciado`, `paradero_actualizado` y `turno_finalizado` siguen usando `Lectoras.observarEstado`.
- `/control-turno`: `control-turno.js` ya agrega/quita filas; se refuerza para que el evento de subida resuelva el nombre y actualice el contador sin depender del siguiente avance, y para que `turno_finalizado` vacíe la tabla.
- `/pasajeros`: `pasajeros.js` suscribe `subida_registrada`, `bajada_registrada` y `turno_finalizado`, y programa una sola recarga agrupada de `cargarPasajeros()` y `cargarHistorial(filtroActual)` mediante microtarea/*debounce* corto, conservando el filtro seleccionado.

**Alternativas consideradas:** sondear la API con `setInterval` (descartada: retraso, tráfico innecesario y contradice el requisito reactivo); contar desde la respuesta HTTP local (descartada: duplica el evento del canal).

### 4. Corrección del catálogo global del navegador

Las plantillas declaran `const PARADEROS = ...`, que no crea `window.PARADEROS`; `lectoras.js` y el nuevo módulo de mapa lo lean como propiedad global. Se sustituye por `window.PARADEROS = {{ paraderos | tojson }};` en las plantillas que usan el catálogo. Es un cambio de ámbito, no de datos: el contenido y el orden se mantienen.

### 5. Mapa Leaflet aislado en un módulo

`base.html` gana un bloque `head`; `control_turno.html` carga el CSS de Leaflet por CDN en ese bloque y el JS antes de `control-turno.js`. El template incluye `<div id="mapa-ruta">`. Un nuevo `app/static/js/mapa-ruta.js` expone `window.MapaRuta` con `inicializar(paraderos)` y `moverBus(numero, modalidad)`: crea el mapa centrado en la ruta, la polilínea con los 32 puntos, marcadores con `bindTooltip`/`bindPopup` y un marcador destacado para el bus. `control-turno.js` llama a `moverBus` desde `render(turno)` y desde `paradero_actualizado`; el sentido se toma de `turno.modalidad`, ya presente en el estado. Si `window.L` no está disponible, el módulo no lanza errores y el resto del panel sigue operativo.

**Alternativas consideradas:** dibujar el trazado con Canvas propio (descartada: más código y sin interacción); poner Leaflet en `base.html` (descartada: descarga innecesaria en las otras tres vistas); empaquetar Leaflet localmente (descartada: el requisito pide CDN; se deja como mejora futura).

### 6. Verificación sin navegador

Las pruebas existentes no ejecutan JS, por lo que se complementan con pruebas de estática: presencia de `respuesta.ok`, ausencia de comparaciones `status === 200`, extracción de `detail`, listeners de los cinco eventos, CDN y `#mapa-ruta`, y 32 pares `lat`/`lng` con extremos exactos. Se ejecuta además la suite completa para confirmar reglas de negocio, esquemas y contratos WebSocket.

## Risks / Trade-offs

- **CDN de Leaflet sin acceso en la red de la demo** → el módulo comprueba `window.L` y deja el panel funcional; el mapa queda vacío hasta que haya conectividad.
- **Coordenadas intermedias aproximadas** → se centralizan en `core/ruta.py` y se validan los extremos; cualquier ajuste futuro es un cambio de datos, no de lógica.
- **Doble conteo por HTTP + WebSocket** → el contador se actualiza solo desde eventos del canal; las pruebas de estática verifican que el handler de éxito no modifique `#a-bordo`.
- **Condición de carrera en varias respuestas** → `configurarFeedback` ya usa un número de secuencia; se conserva para descartar respuestas tardías.
- **Bases SQLite preexistentes sin columnas** → la migración añade columnas y el *upsert* rellena coordenadas sin sobrescribir otros datos.
- **Pruebas sensibles a textos literales** → se conservan IDs, los ocho nombres de eventos y cadenas como «Avanzar al Siguiente Paradero»; se valida con `pytest` completo.

## Migration Plan

1. Desplegar primero el cambio de dominio y datos (`Paradero`, catálogo, esquema/migración y `app/vistas.py`); la aplicación sigue funcionando aunque el frontend aún no use coordenadas.
2. Desplegar los adaptadores de lectoras y los listeners WebSocket; verificar con dos pestañas/laptops que una subida y una bajada se reflejan sin recarga.
3. Desplegar Leaflet y el módulo de mapa; verificar avance manual y evento `paradero_actualizado`.
4. Rollback: revertir plantillas y JS (el esquema SQLite con columnas adicionales es compatible con la versión anterior y no necesita deshacerse).

## Open Questions

Ninguna que cambie los requisitos o la descomposición de tareas. La precisión de los paraderos intermedios queda registrada como supuesto en `proposal.md` y en el delta de `ruta-paraderos`.
