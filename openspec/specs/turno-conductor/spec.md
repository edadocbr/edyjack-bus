# turno-conductor Specification

## Purpose

Gestiona el ciclo de vida del turno del chofer y su contador acumulativo de pasos, garantizando que el avance entre paraderos en IDA y VUELTA nunca se reinicie ni retroceda durante el turno.

## Requirements

### Requirement: Apertura de turno

El sistema SHALL permitir abrir un turno en estado ABIERTO con chofer, placa de bus y hora de fin programada en formato `HH:MM`, contador `paso_actual` inicializado en 1, modalidad IDA, paradero actual 1 y fecha y hora de inicio registradas.

#### Scenario: Apertura correcta

- **WHEN** se abre un turno sin que exista otro turno ABIERTO
- **THEN** el turno queda ABIERTO con `paso_actual` 1, modalidad IDA, paradero 1, hora de inicio registrada y los datos de chofer, placa y hora de fin programada

#### Scenario: Turno ABIERTO ya existente

- **WHEN** se intenta abrir un turno mientras otro permanece ABIERTO
- **THEN** la operación es rechazada y el turno existente no se modifica

#### Scenario: Hora de fin programada inválida

- **WHEN** se intenta abrir un turno con una hora de fin que no corresponde a `HH:MM` válido
- **THEN** la apertura es rechazada y no se crea el turno

### Requirement: Avance acumulativo del contador

El sistema SHALL incrementar `paso_actual` en exactamente 1 por cada avance de paradero, sin reiniciarlo ni decrementarlo en ningún momento del turno, incluidos los giros en terminales y ciclos completos de ida y vuelta.

#### Scenario: Avance simple

- **GIVEN** un turno ABIERTO con `paso_actual` 1
- **WHEN** se registra un avance
- **THEN** `paso_actual` pasa a ser 2

#### Scenario: Avance en el terminal norte

- **GIVEN** un turno ABIERTO con `paso_actual` 32
- **WHEN** se registra un avance
- **THEN** `paso_actual` pasa a ser 33 y no se reinicia

#### Scenario: Múltiples ciclos

- **GIVEN** un turno ABIERTO con `paso_actual` 63
- **WHEN** se registran tres avances consecutivos
- **THEN** `paso_actual` toma los valores 64, 65 y 66 sin reiniciarse

### Requirement: Giro en terminales

El sistema SHALL cambiar la modalidad de IDA a VUELTA al alcanzar el paradero 32 y de VUELTA a IDA al alcanzar el paradero 1, conservando el valor acumulado de `paso_actual`.

#### Scenario: Giro en el extremo norte

- **GIVEN** un turno en modalidad IDA con `paso_actual` 32
- **WHEN** se registra el siguiente avance
- **THEN** la modalidad pasa a VUELTA con `paso_actual` 33

#### Scenario: Giro en el extremo sur

- **GIVEN** un turno en modalidad VUELTA con `paso_actual` 63
- **WHEN** se registra el siguiente avance
- **THEN** la modalidad pasa a IDA con `paso_actual` 64

### Requirement: Consulta del estado del turno

El sistema SHALL permitir consultar en todo momento el turno ABIERTO con su chofer, placa de bus, hora de fin programada, `paso_actual`, modalidad, paradero actual y hora de inicio.

#### Scenario: Consulta durante el turno

- **GIVEN** un turno ABIERTO con tres avances registrados
- **WHEN** se consulta el estado del turno
- **THEN** se devuelve `paso_actual` 4, modalidad IDA, paradero actual 4 y los datos operativos del turno

### Requirement: Cierre de turno

El sistema SHALL cerrar el turno ABIERTO, registrando su hora de fin y el estado CERRADO, e impedir nuevos avances sobre él, incluso cuando alguno de sus viajes EN_CURSO no pueda cubrir íntegramente la penalidad.

#### Scenario: Cierre correcto

- **GIVEN** un turno ABIERTO con viajes registrados
- **WHEN** se cierra el turno
- **THEN** el turno queda CERRADO con hora de fin y ya no acepta avances

#### Scenario: Cierre sin turno ABIERTO

- **WHEN** se intenta cerrar un turno cuando no existe ninguno ABIERTO
- **THEN** la operación es rechazada

#### Scenario: Cierre con penalidad parcialmente cubierta

- **GIVEN** un turno ABIERTO con un viaje EN_CURSO cuyo pasajero tiene saldo menor a S/ 3.00
- **WHEN** se cierra el turno
- **THEN** el turno queda CERRADO y el viaje se cierra con penalidad sin que el saldo baje de S/ 0.00
