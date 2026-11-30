# Spec Delta

## MODIFIED Requirements

### Requirement: Avance al siguiente paradero

El panel SHALL ofrecer el botón **"Avanzar al Siguiente Paradero"** que envía `POST /api/turnos/{id}/avanzar-paradero` para el turno activo y actualiza inmediatamente el indicador del recorrido, el paradero de las dos lectoras y la posición del bus en el mapa.

#### Scenario: Avance desde la interfaz
- **GIVEN** un turno activo en el paradero 7
- **WHEN** el chofer pulsa **"Avanzar al Siguiente Paradero"**
- **THEN** el `paso_actual` pasa a 8 y el indicador resalta el paradero 8

#### Scenario: Avance tras reconexión
- **GIVEN** un panel reconectado al canal WebSocket
- **WHEN** llega un evento `paradero_actualizado`
- **THEN** el indicador refleja el paradero y la modalidad del evento

#### Scenario: Mapa sincronizado con el avance
- **GIVEN** el mapa visible en el panel
- **WHEN** llega un evento `paradero_actualizado` o el chofer pulsa el botón de avance
- **THEN** el marcador del bus se sitúa en el nuevo paradero con su sentido `IDA`/`VUELTA`

### Requirement: Tabla de pasajeros a bordo

El panel SHALL mostrar en vivo una tabla de los viajes `EN_CURSO` del turno activo con DNI, nombre del pasajero, paradero de subida y `paso_subida`, y SHALL reflejar de inmediato los eventos `subida_registrada`, `bajada_registrada`, `turno_iniciado`, `paradero_actualizado` y `turno_finalizado` recibidos por `/ws/bus`, sin esperar al siguiente paradero ni recargar la página.

#### Scenario: Pasajero subido en la puerta delantera
- **GIVEN** un viaje `EN_CURSO` con `paso_subida` 4
- **WHEN** se consulta o actualiza el panel
- **THEN** la tabla muestra el DNI, el nombre y el paradero correspondiente al paso 4

#### Scenario: Subida difundida por el canal
- **GIVEN** el panel abierto mientras se registra una subida en la puerta delantera
- **WHEN** llega `subida_registrada` con el DNI y el paso de subida
- **THEN** la fila aparece en la tabla sin recarga y sin esperar un avance de paradero

#### Scenario: Pasajero bajado en la puerta trasera
- **WHEN** llega un evento `bajada_registrada` para un DNI a bordo
- **THEN** ese DNI deja de aparecer en la tabla sin recargar la página

#### Scenario: Cierre de turno
- **WHEN** llega un evento `turno_finalizado`
- **THEN** la tabla queda vacía y el panel deja de ofrecer el avance de paradero

## ADDED Requirements

### Requirement: Reacción del panel a todos los eventos del turno

El panel SHALL procesar cada evento recibido por `/ws/bus` —`turno_iniciado`, `paradero_actualizado`, `subida_registrada`, `bajada_registrada` y `turno_finalizado`— actualizando estado, listado a bordo y mapa en el mismo ciclo de entrega del mensaje.

#### Scenario: Evento recibido en segundo plano
- **GIVEN** un panel con el turno activo y el socket conectado
- **WHEN** llega cualquiera de los cinco eventos
- **THEN** la interfaz refleja el nuevo estado sin intervención del operador

#### Scenario: Varios eventos consecutivos
- **WHEN** llegan una subida y una bajada seguidas
- **THEN** el contador y las filas reflejan ambas operaciones en orden sin recargar
