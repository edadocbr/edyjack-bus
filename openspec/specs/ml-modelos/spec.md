# ml-modelos Specification

## Purpose

Define el entrenamiento, la evaluación y la disponibilidad de los modelos de demanda y evasión del módulo inteligente, incluidos sus artefactos y métricas persistentes.

## Requirements

### Requirement: Modelo de predicción de demanda

El sistema SHALL entrenar un modelo de regresión de red neuronal multicapa con las variables `[paradero_orden, sentido_binario, hora, dia_semana]` y la demanda observada por paradero y franja horaria, y SHALL persistirlo en `data/modelo_demanda.joblib`.

#### Scenario: Entrenamiento con histórico disponible

- **WHEN** se ejecuta el entrenamiento con `data/historico_viajes.csv` disponible
- **THEN** se genera `data/modelo_demanda.joblib` y el modelo admite como entrada un paradero del 1 al 32, un sentido binario, una hora de 0 a 23 y un día de la semana de 0 a 6

#### Scenario: Salida de demanda

- **WHEN** se consulta el modelo entrenado para una combinación de paradero, sentido, hora y día
- **THEN** devuelve un valor numérico no negativo que estima la cantidad esperada de pasajeros

### Requirement: Evaluación real de la demanda

El sistema SHALL calcular `mae` y `r2` con datos de evaluación separados de los datos de entrenamiento y SHALL obtenerse de la ejecución real del modelo, sin valores fijos ni estimaciones manuales.

#### Scenario: Métricas calculadas

- **GIVEN** un histórico con al menos 5,000 registros
- **WHEN** termina el entrenamiento del modelo de demanda
- **THEN** los valores de `mae` y `r2` son números finitos derivados de la comparación entre predicciones y demanda real de la partición de evaluación

### Requirement: Modelo de detección de evasión anómala

El sistema SHALL entrenar un modelo de detección de anomalías de tipo bosque de aislamiento sobre el comportamiento agregado por DNI (`total_viajes`, `cantidad_evasiones`, `tasa_evasion`, `tramos_promedio`), SHALL persistirlo en `data/modelo_evasion.joblib` y SHALL producir para cada DNI la clasificación `NORMAL` o `RIESGO_EVASION`.

#### Scenario: Entrenamiento con perfiles de pasajeros

- **WHEN** se ejecuta el entrenamiento con el histórico disponible
- **THEN** se genera `data/modelo_evasion.joblib` a partir de las cuatro variables agregadas por DNI

#### Scenario: Clasificación de un DNI

- **WHEN** se evalúa el perfil agregado de un DNI con el modelo entrenado
- **THEN** la respuesta es `NORMAL` o `RIESGO_EVASION` y el perfil evaluado conserva su tasa de evasión y su total de viajes

#### Scenario: DNI con penalidades reiteradas

- **GIVEN** un DNI con penalidades repetidas y una tasa de evasión alta
- **WHEN** se clasifica su perfil
- **THEN** el modelo lo marca como `RIESGO_EVASION`

### Requirement: Persistencia de métricas de entrenamiento

El sistema SHALL escribir `data/metricas_ml.json` con las claves `mae`, `r2`, `total_registros_entrenamiento`, `total_evasores_detectados` y `fecha_entrenamiento`, obtenidas de la ejecución de entrenamiento más reciente.

#### Scenario: Archivo de métricas tras entrenar

- **WHEN** finaliza correctamente el entrenamiento de ambos modelos
- **THEN** `data/metricas_ml.json` existe, es JSON válido y contiene las cinco claves exigidas con valores coherentes con los modelos generados

#### Scenario: Actualización tras reentrenar

- **GIVEN** un archivo de métricas de una ejecución anterior
- **WHEN** se entrena de nuevo con más registros
- **THEN** `total_registros_entrenamiento` refleja la nueva cantidad de registros y `fecha_entrenamiento` corresponde a la ejecución más reciente

### Requirement: Disponibilidad automática de los artefactos

El sistema SHALL detectar la ausencia de `data/modelo_demanda.joblib`, `data/modelo_evasion.joblib` o `data/metricas_ml.json` al iniciar o al consultar el módulo, y SHALL generar el histórico y entrenar ambos modelos antes de entregar una respuesta.

#### Scenario: Arranque sin modelos

- **WHEN** se inicia la aplicación y no existen los tres artefactos del módulo
- **THEN** el sistema genera el histórico sintético, entrena los modelos, crea los artefactos y culmina el arranque sin errores

#### Scenario: Consulta con artefactos incompletos

- **GIVEN** que falta únicamente `data/metricas_ml.json`
- **WHEN** se consulta el dashboard o el endpoint de predicciones
- **THEN** el sistema completa el entrenamiento, recrea el archivo ausente y responde con datos en lugar de un estado vacío

#### Scenario: Artefactos ya presentes

- **GIVEN** los tres artefactos generados en una ejecución previa
- **WHEN** se consulta el módulo
- **THEN** se reutilizan los artefactos existentes sin repetir el entrenamiento
