# interfaz-control-turno Specification

## Purpose

Define el panel del chofer usado en la Laptop 1 para abrir y cerrar el turno, seguir los 32 paraderos de la Av. Universitaria en ambos sentidos y ver a bordo y penalidades en vivo.

## Requirements

### Requirement: Inicio de turno desde el panel

Cuando no hay turno activo, `/control-turno` SHALL mostrar un formulario con chofer, placa de bus y hora de fin programada en formato `HH:MM` que envía `POST /api/turnos/iniciar`, y tras el éxito SHALL pasar a la vista de recorrido del turno.

#### Scenario: Inicio correcto desde la interfaz
- **WHEN** el chofer completa chofer, placa y hora `20:00` y envía el formulario
- **THEN** se crea el turno y el panel muestra el recorrido desde el paradero 1 en sentido IDA

#### Scenario: Hora con formato inválido
- **WHEN** el chofer intenta iniciar un turno con hora `25:00`
- **THEN** la interfaz muestra el error devuelto y no aparece un recorrido activo

#### Scenario: Turno ya iniciado
- **WHEN** se abre `/control-turno` mientras hay un turno activo
- **THEN** no se muestra el formulario de inicio y se muestra el estado del turno

### Requirement: Indicador de los 32 paraderos

Con un turno activo, el panel SHALL mostrar los 32 paraderos en orden, desde Av. La Paz / Costanera hasta Av. Manuel Prado / Km 22, resaltando solo el paradero actual y la modalidad `IDA` o `VUELTA` derivada del contador acumulativo.

#### Scenario: Inicio del recorrido
- **GIVEN** un turno en `paso_actual` 1
- **WHEN** se abre el panel
- **THEN** se resalta el paradero 1 con modalidad IDA

#### Scenario: Giro en el terminal norte
- **GIVEN** un turno que avanza del paso 32 al 33
- **WHEN** se actualiza el panel
- **THEN** se resalta el paradero 31 con modalidad VUELTA y el paso 33

#### Scenario: Regreso al sentido IDA
- **GIVEN** un turno que avanza del paso 63 al 64
- **WHEN** se actualiza el panel
- **THEN** se resalta el paradero 2 con modalidad IDA y el paso 64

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

### Requirement: Finalización manual con resumen de evasores

El panel SHALL ofrecer el botón **"Finalizar Turno Ahora"** que envía `POST /api/turnos/{id}/finalizar` y muestra un resumen con la cantidad de viajes penalizados y el monto total de penalidades a S/ 3.00 por evasor, o S/ 0.00 cuando no haya pendientes.

#### Scenario: Cierre con evasores
- **GIVEN** dos viajes `EN_CURSO` al momento del cierre
- **WHEN** el chofer pulsa **"Finalizar Turno Ahora"**
- **THEN** el resumen indica dos evasores penalizados y S/ 6.00 en total

#### Scenario: Cierre sin evasores
- **GIVEN** ningún viaje `EN_CURSO` al momento del cierre
- **WHEN** el chofer finaliza el turno
- **THEN** el resumen indica cero evasores y S/ 0.00 en total

#### Scenario: Cierre automático por hora programada
- **WHEN** el servidor cierra el turno al alcanzar la hora fin y el panel recibe `turno_finalizado`
- **THEN** el panel muestra el estado final y deja de ofrecer el avance de paradero

### Requirement: Reacción del panel a todos los eventos del turno

El panel SHALL procesar cada evento recibido por `/ws/bus` —`turno_iniciado`, `paradero_actualizado`, `subida_registrada`, `bajada_registrada` y `turno_finalizado`— actualizando estado, listado a bordo y mapa en el mismo ciclo de entrega del mensaje.

#### Scenario: Evento recibido en segundo plano
- **GIVEN** un panel con el turno activo y el socket conectado
- **WHEN** llega cualquiera de los cinco eventos
- **THEN** la interfaz refleja el nuevo estado sin intervención del operador

#### Scenario: Varios eventos consecutivos
- **WHEN** llegan una subida y una bajada seguidas
- **THEN** el contador y las filas reflejan ambas operaciones en orden sin recargar
