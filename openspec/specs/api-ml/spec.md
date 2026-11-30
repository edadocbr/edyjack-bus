# api-ml Specification

## Purpose

Define el contrato HTTP para consultar las predicciones del módulo inteligente y solicitar su reentrenamiento en vivo.

## Requirements

### Requirement: Consulta de predicciones

El sistema SHALL responder a `GET /api/ml/predicciones` con las métricas del modelo, las predicciones de los 32 paraderos y la lista de alertas de evasión, aceptando los parámetros opcionales `hora` y `sentido`.

#### Scenario: Consulta sin parámetros

- **WHEN** se llama a `GET /api/ml/predicciones` sin parámetros
- **THEN** la respuesta es 200, incluye `metricas`, exactamente 32 `predicciones`, `alertas_saturacion` y `alertas_evasion`, e indica la hora y el sentido usados

#### Scenario: Consulta con hora y sentido

- **WHEN** se llama a `GET /api/ml/predicciones?hora=18&sentido=VUELTA`
- **THEN** las predicciones corresponden a las 18:00 en sentido `VUELTA` y la respuesta conserva el mismo orden de paraderos del 1 al 32

#### Scenario: Consulta con sentido inválido

- **WHEN** se llama al endpoint con `sentido=DIAGONAL`
- **THEN** la respuesta es 422 y el mensaje identifica `IDA` y `VUELTA` como únicos valores aceptados

#### Scenario: Consulta sin artefactos entrenados

- **GIVEN** que no existen los archivos de modelos o métricas
- **WHEN** se llama a `GET /api/ml/predicciones`
- **THEN** el sistema realiza la generación y el entrenamiento iniciales y devuelve métricas y predicciones reales, sin respuesta vacía ni error

### Requirement: Reentrenamiento en vivo

El sistema SHALL responder a `POST /api/ml/reentrenar` ejecutando el reentrenamiento con los viajes reales acumulados en `data/buses.db` y devolviendo las nuevas métricas resultantes.

#### Scenario: Reentrenamiento correcto

- **GIVEN** viajes cerrados registrados en la base de datos
- **WHEN** se envía `POST /api/ml/reentrenar`
- **THEN** la respuesta es 200 e incluye `mae`, `r2`, `total_registros_entrenamiento`, `total_evasores_detectados` y `fecha_entrenamiento` de la ejecución recién realizada

#### Scenario: Reentrenamiento sin viajes reales

- **GIVEN** una base de datos sin viajes cerrados
- **WHEN** se envía `POST /api/ml/reentrenar`
- **THEN** la respuesta es 200, las métricas se calculan únicamente con el histórico sintético y no se devuelve un error

#### Scenario: Endpoint idempotente en su interfaz

- **WHEN** se envía `POST /api/ml/reentrenar` dos veces seguidas
- **THEN** ambas respuestas son 200 y la segunda refleja la fecha de entrenamiento de su propia ejecución

### Requirement: Aislamiento de la API existente

Los endpoints nuevos SHALL registrarse sin cambiar las rutas, parámetros ni respuestas de los endpoints ya existentes de turnos, pasajeros, lectoras y viajes.

#### Scenario: Convivencia de routers

- **WHEN** se inspeccionan las rutas expuestas por la aplicación
- **THEN** están disponibles `/api/ml/predicciones` y `/api/ml/reentrenar` junto con `/api/turnos`, `/api/pasajeros`, `/api/lectora/subida`, `/api/lectora/bajada` y `/api/viajes`, sin cambios en estos últimos
