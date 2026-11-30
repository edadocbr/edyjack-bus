# interfaz-pasajeros Specification

## Purpose

Define la vista web de gestión de tarjetas: alta de pasajeros, recargas rápidas, consulta de saldos con estado de viaje e historial filtrable para la demostración universitaria.

## Requirements

### Requirement: Registro de pasajeros desde la interfaz

La vista `/pasajeros` SHALL ofrecer un formulario con DNI de 8 dígitos, nombres y saldo inicial que envía `POST /api/pasajeros`, y tras un registro correcto SHALL incorporar al pasajero a la tabla con el saldo devuelto.

#### Scenario: Alta correcta
- **WHEN** se registra el DNI `12345678`, el nombre `Ana Peña` y un saldo inicial de S/ 10.00
- **THEN** el pasajero aparece en la tabla con saldo S/ 10.00

#### Scenario: DNI duplicado
- **WHEN** se intenta registrar un DNI ya existente
- **THEN** la interfaz muestra el error de duplicado y no modifica la fila existente

#### Scenario: Datos inválidos
- **WHEN** se envía un DNI con menos de ocho dígitos o un saldo inicial negativo
- **THEN** la interfaz muestra el error correspondiente y no agrega al pasajero

### Requirement: Recarga rápida desde la interfaz

La vista `/pasajeros` SHALL ofrecer un modal o formulario rápido de recarga que envía `POST /api/pasajeros/{dni}/recargar` con un monto positivo y actualiza el saldo mostrado para ese DNI.

#### Scenario: Recarga correcta
- **GIVEN** un pasajero con saldo S/ 10.00
- **WHEN** se recarga S/ 5.50 desde el modal
- **THEN** su fila muestra saldo S/ 15.50

#### Scenario: Monto no positivo
- **WHEN** se intenta recargar S/ 0.00
- **THEN** la interfaz muestra el error y el saldo permanece sin cambios

#### Scenario: Recarga a DNI inexistente
- **WHEN** se intenta recargar un DNI que no está registrado
- **THEN** la interfaz muestra el error devuelto por la API

### Requirement: Tabla de pasajeros registrados

La vista `/pasajeros` SHALL listar los pasajeros registrados con su DNI, nombres y saldo actual, junto con un badge que indique si tienen un viaje `EN_CURSO`.

#### Scenario: Pasajero con viaje en curso
- **GIVEN** un pasajero con un viaje `EN_CURSO`
- **WHEN** se abre la vista de pasajeros
- **THEN** su fila muestra el badge `EN_CURSO`

#### Scenario: Pasajero sin viaje en curso
- **GIVEN** un pasajero sin viajes `EN_CURSO`
- **WHEN** se abre la vista de pasajeros
- **THEN** su fila no muestra el badge `EN_CURSO`

#### Scenario: Lista vacía
- **WHEN** no hay pasajeros registrados
- **THEN** la tabla muestra un estado vacío comprensible

### Requirement: Historial de viajes filtrable

La vista `/pasajeros` SHALL mostrar viajes recientes obtenidos de `GET /api/viajes` con un filtro por estado `TODOS`, `EN_CURSO`, `COMPLETADO` o `CERRADO_PENALIDAD`, aplicando el valor por defecto `TODOS` al abrir la página.

#### Scenario: Filtro por defecto
- **WHEN** se abre la vista sin seleccionar un filtro
- **THEN** se muestran viajes de todos los estados

#### Scenario: Filtro de penalizados
- **WHEN** el operador selecciona `CERRADO_PENALIDAD`
- **THEN** solo se muestran viajes cerrados por penalidad al finalizar un turno

#### Scenario: Filtro de viajes completados
- **WHEN** el operador selecciona `COMPLETADO`
- **THEN** solo se muestran viajes cerrados normalmente tras una bajada

#### Scenario: Sin resultados para el filtro
- **WHEN** no hay viajes con el estado seleccionado
- **THEN** la tabla de historial muestra un estado vacío sin eliminar los filtros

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
