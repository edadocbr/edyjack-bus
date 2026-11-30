# Spec Delta

## Purpose

Define el comportamiento observable de las lectoras de subida y bajada: captura rápida de DNI, estado del viaje en pantalla, confirmaciones legibles para el operador y sincronización inmediata con el avance del chofer.

## ADDED Requirements

### Requirement: Captura de DNI en las lectoras

Cada lectora SHALL mostrar un campo de texto para un DNI de 8 dígitos con foco automático permanente que envía la lectura al presionar `Enter`: la delantera a `POST /api/lectora/subida` y la trasera a `POST /api/lectora/bajada`.

#### Scenario: Lectura por teclado o lectora USB
- **WHEN** el operador escribe ocho dígitos y presiona `Enter` en `/puerta-delantera`
- **THEN** se envía la subida y el campo queda listo para la siguiente lectura

#### Scenario: DNI incompleto
- **WHEN** el operador presiona `Enter` con menos de ocho dígitos
- **THEN** no se envía la petición y el campo sigue enfocado

#### Scenario: Foco tras una operación
- **WHEN** termina una lectura en `/puerta-trasera`
- **THEN** el campo de DNI vuelve a estar enfocado y vacío

### Requirement: Estado del turno en la lectora delantera

La vista `/puerta-delantera` SHALL mostrar en tiempo real el chofer, la placa, la hora fin programada, el paradero actual con orden del 1 al 32, nombre y distrito, la modalidad `IDA`/`VUELTA`, el `paso_actual` y la cantidad de pasajeros a bordo del turno activo.

#### Scenario: Turno activo al abrir la página
- **GIVEN** un turno activo en el paradero 6 con dos pasajeros a bordo
- **WHEN** se abre la lectora delantera
- **THEN** se muestran chofer, placa, hora fin, paradero 6, modalidad IDA, paso 6 y dos pasajeros a bordo

#### Scenario: Broadcast de avance del chofer
- **WHEN** el chofer avanza de paradero desde `/control-turno`
- **THEN** la lectora delantera actualiza paradero, modalidad y `paso_actual` sin recargar

#### Scenario: Sin turno activo
- **WHEN** no hay turno activo
- **THEN** la lectora delantera indica que no hay turno activo y no muestra datos falsos de recorrido

### Requirement: Confirmación de subida

Tras una subida aceptada, la lectora delantera SHALL mostrar una tarjeta verde con el nombre del pasajero, el paradero de subida derivado del `paso_subida` y el saldo actual consultado para ese DNI.

#### Scenario: Subida correcta
- **GIVEN** un pasajero registrado con saldo suficiente y un turno activo
- **WHEN** se registra su subida por `/puerta-delantera`
- **THEN** aparece una tarjeta verde con su nombre, el paradero donde subió y su saldo actual

#### Scenario: Saldo posterior a la subida
- **WHEN** se muestra la confirmación de subida
- **THEN** el saldo mostrado corresponde al saldo vigente del pasajero y no se ha descontado tarifa alguna

### Requirement: Rechazo de subida

La lectora delantera SHALL mostrar una tarjeta roja con el motivo exacto de cada rechazo: `DNI no registrado`, `Saldo insuficiente`, `Viaje EN_CURSO activo` o `No hay turno activo`, según el motivo devuelto por la API.

#### Scenario: DNI no registrado
- **WHEN** se intenta subir un DNI que no está registrado
- **THEN** aparece el texto `DNI no registrado` en una tarjeta roja

#### Scenario: Saldo insuficiente
- **WHEN** se intenta subir con saldo menor a S/ 3.00
- **THEN** aparece el texto `Saldo insuficiente` en una tarjeta roja

#### Scenario: Viaje en curso previo
- **WHEN** se intenta subir un DNI que ya tiene un viaje `EN_CURSO`
- **THEN** aparece el texto `Viaje EN_CURSO activo` en una tarjeta roja

#### Scenario: Turno inexistente
- **WHEN** se intenta subir sin que exista turno activo
- **THEN** aparece el texto `No hay turno activo` en una tarjeta roja

### Requirement: Limpieza automática del feedback

Después de mostrar una confirmación o un rechazo en cualquiera de las dos lectoras, la vista SHALL limpiar la tarjeta y reenfocar el campo de DNI a los 2,5 segundos.

#### Scenario: Feedback de subida expirado
- **GIVEN** una tarjeta de confirmación visible en `/puerta-delantera`
- **WHEN** transcurren 2,5 segundos
- **THEN** la tarjeta desaparece y el campo de DNI está enfocado

#### Scenario: Feedback de bajada expirado
- **GIVEN** una tarjeta de rechazo visible en `/puerta-trasera`
- **WHEN** transcurren 2,5 segundos
- **THEN** la tarjeta desaparece y el campo de DNI está enfocado

### Requirement: Sincronización de paradero en la lectora trasera

La vista `/puerta-trasera` SHALL actualizar paradero actual, modalidad `IDA`/`VUELTA` y `paso_actual` cada vez que el chofer avanza, usando el estado recibido por `/ws/bus`, sin recargar la página.

#### Scenario: Avance durante un viaje
- **GIVEN** la lectora trasera abierta en el paradero 4 del turno activo
- **WHEN** el chofer avanza hasta el paradero 5
- **THEN** la lectora trasera muestra paradero 5, su modalidad y el paso 5 sin recarga

### Requirement: Resultado de bajada

Tras una bajada aceptada, la lectora trasera SHALL mostrar el paradero y paso de subida frente al paradero y paso de bajada, los tramos calculados como `paso_bajada - paso_subida`, la tarifa descontada entre S/ 1.00 y S/ 3.00 y el saldo restante en una tarjeta verde.

#### Scenario: Bajada con varias paradas
- **GIVEN** un viaje `EN_CURSO` iniciado en el paso 5 y un turno en el paso 10
- **WHEN** se registra la bajada en `/puerta-trasera`
- **THEN** se muestran subida en paso 5, bajada en paso 10, 5 tramos, S/ 1.00 descontados y el saldo restante

#### Scenario: Bajada en el extremo de la ruta
- **GIVEN** un viaje iniciado en el paso 1 y un turno en el paso 32
- **WHEN** se registra la bajada
- **THEN** se muestran 31 tramos y la tarifa máxima de S/ 3.00

### Requirement: Rechazo de bajada

La lectora trasera SHALL mostrar una alerta roja cuando el DNI no tenga un viaje `EN_CURSO` en el turno activo o cuando no exista turno activo, indicando el motivo devuelto por la API.

#### Scenario: Pasajero sin viaje en curso
- **WHEN** se registra una bajada para un DNI sin viaje `EN_CURSO`
- **THEN** aparece una alerta roja con el motivo correspondiente y no se descuenta saldo
