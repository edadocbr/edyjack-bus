# Spec Delta

## MODIFIED Requirements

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
