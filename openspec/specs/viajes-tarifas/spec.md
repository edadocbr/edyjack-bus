# viajes-tarifas Specification

## Purpose

Gestiona el ciclo de vida del viaje del pasajero dentro del bus, desde la subida por la puerta delantera hasta la bajada por la puerta trasera, aplicando la tarifa escalonada por tramos y la penalidad de cierre de turno.

## Requirements

### Requirement: Subida por puerta delantera

El sistema SHALL registrar la subida de un pasajero por la puerta delantera únicamente si su DNI está registrado, no posee viaje EN_CURSO y su saldo es al menos S/ 3.00; la subida SHALL crear el viaje con el `paso_subida` del turno abierto sin cobrar ni retener monto alguno.

#### Scenario: Subida válida

- **GIVEN** un pasajero con DNI registrado, saldo S/ 10.00, sin viaje EN_CURSO y un turno ABIERTO en `paso_actual` 5
- **WHEN** se registra su subida por la puerta delantera
- **THEN** se crea un viaje EN_CURSO con `paso_subida` 5 y el saldo permanece en S/ 10.00

#### Scenario: Subida con saldo mínimo

- **GIVEN** un pasajero con saldo exacto de S/ 3.00 y sin viaje EN_CURSO
- **WHEN** se registra su subida
- **THEN** la subida es aceptada y el saldo sigue siendo S/ 3.00

#### Scenario: Subida con DNI no registrado

- **WHEN** se intenta registrar la subida de un DNI inexistente
- **THEN** la subida es rechazada y no se crea ningún viaje

#### Scenario: Subida con viaje EN_CURSO previo

- **GIVEN** un pasajero con un viaje EN_CURSO activo
- **WHEN** se intenta registrar otra subida
- **THEN** la subida es rechazada y el viaje existente no se modifica

#### Scenario: Subida con saldo insuficiente

- **GIVEN** un pasajero con saldo S/ 2.99 y sin viaje EN_CURSO
- **WHEN** se intenta registrar su subida
- **THEN** la subida es rechazada y no se crea ningún viaje

#### Scenario: Subida sin turno ABIERTO

- **WHEN** se intenta registrar una subida mientras no existe un turno ABIERTO
- **THEN** la subida es rechazada

### Requirement: Cálculo de tramos del viaje

El sistema SHALL calcular los tramos del viaje como `paso_bajada - paso_subida` usando el contador acumulativo del turno, garantizando un resultado nunca negativo aunque el viaje abarque el giro en un terminal.

#### Scenario: Tramos en un mismo tramo de ida

- **GIVEN** un viaje con `paso_subida` 5
- **WHEN** la bajada ocurre en `paso_bajada` 11
- **THEN** los tramos calculados son 6

#### Scenario: Tramos después de girar en el terminal norte

- **GIVEN** un viaje con `paso_subida` 30 en IDA
- **WHEN** la bajada ocurre en `paso_bajada` 35, ya en VUELTA
- **THEN** los tramos calculados son 5 y no un valor negativo

#### Scenario: Tramos en el giro del extremo sur

- **GIVEN** un viaje con `paso_subida` 63
- **WHEN** la bajada ocurre en `paso_bajada` 64
- **THEN** los tramos calculados son 1

### Requirement: Tarifa escalonada por tramos

El sistema SHALL aplicar la tarifa escalonada de S/ 1.00 para 1 a 6 tramos, S/ 1.50 para 7 a 12, S/ 2.00 para 13 a 18, S/ 2.50 para 19 a 24 y S/ 3.00 para 25 o más tramos.

#### Scenario: Tramo mínimo

- **WHEN** un viaje tiene 1 tramo
- **THEN** la tarifa es S/ 1.00

#### Scenario: Límite superior del primer tramo

- **WHEN** un viaje tiene 6 tramos
- **THEN** la tarifa es S/ 1.00

#### Scenario: Inicio del segundo tramo

- **WHEN** un viaje tiene 7 tramos
- **THEN** la tarifa es S/ 1.50

#### Scenario: Límite superior del segundo tramo

- **WHEN** un viaje tiene 12 tramos
- **THEN** la tarifa es S/ 1.50

#### Scenario: Inicio del tercer tramo

- **WHEN** un viaje tiene 13 tramos
- **THEN** la tarifa es S/ 2.00

#### Scenario: Límite superior del tercer tramo

- **WHEN** un viaje tiene 18 tramos
- **THEN** la tarifa es S/ 2.00

#### Scenario: Inicio del cuarto tramo

- **WHEN** un viaje tiene 19 tramos
- **THEN** la tarifa es S/ 2.50

