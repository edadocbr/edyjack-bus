# dashboard-ml Specification

## Purpose

Define el comportamiento observable de `/dashboard`, la vista web que presenta la predicción de demanda, las alertas de evasión y el reentrenamiento en vivo del módulo inteligente.

## Requirements

### Requirement: Vista del dashboard

El sistema SHALL servir `GET /dashboard` como una página HTML que hereda la barra de navegación existente y carga Tailwind CSS y Chart.js desde CDN.

#### Scenario: Acceso al dashboard

- **WHEN** se abre `GET /dashboard` desde un navegador de la red local
- **THEN** se devuelve la página con la barra de navegación de `base.html`, incluido el enlace activo a `/dashboard`

#### Scenario: Carga sin artefactos previos

- **GIVEN** que no existen los modelos ni las métricas del módulo
- **WHEN** se abre `/dashboard` por primera vez
- **THEN** la página muestra datos generados y entrenados automáticamente, sin tablas vacías ni mensajes de error

### Requirement: Tarjetas de indicadores

El dashboard SHALL mostrar tarjetas KPI con `MAE`, `R²`, `total_registros_entrenamiento` y `alertas activas`, tomando los valores de la respuesta de predicciones.

#### Scenario: Indicadores tras cargar la página

- **WHEN** la página recibe la respuesta de `/api/ml/predicciones`
- **THEN** las cuatro tarjetas muestran los valores numéricos devueltos, con `alertas activas` igual a la suma de alertas de saturación y evasión

#### Scenario: Indicadores tras reentrenar

- **GIVEN** tarjetas con valores de un entrenamiento anterior
- **WHEN** termina un reentrenamiento correcto
- **THEN** las tarjetas se actualizan con las métricas nuevas sin recargar toda la página

### Requirement: Selector de hora y sentido y gráfica de demanda

El dashboard SHALL ofrecer un selector de hora y de sentido (`IDA`/`VUELTA`) y SHALL dibujar una gráfica interactiva con la demanda proyectada de los 32 paraderos de la Av. Universitaria.

#### Scenario: Cambio de filtros

- **WHEN** el operador cambia la hora o el sentido y confirma la selección
- **THEN** la página consulta `/api/ml/predicciones` con esos valores y redibuja la gráfica con las 32 demandas proyectadas

#### Scenario: Valores iniciales

- **WHEN** se carga el dashboard por primera vez
- **THEN** el selector muestra la hora actual y el sentido `IDA`, y la gráfica presenta 32 puntos numerados del 1 al 32

#### Scenario: Paraderos saturados en la gráfica

- **GIVEN** una consulta con alertas de saturación
- **WHEN** se dibuja la gráfica
- **THEN** los cinco paraderos alertados se distinguen visualmente del resto

### Requirement: Tabla de pasajeros en riesgo

El dashboard SHALL mostrar una tabla de los DNIs en `RIESGO_EVASION` con su tasa de evasión y su total de viajes, o un mensaje explícito de ausencia de alertas cuando la lista esté vacía.

#### Scenario: Lista con evasores

- **WHEN** la respuesta incluye DNIs en `RIESGO_EVASION`
- **THEN** la tabla muestra una fila por DNI con DNI, tasa de evasión y total de viajes, en el orden devuelto por el servicio

#### Scenario: Lista vacía

- **WHEN** la respuesta no incluye DNIs en riesgo
- **THEN** la tabla se sustituye por un mensaje que indica que no hay alertas de evasión activas

### Requirement: Botón de reentrenamiento en vivo

El dashboard SHALL incluir un botón con el texto exacto **"Reentrenar IA con Viajes Reales"** que envíe `POST /api/ml/reentrenar`, muestre el estado de la operación y refresque métricas, predicciones y alertas con la respuesta obtenida.

#### Scenario: Reentrenamiento desde la interfaz

- **GIVEN** viajes reales registrados en la base de datos
- **WHEN** el operador pulsa **"Reentrenar IA con Viajes Reales"**
- **THEN** se envía la solicitud, se muestra un estado de espera y, al finalizar, la página refleja las nuevas métricas y predicciones

#### Scenario: Fallo del reentrenamiento

- **WHEN** la solicitud de reentrenamiento termina con error
- **THEN** la página muestra un mensaje de error legible y conserva los datos de la última consulta correcta
