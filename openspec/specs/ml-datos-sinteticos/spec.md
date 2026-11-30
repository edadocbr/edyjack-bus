# ml-datos-sinteticos Specification

## Purpose

Define la generación reproducible del histórico simulado de viajes que alimenta el entrenamiento del módulo inteligente con patrones realistas de la Av. Universitaria.

## Requirements

### Requirement: Generación reproducible del histórico

El sistema SHALL generar `data/historico_viajes.csv` con exactamente 5,000 viajes simulados, empleando una semilla fija que permita reproducir el mismo archivo en ejecuciones sucesivas.

#### Scenario: Generación inicial

- **WHEN** se ejecuta la generación sin que exista el archivo de histórico
- **THEN** se crea `data/historico_viajes.csv` con 5,000 filas de viajes y una cabecera con fecha, hora, día de la semana, DNI, paradero, sentido, tramos, estado y monto

#### Scenario: Reproducibilidad

- **GIVEN** un histórico ya generado con la semilla del proyecto
- **WHEN** se ejecuta de nuevo la generación con la misma semilla
- **THEN** el contenido del CSV es idéntico al de la ejecución anterior

### Requirement: Cobertura de los 32 paraderos reales

Cada viaje simulado SHALL referirse a uno de los 32 paraderos canónicos de la Av. Universitaria, numerados del 1 al 32, y SHALL registrar el sentido `IDA` o `VUELTA` derivado del catálogo de la ruta.

#### Scenario: Paraderos válidos

- **WHEN** se inspeccionan todos los registros del histórico generado
- **THEN** todos los valores de paradero están entre 1 y 32 y no aparece ningún paradero fuera del catálogo

#### Scenario: Extremos de la ruta

- **WHEN** se filtran los viajes por paradero 1 y por paradero 32
- **THEN** ambos extremos aparecen en el histórico con sus nombres oficiales de la Av. La Paz / Costanera y Av. Manuel Prado / Km 22

#### Scenario: Ambos sentidos

- **WHEN** se agrupan los viajes por sentido
- **THEN** existen registros tanto en `IDA` como en `VUELTA`

### Requirement: Patrones horarios y de demanda de Lima

La generación SHALL distribuir los viajes en 30 días consecutivos con concentración de demanda en horas punta de mañana (07:00-09:00) desde los paraderos de Comas, Los Olivos y San Martín de Porres hacia UNMSM, PUCP y Av. La Marina, y en horas punta de tarde (18:00-20:00) en sentido inverso, con menor flujo los sábados y domingos.

#### Scenario: Hora punta de mañana

- **WHEN** se agregan los viajes de las 07:00 a las 09:00 del histórico
- **THEN** la demanda de los paraderos 3, 4 y 6 es mayor que la demanda de cada uno de esos paraderos en una franja de mediodía del mismo día

#### Scenario: Hora punta de tarde en sentido inverso

- **WHEN** se agregan los viajes de las 18:00 a las 20:00
- **THEN** el sentido `VUELTA` predomina sobre `IDA` y los paraderos del norte concentran más viajes que en la franja de mediodía

#### Scenario: Fin de semana

- **WHEN** se compara el número de viajes de un sábado o domingo con el de un día laborable cercano
- **THEN** el fin de semana registra menos viajes que el día laborable

### Requirement: Penalidades concentradas en perfiles de DNI

Aproximadamente el 6% de los viajes generados SHALL finalizar con estado `CERRADO_PENALIDAD`, y esas penalidades SHALL concentrarse en un subconjunto de DNIs en lugar de distribuirse de manera uniforme entre todos los pasajeros.

#### Scenario: Proporción de evasiones

- **WHEN** se calcula la proporción de viajes con estado `CERRADO_PENALIDAD` sobre el total
- **THEN** el valor se encuentra entre 5% y 7%

#### Scenario: Perfiles con penalidades

- **WHEN** se agrupan las penalidades por DNI y se ordenan los DNIs por cantidad de penalidades
- **THEN** el 20% de los DNIs con más penalidades concentra al menos el 60% de todas las penalidades

#### Scenario: Viajes no penalizados

- **WHEN** se filtran los viajes que no terminaron en `CERRADO_PENALIDAD`
- **THEN** su estado es `COMPLETADO` y su monto corresponde a un viaje cerrado normalmente
