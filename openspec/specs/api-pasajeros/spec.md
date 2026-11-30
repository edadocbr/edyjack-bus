# api-pasajeros Specification

## Purpose

Expone la gestión de pasajeros por HTTP para registrarlos con identificación y saldo inicial, consultar su estado y recargar su saldo desde cualquier equipo de la red local.

## Requirements

### Requirement: Registro de pasajero por API

El sistema SHALL registrar un pasajero con un DNI de exactamente 8 dígitos, nombres obligatorios no vacíos y un saldo inicial mayor o igual a S/ 0.00, devolviendo el saldo con el que quedó registrado.

#### Scenario: Registro válido con saldo inicial

- **WHEN** se registra un pasajero con DNI `12345678`, nombres `Ana Peña` y saldo inicial S/ 10.00
- **THEN** queda registrado con ese DNI y esos nombres, su saldo es S/ 10.00 y la operación se confirma

#### Scenario: Registro sin saldo inicial explícito

- **WHEN** se registra un pasajero con DNI y nombres válidos pero sin saldo inicial
- **THEN** queda registrado con saldo S/ 0.00

#### Scenario: DNI inválido

- **WHEN** se intenta registrar un pasajero con un DNI que no tiene exactamente 8 dígitos numéricos
- **THEN** el registro es rechazado y no se crea el pasajero

#### Scenario: Nombres vacíos

- **WHEN** se intenta registrar un pasajero con nombres vacíos
- **THEN** el registro es rechazado

#### Scenario: Saldo inicial negativo

- **WHEN** se intenta registrar un pasajero con saldo inicial menor a S/ 0.00
- **THEN** el registro es rechazado y no se crea el pasajero

#### Scenario: DNI duplicado

- **WHEN** se intenta registrar un DNI ya existente
- **THEN** el registro es rechazado y los datos del pasajero existente no se modifican

### Requirement: Listado de pasajeros

El sistema SHALL devolver todos los pasajeros registrados con su DNI, nombres, saldo actual y un indicador de si tienen un viaje EN_CURSO en algún turno.

#### Scenario: Listado con pasajeros en viaje

- **GIVEN** dos pasajeros registrados, uno con viaje EN_CURSO y otro sin él
- **WHEN** se consulta el listado
- **THEN** se devuelven ambos con su saldo actual y el indicador de viaje EN_CURSO en verdadero solo para el primero

#### Scenario: Listado sin pasajeros

- **WHEN** no hay pasajeros registrados
- **THEN** se devuelve una lista vacía

### Requirement: Detalle de pasajero con historial reciente

El sistema SHALL devolver los datos de un pasajero por su DNI junto con los 10 viajes más recientes registrados a su nombre, ordenados del más reciente al más antiguo.

#### Scenario: Detalle con historial

- **GIVEN** un pasajero con 12 viajes registrados
- **WHEN** se consulta su detalle
- **THEN** se devuelven sus datos y como máximo los 10 viajes más recientes

#### Scenario: Detalle de DNI no registrado

- **WHEN** se consulta el detalle de un DNI inexistente
- **THEN** la consulta es rechazada sin devolver datos de pasajero

### Requirement: Recarga de saldo por API

El sistema SHALL incrementar el saldo de un pasajero registrado con un monto positivo y SHALL devolver el saldo resultante.

#### Scenario: Recarga correcta

- **GIVEN** un pasajero con saldo S/ 10.00
- **WHEN** se registra una recarga de S/ 5.50
- **THEN** el saldo devuelto es S/ 15.50

#### Scenario: Monto no positivo

- **WHEN** se intenta recargar con monto S/ 0.00 o menor
- **THEN** la recarga es rechazada y el saldo no se modifica

#### Scenario: Recarga a DNI inexistente

- **WHEN** se intenta recargar un DNI no registrado
- **THEN** la operación es rechazada
