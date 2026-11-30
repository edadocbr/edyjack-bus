# Design

## Context

El repositorio contiene solo la configuración de OpenSpec: no hay código, esquema ni dependencias instaladas. La motivación está en `proposal.md` (Why) y el comportamiento exigido en los cuatro specs delta de `specs/`. La restricción arquitectónica vigente es que las reglas de negocio vivan en `core/` como Python puro, sin importar FastAPI ni frameworks, y que la persistencia sea un archivo SQLite local `data/buses.db` accesible desde dos laptops en red.

## Goals / Non-Goals

**Goals:**

- Separar reglas de dominio, puertos de persistencia e implementación SQLite para que el núcleo sea importable y probable sin base de datos ni servidor.
- Hacer del contador acumulativo del turno la única fuente de verdad para tramos, sin depender del paradero mostrado en pantalla.
- Garantizar integridad monetaria y de concurrencia en operaciones de puerta delantera, puerta trasera y cierre de turno.
- Cubrir cada regla crítica con pruebas automatizadas ejecutables sin servicios externos.

**Non-Goals:**

- Capa HTTP, WebSockets, plantillas, dashboard ni programación automática por hora (por ejemplo, cierre a las 20:00): el cierre se expone como operación invocable y el disparador programado pertenece a un cambio posterior de la capa web.
- Predicción con ML, visualización de datos ni autenticación de usuarios.
- Migración de datos: no existe información previa que conservar.

## Decisions

### 1. Núcleo de dominio puro con puertos explícitos

`core/` contendrá tipos de dominio, enums de estado y casos de uso sin E/S directa. Los repositorios se declaran como `Protocol` en `core/puertos.py` y se implementan en `data/repositorios.py`; los casos de uso reciben esas implementaciones por inyección.

- **Alternativa descartada:** usar modelos de SQLAlchemy como entidades de dominio. Acoplaría `core/` a una dependencia externa y a la sesión de base de datos, dificultando las pruebas unitarias y contradiciendo la regla de arquitectura del proyecto.
- **Alternativa descartada:** llamar a `sqlite3` directamente desde los casos de uso. Mezclaría reglas de negocio con consultas y obligaría a usar una base real en cada prueba.

### 2. SQLite con `sqlite3` de la biblioteca estándar

`data/db.py` crea el esquema y abre conexiones por operación; `data/buses.db` es la única persistencia de este cambio. El stack general del proyecto prevé SQLAlchemy para la futura capa web, pero aquí no se introduce para mantener el núcleo sin dependencias de terceros.

- **Alternativa considerada:** SQLAlchemy ORM. Se difiere: apertura de transacción, `BEGIN IMMEDIATE` y restricciones parciales se controlan de forma explícita con `sqlite3`, y la capa web podrá construir sus propios modelos sobre el mismo esquema.

Esquema previsto:

| Tabla | Columnas clave | Restricciones |
| --- | --- | --- |
| `paraderos` | `numero` PK, `nombre`, `distrito` | exactamente 32 filas sembradas |
| `turnos` | `id` PK, `estado`, `paso_actual`, `fecha_inicio`, `fecha_fin` | un solo `ABIERTO` a la vez |
| `pasajeros` | `dni` PK, `saldo_centavos` | `saldo_centavos >= 0` |
| `recargas` | `id` PK, `dni` FK, `monto_centavos`, `fecha_hora` | `monto_centavos > 0` |
| `viajes` | `id` PK, `dni` FK, `turno_id` FK, `paso_subida`, `paso_bajada`, `tramos`, `monto_centavos`, `estado`, `fecha_subida`, `fecha_bajada` | índice único parcial por `dni` donde `estado = 'EN_CURSO'` |

### 3. Catálogo de paraderos como dato inmutable en código, replicado en la base

`core/ruta.py` define los 32 paraderos como una tupla inmutable con número, nombre y distrito (los provistos por el usuario). Es la fuente de verdad; al inicializar la base se siembra la tabla `paraderos` con `INSERT OR IGNORE` para dar integridad referencial y permitir consultas futuras.

