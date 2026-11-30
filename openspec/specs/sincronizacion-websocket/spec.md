# sincronizacion-websocket Specification

## Purpose

Mantiene sincronizadas en tiempo real las dos laptops de la demostración mediante un canal WebSocket que entrega el estado inicial y difunde cada cambio del turno, incluidos los rechazos de las lectoras.

## Requirements

### Requirement: Estado inicial al conectar

El sistema SHALL enviar inmediatamente a cada cliente que se conecta al canal `/ws/bus` un mensaje con el estado completo del turno activo, o un estado vacío cuando no haya turno activo, antes de cualquier otro evento.

#### Scenario: Conexión durante un turno activo

- **GIVEN** un turno activo en `paso_actual` 7 con un pasajero a bordo
- **WHEN** un cliente se conecta al canal
- **THEN** recibe como primer mensaje el estado del turno con paradero, modalidad, hora de fin y el DNI a bordo

#### Scenario: Conexión sin turno activo

- **WHEN** un cliente se conecta mientras no hay turno activo
- **THEN** recibe como primer mensaje un estado vacío

### Requirement: Formato de los mensajes del canal

El sistema SHALL enviar todos los mensajes del canal como objetos JSON con un campo `tipo` que identifica el evento y un campo `datos` con la información correspondiente.

#### Scenario: Evento con datos

- **WHEN** ocurre un avance de paradero
- **THEN** el cliente recibe un objeto JSON cuyo `tipo` es `paradero_actualizado` y cuyo `datos` contiene el nuevo estado del turno

### Requirement: Eventos del ciclo del turno

El sistema SHALL difundir `turno_iniciado` cuando se inicia un turno y `turno_finalizado` cuando se cierra por acción manual o automática, incluyendo en ambos casos el estado resultante del turno.

#### Scenario: Evento de inicio

- **WHEN** se inicia un turno
- **THEN** se difunde `turno_iniciado` con chofer, placa, hora de fin y paradero inicial

#### Scenario: Evento de cierre manual

- **WHEN** se finaliza manualmente el turno activo
- **THEN** se difunde `turno_finalizado` con el estado final del turno

#### Scenario: Evento de cierre automático

- **WHEN** se cierra el turno automáticamente por haber alcanzado su hora de fin
- **THEN** se difunde `turno_finalizado` con el estado final del turno

### Requirement: Evento de avance de paradero

El sistema SHALL difundir `paradero_actualizado` tras cada avance, con el `paso_actual`, la modalidad y el paradero resultantes.

#### Scenario: Avance difundido

- **WHEN** el turno avanza del paradero 32 al 33
- **THEN** se difunde `paradero_actualizado` con modalidad VUELTA y paradero 31

### Requirement: Eventos de las lectoras

El sistema SHALL difundir `subida_registrada` y `bajada_registrada` cuando las operaciones de puerta delantera y trasera se completan, y `subida_rechazada` y `bajada_rechazada` cuando son rechazadas, indicando en el rechazo el motivo de la regla incumplida.

#### Scenario: Subida difundida

- **WHEN** se registra una subida válida
- **THEN** se difunde `subida_registrada` con el DNI, el turno y el paso de subida

#### Scenario: Subida rechazada difundida

- **WHEN** se rechaza una subida por saldo insuficiente
- **THEN** se difunde `subida_rechazada` con el DNI y el motivo `saldo_insuficiente`

#### Scenario: Bajada difundida

- **WHEN** se registra una bajada válida
- **THEN** se difunde `bajada_registrada` con el DNI, los tramos, la tarifa y el saldo resultante

#### Scenario: Bajada rechazada difundida

- **WHEN** se rechaza una bajada por no existir viaje EN_CURSO
- **THEN** se difunde `bajada_rechazada` con el DNI y el motivo `viaje_no_en_curso`

### Requirement: Entrega a todos los clientes conectados

El sistema SHALL entregar cada evento a todas las conexiones activas del canal y SHALL retirar las conexiones desconectadas sin interrumpir la entrega a las demás.

#### Scenario: Difusión a dos laptops

- **GIVEN** dos clientes conectados al canal
- **WHEN** se registra una subida
- **THEN** ambos clientes reciben el evento `subida_registrada`

#### Scenario: Cliente desconectado

- **GIVEN** un cliente desconectado y otro activo
- **WHEN** ocurre un evento
- **THEN** el cliente activo recibe el evento y el desconectado deja de ser considerado para entregas futuras
