# Proposal

## Why

La API, las reglas de negocio y el canal WebSocket ya permiten operar el recaudo, pero la demostración solo se puede ejecutar mediante `curl` o clients técnicos. Sin vistas web no es posible mostrar en vivo, desde dos laptops conectadas a la misma red, el flujo completo de subida, avance de paradero, bajada, cierre de turno y gestión de tarjetas.

## What Changes

- Agregar `jinja2` a `requirements.txt` e instalarlo en el entorno virtual de desarrollo.
- Incorporar rutas HTML en FastAPI: `GET /` (redirección a `/control-turno`), `/puerta-delantera`, `/puerta-trasera`, `/control-turno` y `/pasajeros`, todas derivadas de una plantilla base común con navegación superior y enlace al módulo de IA en `/dashboard`.
- Crear `app/templates/` y `app/static/`, con Tailwind CSS vía CDN y JavaScript puro (sin frameworks de cliente) compartiendo un cliente WebSocket que construye la URL desde `window.location.host` y se reconecta automáticamente.
- Implementar la lectora de subida con campo DNI de 8 dígitos con `autofocus` permanente, envío con `Enter` a `POST /api/lectora/subida` y tarjeta de feedback verde/roja que muestra nombre, paradero y saldo, o el motivo exacto del rechazo traducido a texto para el operador.
- Implementar la lectora de bajada con envío a `POST /api/lectora/bajada`, visualización en tiempo real del paradero, sentido y `paso_actual`, y detalle de subida/bajada, tramos, tarifa y saldo restante (o alerta de viaje `EN_CURSO` inexistente).
- Implementar el panel del chofer con formulario de inicio de turno, indicador de los 32 paraderos con resaltado del actual y sentido `IDA`/`VUELTA`, botón de avance, tabla de pasajeros a bordo y cierre manual con resumen de evasores penalizados.
- Implementar la vista de pasajeros con registro, recarga rápida mediante modal, tabla de saldos con badge `EN_CURSO` e historial filtrable por estado.
- Reutilizar los endpoints REST existentes sin modificar la lógica de negocio de `core/` ni los contratos de la API; los datos complementarios (nombres, saldo, catálogo de paraderos) se obtienen de `GET /api/pasajeros`, `GET /api/pasajeros/{dni}` y del catálogo renderizado por Jinja.
- **Supuesto**: el enlace a `/dashboard` se incluye en la navegación, pero la página del módulo de IA no se implementa en este cambio porque aún no existe ese módulo en el repositorio.

## Capabilities

### New Capabilities

- `interfaz-web`: estructura HTML compartida, navegación entre vistas, activos estáticos y ciclo de vida de la conexión WebSocket del navegador (URL relativa al host y reconexión).
- `interfaz-lectoras`: comportamiento observable de las vistas de puerta delantera y trasera, incluida la captura de DNI, el feedback de operación y la sincronización del estado del paradero.
- `interfaz-control-turno`: comportamiento observable del panel del chofer, incluido el indicador del recorrido, el avance de paraderos, la tabla de a bordo y el cierre con penalidades.
- `interfaz-pasajeros`: comportamiento observable de la gestión de tarjetas, recargas e historial de viajes filtrable desde la interfaz web.

### Modified Capabilities

## Impact

- **Código**: `app/main.py` (montaje de plantillas, estáticos y rutas HTML), nuevos módulos en `app/` para las vistas, `app/templates/` y `app/static/`; el dominio en `core/`, los repositorios en `data/` y los endpoints `/api/*` permanecen intactos.
- **Dependencias**: se agrega `jinja2` a `requirements.txt`; Tailwind se carga por CDN, por lo que no se incorpora toolchain de frontend ni empaquetado de assets.
- **API existente**: se consumen `POST /api/turnos/iniciar`, `POST /api/turnos/{id}/avanzar-paradero`, `POST /api/turnos/{id}/finalizar`, `POST /api/lectora/subida`, `POST /api/lectora/bajada`, `GET /api/pasajeros`, `POST /api/pasajeros`, `POST /api/pasajeros/{dni}/recargar`, `GET /api/pasajeros/{dni}` y `GET /api/viajes`, sin cambios de contrato.
- **WebSocket**: se consumen `estado_actual`, `turno_iniciado`, `paradero_actualizado`, `turno_finalizado`, `subida_registrada`, `bajada_registrada`, `subida_rechazada` y `bajada_rechazada` desde el cliente web.
- **Operación**: Laptop 1 sirve la aplicación en `localhost:8000` y expone la IP local; Laptop 2 accede por `http://<IP_LAPTOP_1>:8000` sin configuración adicional.
- **Pruebas**: nuevos tests de rutas y plantillas con `TestClient`, sin modificar las pruebas de reglas de negocio existentes.
