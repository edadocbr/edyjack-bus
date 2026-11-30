# Spec Delta

## MODIFIED Requirements

### Requirement: Confirmación de subida

Tras una subida aceptada con cualquier respuesta HTTP exitosa —incluidos `200` y `201`—, la lectora delantera SHALL mostrar una tarjeta verde con el nombre del pasajero, el paradero de subida derivado del `paso_subida` devuelto y el saldo actual consultado para ese DNI. Los datos SHALL extraerse tanto de una respuesta plana como de una anidada, y todo saldo SHALL formatearse como `S/ XX.XX`.

#### Scenario: Subida correcta
- **GIVEN** un pasajero registrado con saldo suficiente y un turno activo
- **WHEN** se registra su subida por `/puerta-delantera`
- **THEN** aparece una tarjeta verde con su nombre, el paradero donde subió y su saldo actual con formato `S/ XX.XX`

#### Scenario: Saldo posterior a la subida
- **WHEN** se muestra la confirmación de subida
- **THEN** el saldo mostrado corresponde al saldo vigente del pasajero y no se ha descontado tarifa alguna

#### Scenario: Respuesta HTTP 201
- **GIVEN** una subida que la API confirma con HTTP 201
- **WHEN** el cliente procesa esa respuesta
- **THEN** se muestra la tarjeta verde y no aparece el error «No se pudo completar la operación»

#### Scenario: Respuesta con datos anidados
- **WHEN** la respuesta exitosa sitúa los campos del viaje dentro de un objeto anidado
- **THEN** la tarjeta verde muestra el mismo nombre, paradero y saldo que con una respuesta plana

### Requirement: Rechazo de subida

La lectora delantera SHALL mostrar en tarjeta roja el mensaje **exacto** del campo `detail` devuelto por FastAPI ante respuestas `400`, `404`, `409` o `422`, sin sustituirlo por un texto genérico ni mostrar un falso éxito.

#### Scenario: DNI no registrado
- **WHEN** se intenta subir un DNI que no está registrado
- **THEN** aparece en una tarjeta roja el `detail` exacto devuelto por la API para `pasajero_no_registrado`

#### Scenario: Saldo insuficiente
- **WHEN** se intenta subir con saldo menor a S/ 3.00
- **THEN** aparece en una tarjeta roja el `detail` exacto devuelto por la API para `saldo_insuficiente`

#### Scenario: Viaje en curso previo
- **WHEN** se intenta subir un DNI que ya tiene un viaje `EN_CURSO`
- **THEN** aparece en una tarjeta roja el `detail` exacto devuelto por la API para `viaje_en_curso`

#### Scenario: Turno inexistente
- **WHEN** se intenta subir sin que exista turno activo
- **THEN** aparece en una tarjeta roja el `detail` exacto devuelto por la API para `turno_no_activo`

#### Scenario: Error de validación
- **WHEN** FastAPI devuelve un `detail` con varios errores de validación
- **THEN** se muestra ese contenido sin reemplazarlo por un mensaje fijo

### Requirement: Resultado de bajada

Tras una bajada aceptada con cualquier respuesta HTTP exitosa, la lectora trasera SHALL mostrar en tarjeta verde el nombre del pasajero, el paradero y paso de subida frente al paradero y paso de bajada, los tramos calculados, la tarifa descontada leída del campo `monto` y el saldo restante consultado para ese DNI, con todos los montos en formato `S/ XX.XX`. La información SHALL aceptarse en respuesta plana o anidada.

#### Scenario: Bajada con varias paradas
- **GIVEN** un viaje `EN_CURSO` iniciado en el paso 5 y un turno en el paso 10
- **WHEN** se registra la bajada en `/puerta-trasera`
- **THEN** se muestran subida en paso 5, bajada en paso 10, 5 tramos, S/ 1.00 descontados y el saldo restante con formato `S/ XX.XX`

#### Scenario: Bajada en el extremo de la ruta
- **GIVEN** un viaje iniciado en el paso 1 y un turno en el paso 32
- **WHEN** se registra la bajada
- **THEN** se muestran 31 tramos y la tarifa máxima de S/ 3.00

#### Scenario: Datos anidados en la bajada
- **WHEN** la respuesta de bajada incluye los campos del viaje dentro de un objeto
- **THEN** la tarjeta verde muestra igualmente pasos, tramos, tarifa y saldo restante

### Requirement: Rechazo de bajada

La lectora trasera SHALL mostrar en tarjeta roja el mensaje **exacto** del campo `detail` devuelto por FastAPI para rechazos `400`, `404`, `409` o `422`, sin descuentos ni cambios de estado, y sin sustituir el mensaje por un texto genérico.

#### Scenario: Pasajero sin viaje en curso
- **WHEN** se registra una bajada para un DNI sin viaje `EN_CURSO`
- **THEN** aparece una alerta roja con el `detail` exacto de la API para `viaje_no_en_curso` y no se descuenta saldo

#### Scenario: Turno inexistente
- **WHEN** se registra una bajada sin turno activo
- **THEN** aparece una alerta roja con el `detail` exacto de la API para `turno_no_activo`

## ADDED Requirements

### Requirement: Contador de a bordo reactivo en la delantera

La vista `/puerta-delantera` SHALL actualizar la cantidad de pasajeros a bordo en cuanto recibe `subida_registrada` o `bajada_registrada` por `/ws/bus`, sin esperar al siguiente paradero ni recargar la página.

#### Scenario: Subida desde otra laptop
- **GIVEN** la delantera abierta con un turno activo
- **WHEN** llega un evento `subida_registrada`
- **THEN** el contador aumenta en uno de inmediato

#### Scenario: Bajada desde otra laptop
- **GIVEN** dos pasajeros a bordo
- **WHEN** llega un evento `bajada_registrada`
- **THEN** el contador baja a uno de inmediato