#### Scenario: Límite superior del cuarto tramo

- **WHEN** un viaje tiene 24 tramos
- **THEN** la tarifa es S/ 2.50

#### Scenario: Tramo máximo

- **WHEN** un viaje tiene 25 tramos
- **THEN** la tarifa es S/ 3.00

#### Scenario: Tramos por encima del máximo

- **WHEN** un viaje tiene 40 tramos
- **THEN** la tarifa es S/ 3.00

#### Scenario: Bajada sin avance de paso

- **WHEN** un viaje tiene 0 tramos porque `paso_bajada` iguala `paso_subida`
- **THEN** la tarifa es S/ 0.00 y el viaje se cierra sin descuento

### Requirement: Bajada por puerta trasera

El sistema SHALL cerrar el viaje EN_CURSO del pasajero al registrar la bajada por la puerta trasera, calculando tramos y tarifa, descontando la tarifa de su saldo y registrando el viaje como CERRADO con `paso_bajada`, tramos y monto cobrado.

#### Scenario: Bajada con cobro

- **GIVEN** un pasajero con saldo S/ 10.00 y un viaje EN_CURSO con `paso_subida` 5
- **WHEN** registra su bajada en `paso_bajada` 11
- **THEN** el viaje queda CERRADO con 6 tramos y tarifa S/ 1.00, y el saldo pasa a ser S/ 9.00

#### Scenario: Bajada sin viaje EN_CURSO

- **WHEN** se intenta registrar una bajada para un pasajero sin viaje EN_CURSO
- **THEN** la operación es rechazada

#### Scenario: Bajada con saldo insuficiente para la tarifa

- **GIVEN** un pasajero con saldo menor a la tarifa calculada
- **WHEN** se intenta registrar su bajada
- **THEN** la operación es rechazada, el viaje permanece EN_CURSO y el saldo no se modifica

### Requirement: Cierre de turno con penalidad

El sistema SHALL cerrar como CERRADO_PENALIDAD todos los viajes EN_CURSO del turno cuando se cierra el turno, descontando de cada saldo hasta S/ 3.00 sin permitir saldo negativo, registrando como monto del viaje el descuento efectivamente aplicado y garantizando que el cierre del turno no se rechace por saldo insuficiente.

#### Scenario: Cierre con viajes pendientes

- **GIVEN** un turno ABIERTO con dos viajes EN_CURSO de pasajeros con saldo S/ 10.00 cada uno
- **WHEN** se cierra el turno
- **THEN** ambos viajes quedan CERRADO_PENALIDAD con monto S/ 3.00 y cada saldo pasa a ser S/ 7.00

#### Scenario: Cierre sin viajes pendientes

- **GIVEN** un turno ABIERTO sin viajes EN_CURSO
- **WHEN** se cierra el turno
- **THEN** no se genera ninguna penalidad ni descuento

#### Scenario: Penalidad con saldo exacto

- **GIVEN** un pasajero con saldo S/ 3.00 y un viaje EN_CURSO
- **WHEN** se cierra el turno
- **THEN** el viaje queda CERRADO_PENALIDAD con monto S/ 3.00 y el saldo pasa a ser S/ 0.00

#### Scenario: Penalidad con saldo insuficiente

- **GIVEN** un pasajero con saldo S/ 1.00 y un viaje EN_CURSO
- **WHEN** se cierra el turno
- **THEN** el viaje queda CERRADO_PENALIDAD con monto S/ 1.00, el saldo pasa a ser S/ 0.00 y el turno queda cerrado

#### Scenario: Viajes ya cerrados no se penalizan

- **GIVEN** un turno ABIERTO con un viaje CERRADO y un viaje EN_CURSO
- **WHEN** se cierra el turno
- **THEN** solo el viaje EN_CURSO pasa a CERRADO_PENALIDAD y el viaje CERRADO conserva su estado y monto

### Requirement: Historial de viajes

El sistema SHALL conservar cada viaje con su DNI, turno, `paso_subida`, `paso_bajada` cuando exista, tramos, monto y estado final CERRADO o CERRADO_PENALIDAD.

#### Scenario: Consulta tras la bajada

- **GIVEN** un viaje finalizado por bajada
- **WHEN** se consulta su historial
- **THEN** se muestran DNI, pasos, tramos, tarifa y estado CERRADO

#### Scenario: Consulta tras penalidad

- **GIVEN** un viaje finalizado por cierre de turno
- **WHEN** se consulta su historial
- **THEN** se muestran DNI, `paso_subida`, monto S/ 3.00 y estado CERRADO_PENALIDAD
