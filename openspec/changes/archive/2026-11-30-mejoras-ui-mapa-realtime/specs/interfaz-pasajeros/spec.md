# Spec Delta

## ADDED Requirements

### Requirement: Actualización en vivo de saldos e historial

Mientras `/pasajeros` está abierto, la vista SHALL reaccionar a `subida_registrada`, `bajada_registrada` y `turno_finalizado` recibidos por `/ws/bus`, actualizando el saldo del pasajero, el badge `EN_CURSO` y el historial de viajes sin exigir recarga ni acción del operador.

#### Scenario: Bajada registrada desde otra laptop
- **GIVEN** la vista `/pasajeros` abierta con un pasajero con viaje `EN_CURSO` y saldo S/ 10.00
- **WHEN** llega un evento `bajada_registrada` con tarifa S/ 2.00 y saldo S/ 8.00
- **THEN** la fila muestra S/ 8.00, pierde el badge `EN_CURSO` y el historial incluye el viaje completado

#### Scenario: Subida registrada desde otra laptop
- **GIVEN** la vista `/pasajeros` abierta
- **WHEN** llega un evento `subida_registrada`
- **THEN** el pasajero muestra el badge `EN_CURSO` y el historial refleja el viaje sin recargar

#### Scenario: Cierre del turno
- **WHEN** llega un evento `turno_finalizado` con viajes pendientes
- **THEN** los badges `EN_CURSO` desaparecen y el historial refleja las penalidades

#### Scenario: Filtro activo conservado
- **GIVEN** el operador ha seleccionado el filtro `COMPLETADO`
- **WHEN** llega un evento de subida o bajada
- **THEN** el historial se refresca manteniendo el filtro seleccionado

### Requirement: Consumo de eventos por el cliente web

El cliente de `/pasajeros` SHALL registrar sus receptores de eventos del canal al inicializarse, de modo que los eventos recibidos antes de cualquier interacción del operador provoquen la actualización de saldos e historial.

#### Scenario: Página abierta sin interacción
- **WHEN** se abre `/pasajeros` y otro operador registra una bajada
- **THEN** la vista se actualiza aunque nadie haya pulsado ningún botón