- **Alternativa descartada:** definir los paraderos solo en la base. Obligaría a leer la base para validar reglas puras como la correspondencia de pasos y haría dependiente al núcleo del estado de la base.

### 4. Correspondencia paso ↔ paradero mediante función "ping-pong"

El contador `paso_actual` es un entero monotónico que nunca se reinicia. La posición en la secuencia se calcula con `i = (paso - 1) % 62`: si `i <= 31`, paradero `i + 1` y modalidad IDA; si `i >= 32`, paradero `63 - i` y modalidad VUELTA. La secuencia observable es 1…32, 31…2, 1, 2… sin duplicar terminales.

- **Alternativa descartada:** mantener un campo `sentido` que se invierte al llegar al terminal y repetir el paradero terminal en el cambio de sentido. Duplicaría un paso en cada giro, inflaría los tramos y haría más difícil demostrar que `paso_bajada - paso_subida` nunca es negativo.

### 5. Dinero en enteros centavos dentro del dominio

Los montos se representan con `Decimal` de dos decimales en la API de `core/` y se almacenan como `INTEGER` de centavos en SQLite. La tarifa se calcula con comparaciones de tramos y se cuantiza con `ROUND_HALF_UP`.

- **Alternativa descartada:** `float` o columnas `REAL`. La acumulación de recargas y descuentos introduciría errores de redondeo visibles en el saldo.

### 6. Una transacción por caso de uso

Cada operación de puerta, recarga o cierre de turno se ejecuta en una transacción `BEGIN IMMEDIATE` que valida y escribe de forma atómica. La restricción única parcial en `viajes` impide dos viajes `EN_CURSO` para un mismo DNI incluso si dos puertas envían eventos simultáneos. El cierre de turno comprueba el estado `ABIERTO`, por lo que una segunda invocación es rechazada y no duplica penalidades.

- **Alternativa descartada:** bloqueo optimista con versiones. Añade complejidad innecesaria para una demostración con dos clientes en red local.

### 7. Supuesto registrado para cero tramos

La tabla tarifaria empieza en 1 tramo. Se decide que una bajada con `paso_bajada == paso_subida` genera tarifa S/ 0.00 y viaje `CERRADO`, coherente con que la subida no cobra. Este supuesto quedó explicitado en el spec `viajes-tarifas`.

## Risks / Trade-offs

- **[Dos puertas escribiendo al mismo tiempo]** → `BEGIN IMMEDIATE` serializa escrituras y el índice único parcial rechaza la segunda subida; el llamador debe manejar el conflicto como "pasajero ya a bordo".
- **[Pérdida del contador al reiniciar el proceso]** → `paso_actual` se persiste en la fila del turno `ABIERTO`; el dominio no mantiene estado global en memoria. Si se borra `data/buses.db`, el turno también desaparece: se documenta como operación de reinicio completo.
- **[Saldo insuficiente en la penalidad]** → la subida exige S/ 3.00 y no permite otro descuento mientras el viaje está `EN_CURSO`, así que el saldo debe alcanzar. El caso de uso valida la invariante y falla explícitamente antes de cerrar si se viola, en lugar de permitir saldo negativo.
- **[Nombres de paraderos]** → los 32 nombres fueron aportados por el usuario y se copiaron literalmente; cualquier corrección posterior debe hacerse en `core/ruta.py` y en el spec delta.
- **[Sin capa HTTP en este cambio]** → los casos de uso se prueban directamente; la integración con WebSockets se pospone, por lo que la concurrencia real se simula en pruebas con dos repositorios sobre la misma base.

## Migration Plan

No hay datos previos. La puesta en marcha consiste en crear `data/`, inicializar el esquema y sembrar los paraderos al primer arranque. La reversión consiste en eliminar `data/buses.db`; no afecta a ningún otro sistema porque aún no hay consumidores.
