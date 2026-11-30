# ml-inferencia Specification

## Purpose

Define los resultados observables del servicio inteligente: demanda proyectada por paradero, alertas de saturación, alertas de evasión y la actualización de los modelos con viajes reales.

## Requirements

### Requirement: Predicción de demanda por los 32 paraderos

El sistema SHALL devolver, para una hora y un sentido `IDA` o `VUELTA` dados, una predicción de demanda para cada uno de los 32 paraderos de la Av. Universitaria, identificados por número, nombre y distrito, con la hora y el sentido de la consulta.

#### Scenario: Consulta con hora y sentido explícitos

- **WHEN** se solicita la demanda para las 08:00 en sentido `IDA`
- **THEN** se devuelven exactamente 32 predicciones numeradas del 1 al 32, cada una con su demanda proyectada y el sentido `IDA`

#### Scenario: Consulta con parámetros omitidos

- **WHEN** se solicita la demanda sin indicar hora ni sentido
- **THEN** se usa la hora actual del servidor y el sentido `IDA`, y la respuesta indica ambos valores efectivamente empleados

#### Scenario: Sentido inválido

- **WHEN** se solicita una predicción con un sentido distinto de `IDA` o `VUELTA`
- **THEN** la operación es rechazada con un mensaje que identifica el sentido válido requerido

### Requirement: Alertas de saturación

El sistema SHALL marcar como saturados los cinco paraderos con mayor demanda proyectada en la consulta y SHALL exponerlos como una lista de alertas ordenada de mayor a menor demanda.

#### Scenario: Selección de los paraderos más demandados

- **GIVEN** una consulta de demanda para una hora y sentido cualquiera
- **WHEN** se calculan las predicciones de los 32 paraderos
- **THEN** la lista de alertas de saturación contiene exactamente los cinco paraderos con valores más altos, ordenados de mayor a menor demanda

#### Scenario: Coherencia con las predicciones

- **WHEN** se comparan las alertas con el listado completo de predicciones
- **THEN** cada alerta corresponde a un paradero presente en las predicciones y conserva el mismo valor de demanda proyectada

### Requirement: Listado de pasajeros en riesgo de evasión

El sistema SHALL listar los DNIs clasificados como `RIESGO_EVASION` junto con su tasa de evasión y su total de viajes, ordenados de mayor a menor tasa de evasión.

#### Scenario: Consulta de alertas de evasión

- **WHEN** se consultan las alertas de evasión del modelo entrenado
- **THEN** se devuelve una lista de DNIs en `RIESGO_EVASION`, cada uno con su tasa de evasión y su total de viajes

#### Scenario: Orden de la lista

- **GIVEN** varios DNIs clasificados como `RIESGO_EVASION`
- **WHEN** se inspecciona la lista devuelta
- **THEN** los DNIs están ordenados de mayor a menor tasa de evasión

#### Scenario: Sin evasores detectados

- **WHEN** el modelo no detecta ningún DNI en `RIESGO_EVASION`
- **THEN** se devuelve una lista vacía y el total de evasores en las métricas es cero

### Requirement: Reentrenamiento con viajes reales

El sistema SHALL reentrenar ambos modelos combinando el histórico sintético con los viajes reales cerrados de `data/buses.db` en estados internos `CERRADO` y `CERRADO_PENALIDAD`, adaptándose al esquema SQLite existente y sin modificar la base de datos.

#### Scenario: Reentrenamiento sin viajes reales

- **GIVEN** una base de datos sin viajes cerrados
- **WHEN** se solicita el reentrenamiento
- **THEN** los modelos se entrenan solo con el histórico sintético y las métricas reflejan ese conjunto de registros

#### Scenario: Reentrenamiento con viajes reales

- **GIVEN** viajes reales en estado `CERRADO` y `CERRADO_PENALIDAD` en `data/buses.db`
- **WHEN** se solicita el reentrenamiento
- **THEN** `total_registros_entrenamiento` es mayor que el número de registros del histórico sintético solo y los artefactos se sobrescriben con los modelos resultantes

#### Scenario: Correspondencia de paraderos y sentidos

- **GIVEN** un viaje real registrado con `paso_subida` y `paso_bajada` del contador acumulativo del turno
- **WHEN** se incorpora al conjunto de entrenamiento
- **THEN** su paradero y sentido se derivan de la secuencia canónica de 32 paraderos, sin crear paraderos nuevos ni sentidos fuera de `IDA` y `VUELTA`

#### Scenario: Estado visible equivalente

- **GIVEN** un viaje real cuyo estado interno es `CERRADO`
- **WHEN** se normaliza para el entrenamiento
- **THEN** se trata como viaje completado equivalente a `COMPLETADO` y se distingue de `CERRADO_PENALIDAD`

#### Scenario: Métricas tras reentrenar

- **WHEN** finaliza el reentrenamiento con viajes reales
- **THEN** se devuelven las nuevas métricas reales y `data/metricas_ml.json` queda actualizado con `mae`, `r2`, `total_registros_entrenamiento`, `total_evasores_detectados` y `fecha_entrenamiento`
