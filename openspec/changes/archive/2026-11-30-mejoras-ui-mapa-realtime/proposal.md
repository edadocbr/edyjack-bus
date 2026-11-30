# Proposal

## Why

La demostración ya publica correctamente los eventos del turno por `/ws/bus`, pero las vistas no los consumen de forma uniforme: el contador y las tablas de pasajeros a bordo se retrasan, `/pasajeros` conserva saldos e historial obsoletos y las lectoras muestran el falso error «No se pudo completar la operación» cuando una subida termina con HTTP 201 porque el cliente solo trata el 200 como éxito. Además, el recorrido de la Av. Universitaria se sigue únicamente con una grilla de 32 tarjetas, sin representación geográfica, lo que dificulta explicar el trayecto en la demostración universitaria.

## What Changes

- Aceptar toda respuesta HTTP exitosa (`response.ok`, incluidos 200 y 201) en las lectoras y mapear los campos devueltos por la API, en estructura plana o anidada, para mostrar siempre la tarjeta verde correcta:
  - Subida: nombre del pasajero, paradero de subida y saldo vigente con formato `S/ XX.XX`.
  - Bajada: pasajero, paradero/paso de subida frente a paradero/paso de bajada, tramos, tarifa descontada y saldo restante, todos los montos con formato `S/ XX.XX`.
- Mostrar en tarjeta roja el mensaje **exacto** del campo `detail` de FastAPI para rechazos 400, 404, 409 y 422, sin reemplazarlo por textos genéricos.
- Hacer que `bus.js`, `lectoras.js` y el resto del frontend reaccionen de inmediato a `turno_iniciado`, `paradero_actualizado`, `subida_registrada`, `bajada_registrada` y `turno_finalizado`: contador de a bordo en ambas puertas, filas en `Pasajeros a bordo` de `/control-turno` y en `/puerta-trasera`, y saldos/historial de `/pasajeros`, sin recargar ni esperar el siguiente paradero.
- Incorporar `lat` y `lng` a los 32 paraderos del catálogo canónico, conservando número, nombre y distrito; los extremos son los indicados (`[-12.0846, -77.0928]` y `[-11.8689, -77.0324]`) y los intermedios se ubican con coordenadas reales aproximadas sobre la Av. Universitaria, supuesto que se documenta y puede ajustarse sin afectar las reglas de negocio.
- Incluir Leaflet por CDN en `/control-turno` y renderizar `#mapa-ruta` con la polilínea completa, 32 marcadores con tooltip/popup (número, nombre, distrito) y un marcador del bus en vivo que se desplaza al avanzar o al recibir `paradero_actualizado`, indicando el sentido `IDA`/`VUELTA`.
- No se modifican las reglas de dominio (`core/`), los códigos de estado HTTP de la API ni los contratos existentes de `/ws/bus`; se conservan identificadores, textos y patrones que verifican las pruebas actuales.

## Capabilities

### New Capabilities

- `mapa-ruta-interactivo`: representación geográfica de la ruta con Leaflet, marcadores de los 32 paraderos y marcador del bus en vivo sincronizado con el turno.

### Modified Capabilities

- `ruta-paraderos`: el catálogo de 32 paraderos incorpora coordenadas `lat`/`lng` y las expone a las vistas.
- `interfaz-lectoras`: éxito por `response.ok` con mapeo plano/anidado de la respuesta y errores con el `detail` exacto de FastAPI.
- `interfaz-control-turno`: reacción inmediata a todos los eventos del turno y visualización del mapa interactivo.
- `interfaz-pasajeros`: actualización en vivo de saldos e historial ante eventos de subida y bajada.

## Impact

- Frontend: `app/static/js/bus.js`, `lectoras.js`, `control-turno.js`, `pasajeros.js`; scripts inline de `app/templates/puerta_delantera.html`, `puerta_trasera.html`, `control_turno.html` y `pasajeros.html`.
- Dominio y datos: `core/modelos.py`, `core/ruta.py`, `data/db.py` y `app/vistas.py` para transportar las coordenadas sin acoplar `core/` a frameworks.
- Dependencia nueva solo en el navegador: Leaflet CSS/JS por CDN; sin nuevas dependencias Python.
- Pruebas: se añaden verificaciones de coordenadas, mapeo de respuestas y consumo de eventos; se ejecuta la suite completa de `tests/` para confirmar que no se rompen las reglas de negocio ni los contratos actuales.
