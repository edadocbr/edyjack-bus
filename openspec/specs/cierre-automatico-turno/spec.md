# cierre-automatico-turno Specification

## Purpose

Garantiza que el turno se cierre solo y a tiempo cuando se alcanza su hora de fin programada, aplicando las mismas penalidades que el cierre manual y notificando el evento a los clientes conectados.

## Requirements

### Requirement: Verificación periódica de la hora de fin

El sistema SHALL verificar cada 15 segundos si existe un turno activo cuya hora de fin programada haya sido alcanzada o superada según la hora local de `America/Lima`.

#### Scenario: Verificación antes de la hora

- **GIVEN** un turno activo con hora de fin `20:00` y hora local `19:59`
- **WHEN** se ejecuta la verificación
- **THEN** el turno permanece activo

#### Scenario: Verificación a la hora exacta

- **GIVEN** un turno activo con hora de fin `20:00` y hora local `20:00`
- **WHEN** se ejecuta la verificación
- **THEN** el turno se cierra automáticamente

#### Scenario: Verificación después de la hora

- **GIVEN** un turno activo con hora de fin `20:00` y hora local `20:05`
- **WHEN** se ejecuta la verificación
- **THEN** el turno se cierra automáticamente

### Requirement: Horario de referencia de Lima

El sistema SHALL interpretar la hora de fin programada y la hora de verificación en `America/Lima`, con independencia de la zona horaria configurada en el equipo que ejecuta el servidor.

#### Scenario: Servidor en otra zona horaria

- **GIVEN** un servidor configurado en UTC y un turno con hora de fin programada `20:00` hora de Lima
- **WHEN** en Lima son las `20:01` y en UTC son las `01:01` del día siguiente
- **THEN** el turno se cierra automáticamente

### Requirement: Efectos del cierre automático

El sistema SHALL aplicar al cierre automático los mismos efectos que al cierre manual: finalizar el turno, marcar como CERRADO_PENALIDAD sus viajes EN_CURSO, descontar hasta S/ 3.00 por cada uno sin dejar saldo negativo y difundir `turno_finalizado`.

#### Scenario: Cierre con pasajeros a bordo

- **GIVEN** un turno activo vencido con dos viajes EN_CURSO
- **WHEN** se ejecuta la verificación
- **THEN** ambos viajes quedan CERRADO_PENALIDAD, se descuenta la penalidad de cada saldo y se difunde `turno_finalizado`

#### Scenario: Cierre sin turno activo

- **WHEN** se ejecuta la verificación sin que exista un turno activo
- **THEN** no se realiza ningún cierre ni se difunde ningún evento

#### Scenario: Verificación repetida tras el cierre

- **GIVEN** un turno ya cerrado automáticamente
- **WHEN** se ejecuta la verificación nuevamente
- **THEN** no se aplica otra penalidad ni se difunde otro evento de finalización
