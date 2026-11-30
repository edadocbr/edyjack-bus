# api-turnos Specification

## Purpose

Expone por HTTP el ciclo de vida del turno del chofer, incluyendo sus datos operativos, la consulta del paradero actual y las acciones de avance y cierre manual.

## Requirements

### Requirement: Inicio de turno por API

El sistema SHALL iniciar un turno con chofer, placa de bus y hora de fin programada en formato `HH:MM` válido, siempre que no exista otro turno activo, devolviendo el turno creado con `paso_actual` 1.

#### Scenario: Inicio correcto

- **WHEN** se inicia un turno con chofer `Carlos Ruiz`, placa `ABC-123` y hora fin `20:00` sin que exista otro turno activo
- **THEN** se crea el turno en estado ACTIVO con `paso_actual` 1 y se devuelven sus datos operativos

#### Scenario: Turno activo ya existente

- **WHEN** se intenta iniciar un turno mientras otro permanece activo
- **THEN** la operación es rechazada y el turno existente no se modifica

#### Scenario: Hora de fin inválida

- **WHEN** se intenta iniciar un turno con hora de fin `25:00`
- **THEN** la operación es rechazada y no se crea el turno

#### Scenario: Datos operativos incompletos

- **WHEN** se intenta iniciar un turno sin chofer, sin placa o sin hora de fin
- **THEN** la operación es rechazada

### Requirement: Consulta del turno activo por API

El sistema SHALL devolver para el turno activo su identificador, estado ACTIVO, chofer, placa, hora de fin programada, `paso_actual`, número, nombre y distrito del paradero actual, modalidad IDA o VUELTA y la lista de pasajeros a bordo con sus DNI y paso de subida.

#### Scenario: Consulta con pasajeros a bordo

- **GIVEN** un turno activo en `paso_actual` 5 con dos viajes EN_CURSO
- **WHEN** se consulta el turno activo
- **THEN** se devuelve el paradero 5 en modalidad IDA, la hora de fin programada y los dos DNI a bordo

#### Scenario: Consulta sin turno activo

- **WHEN** no existe ningún turno activo
- **THEN** la consulta es rechazada sin devolver un estado de turno

### Requirement: Avance de paradero por API

El sistema SHALL avanzar exactamente un paso del turno identificado por el `id` recibido, siempre que sea el turno activo, y SHALL devolver el nuevo estado con modalidad y paradero derivados del contador acumulativo.

#### Scenario: Avance en IDA

- **GIVEN** un turno activo con `paso_actual` 1
- **WHEN** se solicita avanzar ese turno
- **THEN** el `paso_actual` devuelto es 2, la modalidad es IDA y el paradero es el 2

#### Scenario: Giro en el extremo norte

- **GIVEN** un turno activo con `paso_actual` 32
- **WHEN** se solicita avanzar ese turno
- **THEN** el `paso_actual` devuelto es 33, la modalidad es VUELTA y el paradero es el 31

#### Scenario: Giro en el extremo sur

- **GIVEN** un turno activo con `paso_actual` 63
- **WHEN** se solicita avanzar ese turno
- **THEN** el `paso_actual` devuelto es 64, la modalidad es IDA y el paradero es el 2

#### Scenario: Identificador de turno incorrecto

- **WHEN** se solicita avanzar un `id` que no corresponde al turno activo
- **THEN** la operación es rechazada y ningún turno avanza

### Requirement: Finalización manual del turno por API

El sistema SHALL cerrar el turno activo identificado por el `id` recibido, registrar su hora de fin y devolver el resultado del cierre, incluida la cantidad de viajes penalizados.

#### Scenario: Finalización con viajes pendientes

- **GIVEN** un turno activo con dos viajes EN_CURSO
- **WHEN** se solicita finalizar ese turno
- **THEN** el turno queda finalizado y el resultado reporta dos viajes penalizados

#### Scenario: Finalización sin turno activo coincidente

- **WHEN** se solicita finalizar un `id` que no corresponde al turno activo
- **THEN** la operación es rechazada y ningún turno se cierra
