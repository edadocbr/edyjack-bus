# Spec Delta

## Purpose

Define la vista web de gestión de tarjetas: alta de pasajeros, recargas rápidas, consulta de saldos con estado de viaje e historial filtrable para la demostración universitaria.

## ADDED Requirements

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
