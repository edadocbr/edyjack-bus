# Proposal

## Why

El proyecto aún no tiene una definición ejecutable ni persistente de las reglas de recaudo de la ruta Av. Universitaria; sin ese núcleo, la futura capa web y el dashboard de IA no pueden compartir una única fuente de verdad y reglas críticas como los tramos, las tarifas y las penalidades quedarían dispersas e inconsistentes. Este cambio establece esa base como lógica pura en `core/` con persistencia SQLite local, de modo que cada regla sea verificable con pruebas antes de construir la interfaz distribuida.

## What Changes

- Catálogo numerado 1..32 de los paraderos reales de la Av. Universitaria, desde Av. La Paz / Costanera (San Miguel) hasta Av. Manuel Prado / Km 22 (Carabayllo), con nombre y distrito por paradero.
- Turno del chofer con contador acumulativo `paso_actual` estrictamente creciente, modalidad IDA (1→32) y VUELTA (32→1), sin reinicio al girar en terminales; el paradero actual se deriva del paso y la modalidad.
- Registro de pasajeros identificados por DNI de 8 dígitos, con saldo y recargas auditables.
- Viajes con subida por puerta delantera (DNI registrado, sin viaje `EN_CURSO`, saldo ≥ S/ 3.00, sin cobro al subir) y bajada por puerta trasera con `tramos = paso_bajada - paso_subida` y tarifa escalonada de S/ 1.00 a S/ 3.00.
- Cierre de turno que marca los viajes `EN_CURSO` como `CERRADO_PENALIDAD` y descuenta S/ 3.00 por cada uno.
- Persistencia en `data/buses.db` mediante repositorios desacoplados de FastAPI y de cualquier framework web.
- Pruebas unitarias de verificación para cada regla de negocio crítica.

No se introducen cambios rupturistas: el repositorio no contiene aún código de aplicación.

## Capabilities

### New Capabilities

- `ruta-paraderos`: catálogo de los 32 paraderos de la Av. Universitaria, su orden, extremos y correspondencia entre el contador de pasos y el paradero en IDA/VUELTA.
- `turno-conductor`: ciclo de vida del turno del chofer, avance del contador acumulativo, giro en terminales y cierre con penalidades.
- `pasajeros-saldo`: identificación por DNI, saldo disponible y registro de recargas.
- `viajes-tarifas`: ciclo de vida del viaje desde la subida hasta la bajada, cálculo de tramos y tarifa escalonada, descuentos y cierre por penalidad.

### Modified Capabilities

- Ninguna: actualmente no existen specs en el proyecto.

## Impact

- Código: nuevos módulos de dominio en `core/` y de persistencia en `data/`, con base de datos SQLite en `data/buses.db`.
- APIs: ninguna en este cambio; la capa FastAPI se construirá en cambios posteriores sobre estos repositorios.
- Dependencias: Python 3.11+ y el módulo `sqlite3` de la biblioteca estándar; sin acoplamiento a FastAPI, SQLAlchemy ni librerías de ML en el núcleo.
- Datos: esquema nuevo de paraderos, turnos, pasajeros, recargas y viajes; no hay datos previos que migrar.
