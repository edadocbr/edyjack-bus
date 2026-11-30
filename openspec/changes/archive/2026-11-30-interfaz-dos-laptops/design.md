# Design

## Context

El proyecto ya tiene reglas de negocio puras en `core/`, repositorios SQLite en `data/` y una capa HTTP delgada en `app/` con routers REST, broadcasts WebSocket y un scheduler de cierre. `app/main.py` solo registra los routers y el endpoint `/ws/bus`; no hay plantillas, archivos estáticos ni vistas HTML. La demostración debe funcionar con un servidor en la Laptop 1 y navegadores en ambas laptops, por `localhost` y por IP de LAN. Ver `proposal.md` para la motivación y los cuatro deltas de `specs/` para el comportamiento exigido.

## Goals / Non-Goals

**Goals:**

- Servir las cuatro vistas HTML desde el mismo proceso FastAPI, compartiendo layout, navegación y cliente de tiempo real.
- Reutilizar sin cambios los contratos REST y los eventos WebSocket existentes; la interfaz solo los consume.
- Mantener el cálculo de tarifas, tramos, penalidades y modalidad en `core/`, sin trasladarlo al navegador.
- Permitir operación simultánea en dos laptops sin configuración específica por equipo.

**Non-Goals:**

- Modificar reglas de negocio, esquemas de base de datos ni respuestas de la API.
- Implementar la página `/dashboard` del módulo de IA; solo se incluye su enlace en la navegación.
- Incorporar frameworks de cliente, build de frontend, autenticación de usuarios ni persistencia local en el navegador.
- Proveer Tailwind de forma offline: se usa CDN según el requerimiento, sin toolchain de assets.

## Decisions

**1. Capa web delgada en `app/` y plantillas Jinja2.** Se agrega un módulo de vistas con un `APIRouter` sin prefijo `/api`, un `Jinja2Templates` apuntando a `app/templates/` y un `StaticFiles` montado en `/static`. Los handlers inyectan el proveedor desde `app.state`, igual que los routers existentes, y pasan a las plantillas solo datos de presentación (catálogo de paraderos y título). No se crea una nueva capa de servicios para la UI. Alternativa descartada: consultar repositorios directamente desde las plantillas, que acoplaría la vista a la persistencia.

**2. Una plantilla base con bloques.** `base.html` contiene el `<head>` con Tailwind CDN, la barra de navegación superior (incluido `/dashboard`), un indicador global del estado del canal y los bloques `title`, `content` y `scripts`. Cada vista hereda y define solo su contenido. Alternativa descartada: repetir el layout en cuatro HTML, que dificultaría mantener la navegación y el cliente WebSocket.

**3. Cliente WebSocket único y reutilizable.** `static/js/bus.js` deriva el destino de `window.location.host` (`ws://` o `wss://` según el protocolo de la página) y expone un pequeño despachador de eventos del DOM para `estado_actual`, `turno_iniciado`, `paradero_actualizado`, `turno_finalizado`, `subida_registrada`, `bajada_registrada`, `subida_rechazada` y `bajada_rechazada`. Cada página se suscribe a los eventos que le interesan. La reconexión usa espera exponencial acotada y, al reconectar, el primer `estado_actual` vuelve a poblar la pantalla. Alternativa descartada: un socket por vista con lógica duplicada, propensa a divergencias entre laptops.

**4. Traducción de motivos en el cliente.** La API devuelve códigos (`pasajero_no_registrado`, `saldo_insuficiente`, `viaje_en_curso`, `turno_no_activo`, `viaje_no_en_curso`) en `motivo` y un `detail` que puede ser texto o lista de errores de validación. Se define un mapa único de códigos a los textos operativos exigidos (`DNI no registrado`, `Saldo insuficiente`, `Viaje EN_CURSO activo`, `No hay turno activo`, etc.) con `detail` como respaldo. Alternativa descartada: mostrar el `detail` crudo, que no es legible para el chofer durante una demostración.

**5. Datos complementarios vía API existente, sin nuevos endpoints.** Para la confirmación de subida y bajada se consulta `GET /api/pasajeros/{dni}` y se toman `nombres` y `saldo`; la tabla de a bordo se arma cruzando `pasajeros_a_bordo` del estado del turno con `GET /api/pasajeros`; el historial usa `GET /api/viajes?estado=...`, traduciendo `COMPLETADO` de la UI al valor que espera la API. El catálogo de 32 paraderos se renderiza desde `core.ruta.catalogo()` en el contexto Jinja para no inventar un endpoint de ruta. Alternativa descartada: agregar endpoints de catálogo o enriquecer `ViajeVista`, que cambiaría contratos ya especificados.

**6. Presentación del recorrido sin duplicar reglas de negocio.** El HTML genera los 32 nodos y el JavaScript resalta el actual aplicando la correspondencia del contador acumulativo (`(paso - 1) mod (2 × (32 - 1))`, invertido en VUELTA); la modalidad y los tramos mostrados siempre vienen en la respuesta de la API. Las tarifas se formatean desde `monto`, sin recalcularlas en el navegador. Alternativa descartada: calcular tarifa o tramos en JavaScript, que duplicaría `core/tarifas.py`.

**7. Feedback con ciclo de vida explícito.** Cada lectora mantiene una tarjeta única de éxito/error; un contador de secuencia descarta respuestas tardías, se usa `setTimeout` de 2500 ms para limpiar y se devuelve el foco al input. El formulario responde a `Enter` y conserva un botón visible para uso con mouse. Alternativa descartada: acumular tarjetas, que dejaría información obsoleta en pantalla durante la demostración.

## Risks / Trade-offs

- **Dependencia de internet para el CDN de Tailwind** → la demostración requiere conectividad; si falla, la página sigue siendo funcional con estilos básicos. Se documenta el requisito en el plan de despliegue.
- **`jinja2` no está instalado en `.venv`** → agregar la dependencia a `requirements.txt` e instalarla antes de ejecutar el servidor; no se asume que `fastapi` la arrastra en este entorno.
- **Cortes de WebSocket por cambio de red o reinicio del servidor** → reconexión con backoff acotado e indicador visible; el mensaje inicial restaura el estado.
- **Respuestas asíncronas fuera de orden** → contador de secuencia por lectora para que una respuesta antigua no sobrescriba la operación más reciente.
- **Acceso desde la Laptop 2 bloqueado por firewall o enlace a `127.0.0.1`** → el servidor debe escuchar en `0.0.0.0` y la URL del cliente se deriva del host visitado; se verifica en los pasos de prueba manual.
- **Diferencia entre el código de motivo de la API y el texto esperado** → mapa centralizado y prueba que valida cada uno de los cuatro rechazos de subida y el de bajada.
- **`turno_finalizado` proveniente del scheduler** → el mismo manejador de evento que el cierre manual limpia tablas y deshabilita acciones, sin depender de quién originó el cierre.

## Migration Plan

1. Agregar `jinja2` a `requirements.txt` e instalarlo en `.venv`.
2. Incorporar los directorios `app/templates/` y `app/static/`, el módulo de rutas HTML y el montaje de estáticos en `app/main.py`.
3. Reiniciar Uvicorn con enlace a todas las interfaces (`--host 0.0.0.0`) para permitir el acceso por IP local.
4. Verificar en Laptop 1 el flujo completo y en Laptop 2 la lectora trasera; no hay migración de datos.
5. Reversión: retirar las rutas HTML, plantillas y estáticos y restaurar `requirements.txt`; la API y la base de datos no se modifican.
