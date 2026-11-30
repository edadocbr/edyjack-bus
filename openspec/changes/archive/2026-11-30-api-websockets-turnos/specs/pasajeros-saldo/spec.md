# Spec Delta

## MODIFIED Requirements

### Requirement: Saldo inicial del pasajero

El sistema SHALL asignar saldo inicial de S/ 0.00 a todo pasajero recién registrado cuando no se indique uno, SHALL aceptar un saldo inicial explícito mayor o igual a S/ 0.00 y SHALL permitir consultar el saldo en cualquier momento.

#### Scenario: Consulta inicial

- **GIVEN** un pasajero recién registrado sin saldo inicial explícito
- **WHEN** se consulta su saldo
- **THEN** el saldo es S/ 0.00

#### Scenario: Registro con saldo inicial explícito

- **WHEN** se registra un pasajero con saldo inicial S/ 10.00
- **THEN** el saldo consultado es S/ 10.00 desde el momento del registro

#### Scenario: Saldo inicial negativo rechazado

- **WHEN** se intenta registrar un pasajero con saldo inicial menor a S/ 0.00
- **THEN** el registro es rechazado y no queda registrado

## ADDED Requirements

### Requirement: Nombres del pasajero

El sistema SHALL asociar a cada pasajero un campo de nombres obligatorio, no vacío, que SHALL conservarse junto a su DNI y saldo en todas las consultas.

#### Scenario: Registro con nombres

- **WHEN** se registra un pasajero con DNI `12345678` y nombres `Ana Peña`
- **THEN** el pasajero queda registrado con esos nombres y se muestran al consultarlo

#### Scenario: Registro sin nombres

- **WHEN** se intenta registrar un pasajero sin nombres o con un valor vacío
- **THEN** el registro es rechazado
