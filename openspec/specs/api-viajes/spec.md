# api-viajes Specification

## Purpose

Expone por HTTP las lectoras de puerta delantera y trasera y la consulta del historial de viajes, manteniendo en el dominio las reglas de subida, bajada, tarifas y penalidades.

## Requirements

### Requirement: Subida por puerta delantera vía API

El sistema SHALL registrar la subida de un DNI recibido por la puerta delantera solo si existe un turno activo, el DNI está registrado, no tiene un viaje EN_CURSO en ningún turno y su saldo es al menos S/ 3.00; el viaje SHALL crearse en el `paso_actual` del turno sin descontar saldo al subir.

#### Scenario: Subida válida

- **GIVEN** un turno activo en `paso_actual` 5 y un pasajero con DNI registrado, saldo S/ 10.00 y sin viaje EN_CURSO
- **WHEN** se envía su DNI por la puerta delantera
- **THEN** se crea un viaje EN_CURSO con paso de subida 5 y el saldo sigue siendo S/ 10.00

#### Scenario: Subida con saldo insuficiente

- **GIVEN** un pasajero con saldo S/ 2.99
- **WHEN** se intenta su subida
- **THEN** la operación es rechazada, no se crea el viaje y el saldo no cambia

#### Scenario: Subida con viaje EN_CURSO previo

- **GIVEN** un pasajero con un viaje EN_CURSO en cualquier turno
- **WHEN** se intenta otra subida
- **THEN** la operación es rechazada y el viaje existente no se modifica

#### Scenario: Subida con DNI no registrado

- **WHEN** se intenta subir un DNI inexistente
- **THEN** la operación es rechazada y no se crea el viaje

#### Scenario: Subida sin turno activo

- **WHEN** se intenta una subida mientras no hay turno activo
- **THEN** la operación es rechazada

### Requirement: Bajada por puerta trasera vía API

El sistema SHALL cerrar el viaje EN_CURSO del DNI recibido en el turno activo, calcular los tramos como la diferencia entre el `paso_actual` del turno y el paso de subida, descontar la tarifa escalonada y devolver el viaje finalizado como COMPLETADO con tramos, monto y saldo resultante.

#### Scenario: Bajada con tarifa mínima

- **GIVEN** un viaje EN_CURSO con paso de subida 5 en un turno activo en `paso_actual` 11 y saldo S/ 10.00
- **WHEN** se envía el DNI por la puerta trasera
- **THEN** el viaje queda COMPLETADO con 6 tramos, se descuenta S/ 1.00 y el saldo es S/ 9.00

#### Scenario: Bajada con tarifa máxima

- **GIVEN** un viaje EN_CURSO con 25 o más tramos
- **WHEN** se registra su bajada
- **THEN** se descuenta S/ 3.00 y el viaje queda COMPLETADO

#### Scenario: Bajada sin viaje EN_CURSO

- **WHEN** se envía por la puerta trasera un DNI sin viaje EN_CURSO
- **THEN** la operación es rechazada y no se desconta saldo

#### Scenario: Bajada de viaje de otro turno

- **GIVEN** un viaje EN_CURSO perteneciente a un turno cerrado
- **WHEN** se intenta registrar su bajada durante un turno activo distinto
- **THEN** la operación es rechazada

#### Scenario: Bajada con saldo insuficiente para la tarifa

- **GIVEN** un pasajero con saldo menor a la tarifa calculada
- **WHEN** se intenta registrar su bajada
- **THEN** la operación es rechazada, el viaje permanece EN_CURSO y el saldo no cambia

### Requirement: Consulta del historial de viajes por API

El sistema SHALL devolver los viajes registrados con sus DNI, turno, pasos, tramos, monto, estado y fechas, aplicando de forma opcional y combinable los filtros `turno_id`, `dni` y `estado`.

#### Scenario: Consulta sin filtros

- **WHEN** se consulta el historial sin filtros
- **THEN** se devuelven todos los viajes registrados

#### Scenario: Filtro por turno

- **WHEN** se consulta el historial con `turno_id` 3
- **THEN** se devuelven únicamente los viajes de ese turno

#### Scenario: Filtro por estado COMPLETADO

- **WHEN** se consulta el historial con estado `COMPLETADO`
- **THEN** se devuelven los viajes cerrados por bajada, con independencia del nombre interno del estado

#### Scenario: Filtros combinados sin resultados

- **WHEN** se consulta con una combinación de filtros que no coincide con ningún viaje
- **THEN** se devuelve una lista vacía

### Requirement: Respuestas de error de las lectoras

El sistema SHALL rechazar las operaciones inválidas de subida y bajada con un mensaje que identifique la regla incumplida y SHALL dejar sin cambios el saldo y el estado de los viajes cuando la operación es rechazada.

#### Scenario: Rechazo por saldo insuficiente

- **GIVEN** un pasajero con saldo S/ 2.99
- **WHEN** se intenta su subida
- **THEN** la respuesta identifica el saldo insuficiente como motivo y no se modifica ningún registro

#### Scenario: Rechazo por viaje en curso

- **GIVEN** un pasajero con viaje EN_CURSO previo
- **WHEN** se intenta una nueva subida
- **THEN** la respuesta identifica el viaje en curso como motivo y el viaje existente permanece EN_CURSO
