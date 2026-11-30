# mapa-ruta-interactivo Specification

## Purpose

Define la representación geográfica interactiva de la ruta de la Av. Universitaria para que el chofer y los operadores puedan ver el recorrido completo y la posición del bus en relación con los 32 paraderos.

## Requirements

### Requirement: Trazado de la ruta completa

La vista `/control-turno` SHALL mostrar un mapa interactivo con el trazado continuo que une los 32 paraderos en orden, desde Av. La Paz / Costanera hasta Av. Manuel Prado / Km 22, usando las coordenadas del catálogo.

#### Scenario: Apertura del panel con turno activo
- **GIVEN** un turno activo y las 32 coordenadas disponibles
- **WHEN** se abre `/control-turno`
- **THEN** el mapa muestra una línea que recorre los 32 paraderos en orden y permite desplazarse y ampliar la vista

#### Scenario: Extremos de la ruta
- **WHEN** se inspeccionan los extremos del trazado
- **THEN** el extremo sur coincide con `[-12.0846, -77.0928]` y el extremo norte con `[-11.8689, -77.0324]`

### Requirement: Marcadores de los 32 paraderos

El mapa SHALL mostrar un marcador por cada paradero y SHALL exponer en tooltip o popup su número de orden, nombre y distrito.

#### Scenario: Consulta de un paradero intermedio
- **WHEN** el operador selecciona el marcador del paradero 6
- **THEN** la etiqueta muestra «6», «Av. Venezuela / UNMSM» y «Cercado - Ciudad Universitaria»

#### Scenario: Cobertura completa
- **WHEN** se cuentan los marcadores del mapa
- **THEN** hay exactamente 32, uno por cada paradero del catálogo, sin duplicados

### Requirement: Posición del bus en vivo

El mapa SHALL mantener un marcador destacado del bus sobre el paradero actual del turno y SHALL desplazarlo cada vez que el turno avanza o que llega un evento `paradero_actualizado`.

#### Scenario: Avance desde el panel
- **GIVEN** un turno activo en el paradero 7
- **WHEN** el chofer pulsa «Avanzar al Siguiente Paradero»
- **THEN** el marcador del bus aparece sobre el paradero 8 sin recargar la página

#### Scenario: Actualización recibida desde otra laptop
- **GIVEN** el panel abierto en otra laptop
- **WHEN** llega un evento `paradero_actualizado`
- **THEN** el marcador del bus se mueve al paradero indicado por el evento

### Requirement: Indicación del sentido del recorrido

El marcador del bus SHALL indicar el sentido vigente del turno como `IDA` hacia el norte o `VUELTA` hacia el sur, derivado del contador acumulativo del turno.

#### Scenario: Sentido IDA
- **GIVEN** un turno en el paradero 6 con modalidad IDA
- **WHEN** se muestra el marcador del bus
- **THEN** la etiqueta indica `IDA`

#### Scenario: Sentido VUELTA tras el giro
- **GIVEN** un turno que avanza del paso 32 al 33
- **WHEN** se actualiza el mapa
- **THEN** el marcador está sobre el paradero 31 y la etiqueta indica `VUELTA`
