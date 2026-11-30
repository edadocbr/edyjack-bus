# pasajeros-saldo Specification

## Purpose

Registra a los pasajeros identificados por DNI y administra el saldo disponible para el recaudo, incluyendo recargas auditables que alimentan cada viaje.

## Requirements

### Requirement: Registro de pasajero por DNI

El sistema SHALL registrar pasajeros identificados por un DNI de exactamente 8 dígitos, único en todo el sistema, rechazando cualquier identificador inválido o duplicado.

#### Scenario: Registro válido

- **WHEN** se registra un pasajero con DNI de 8 dígitos no existente
- **THEN** el pasajero queda registrado con ese DNI

#### Scenario: DNI con longitud incorrecta

- **WHEN** se intenta registrar un pasajero con un DNI de 7 o 9 dígitos
- **THEN** el registro es rechazado

#### Scenario: DNI con caracteres no numéricos

- **WHEN** se intenta registrar un pasajero con un DNI que contiene letras u otros caracteres
- **THEN** el registro es rechazado

#### Scenario: DNI duplicado

- **WHEN** se intenta registrar un pasajero con un DNI ya registrado
- **THEN** el registro es rechazado y el pasajero existente no se modifica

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

### Requirement: Nombres del pasajero

El sistema SHALL asociar a cada pasajero un campo de nombres obligatorio, no vacío, que SHALL conservarse junto a su DNI y saldo en todas las consultas.

#### Scenario: Registro con nombres

- **WHEN** se registra un pasajero con DNI `12345678` y nombres `Ana Peña`
- **THEN** el pasajero queda registrado con esos nombres y se muestran al consultarlo

#### Scenario: Registro sin nombres

- **WHEN** se intenta registrar un pasajero sin nombres o con un valor vacío
- **THEN** el registro es rechazado

### Requirement: Recarga de saldo

El sistema SHALL permitir recargar el saldo de un pasajero registrado mediante un monto positivo, incrementando el saldo y conservando un registro con monto, fecha y hora de la recarga.

#### Scenario: Recarga correcta

- **GIVEN** un pasajero con saldo S/ 0.00
- **WHEN** se registra una recarga de S/ 10.00
- **THEN** el saldo pasa a ser S/ 10.00 y queda registrada la recarga con su fecha y hora

#### Scenario: Recargas acumulativas

- **GIVEN** un pasajero con saldo S/ 10.00
- **WHEN** se registra una recarga de S/ 5.50
- **THEN** el saldo pasa a ser S/ 15.50

#### Scenario: Monto de recarga inválido

- **WHEN** se intenta registrar una recarga con monto menor o igual a cero
- **THEN** la recarga es rechazada y el saldo no se modifica

#### Scenario: Recarga a pasajero no registrado

- **WHEN** se intenta recargar saldo a un DNI no registrado
- **THEN** la operación es rechazada

### Requirement: Saldo no negativo

El sistema SHALL impedir que el saldo de un pasajero sea menor a S/ 0.00 después de cualquier descuento.

#### Scenario: Descuento mayor al saldo

- **GIVEN** un pasajero con saldo S/ 1.00
- **WHEN** se intenta descontar S/ 3.00
- **THEN** la operación es rechazada y el saldo permanece en S/ 1.00
