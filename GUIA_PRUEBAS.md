# Guía de pruebas manuales — Edyjack Bus (demostración en 2 laptops)

Validado con la suite completa: `226 passed` (1 advertencia de deprecación de `httpx`/`starlette`, no afecta el funcionamiento).

Topología de la demo:

- **Laptop 1 (servidor):** ejecuta la API, `/control-turno`, `/puerta-delantera`, `/pasajeros` y `/dashboard`.
- **Laptop 2 (solo navegador):** abre `/puerta-trasera` usando la IP de la Laptop 1.
- Ambas laptops deben estar en la misma Wi‑Fi/hotspot y el puerto `8000` debe estar permitido por el firewall.

---

## 1. Arranque exacto en Linux (Laptop 1)

Ejecuta en orden desde la raíz del proyecto:

```bash
cd /home/edado/Documentos/DSI/edyjack-bus
source .venv/bin/activate
python -m pytest -q
```

Salida esperada: `226 passed, 1 warning in ...s`.

### 1.1 Opcional pero recomendado: empezar con una BD limpia

`scripts/seed.py` es **idempotente**: si el DNI ya existe, lo omite y **no corrige su saldo**. Actualmente `data/buses.db` contiene datos residuales de pruebas (`11111111`, `22222222`, un turno cerrado y dos viajes) que NO vienen del seed. Para que la tabla tenga exactamente los 10 pasajeros de esta guía, antes de levantar el servidor:

```bash
cp data/buses.db data/buses.db.respaldo
rm -f data/buses.db
rm -f data/modelo_demanda.joblib data/modelo_evasion.joblib data/metricas_ml.json data/historico_viajes.csv
python scripts/seed.py
```

Si no borras la BD, el seed agregará los 10 pasajeros, pero seguirán apareciendo los residuales y el historial previo. Si no borras los artefactos ML, el reentrenamiento partirá del modelo anterior (el comportamiento sigue siendo válido, pero el número base de registros cambiará).

Verificación rápida:

```bash
python -c "import sqlite3; c=sqlite3.connect('data/buses.db'); print(c.execute('select dni,nombres,saldo_centavos/100.0 from pasajeros order by dni').fetchall())"
```

### 1.2 Sembrar pasajeros (si no lo hiciste en el paso anterior)

```bash
python scripts/seed.py
```

### 1.3 Obtener la IP local de la Laptop 1

```bash
ip -4 addr show scope global
# alternativa corta:
hostname -I
```

Toma la IPv4 de la interfaz conectada a la misma red que la Laptop 2 (por ejemplo `192.168.1.10`). La llamaré `<IP_LAPTOP_1>`.

### 1.4 Levantar el servidor

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Espera a ver `Application startup complete`. El primer arranque puede tardar unos segundos porque el módulo ML genera el histórico sintético y entrena los modelos automáticamente.

### 1.5 URLs exactas

**Laptop 1:**

| Pantalla | URL |
|---|---|
| Inicio (redirige a control de turno) | `http://127.0.0.1:8000/` |
| Chofer / simulador de recorrido | `http://127.0.0.1:8000/control-turno` |
| Puerta delantera (subida) | `http://127.0.0.1:8000/puerta-delantera` |
| Pasajeros y recargas | `http://127.0.0.1:8000/pasajeros` |
| Dashboard inteligente | `http://127.0.0.1:8000/dashboard` |

**Laptop 2:**

| Pantalla | URL |
|---|---|
| Puerta trasera (bajada) | `http://<IP_LAPTOP_1>:8000/puerta-trasera` |

En la barra superior de todas las páginas debe aparecer `En vivo`. Si aparece `Conectando…` o `Sincronización interrumpida`, revisa la IP y el firewall.

> Tailwind CSS, Leaflet y Chart.js se cargan desde CDN: sin Internet la interfaz sigue funcionando, pero puede verse sin estilos, el mapa del recorrido no se dibujará y la gráfica del dashboard no se mostrará.

---

## 2. Datos de prueba sembrados (`scripts/seed.py`)

| DNI | Nombre | Saldo inicial | Uso en la demo |
|---|---|---:|---|
| `10000001` | Ana Peña | S/ 12.00 | Sube normal; se baja en VUELTA (36 tramos) |
| `10000002` | Bruno Rojas | S/ 15.50 | Sube normal en el terminal norte; bajada corta |
| `10000003` | Carla Vega | S/ 10.00 | Sube normal; bajada de 7 tramos |
| `10000004` | Diego Soto | S/ 20.00 | Sube normal; se usa para evasión con cierre automático |
| `10000005` | Elena Ruiz | S/ 18.75 | Sube normal (reserva) |
| `10000006` | Fernando Díaz | S/ 11.25 | Sube normal; se usa para evasión con cierre manual |
| `10000007` | Gabriela Cruz | S/ 25.00 | Sube normal (reserva) |
| `10000008` | Hugo Martín | **S/ 2.00** | **Saldo < S/ 3.00** → rechazo al subir |
| `10000009` | Irene Castro | **S/ 1.00** | **Saldo < S/ 3.00** → rechazo al subir |
| `10000010` | Jorge Ortega | **S/ 0.00** | **Saldo < S/ 3.00** → rechazo al subir |

- Sirven para **subir normal**: `10000001` … `10000007` (todos ≥ S/ 3.00).
- **Rechazo por saldo insuficiente**: `10000008`, `10000009`, `10000010`.
- El mínimo de subida es `>= S/ 3.00`. Ningún pasajero sembrado tiene exactamente S/ 3.00; si quieres probar el límite, recarga S/ 1.00 a Hugo (`10000008`) y vuelve a intentar la subida.
- Tarifas al bajar: 1–6 tramos → S/ 1.00; 7–12 → S/ 1.50; 13–18 → S/ 2.00; 19–24 → S/ 2.50; ≥25 → S/ 3.00; 0 tramos → S/ 0.00.
- Giro del recorrido: pasos `1..32` = IDA (paso 32 = paradero 32), pasos `33..62` = VUELTA (paso 33 vuelve al paradero 31, **sin repetir el 32**), paso 63 = paradero 1 en IDA.

---

## 3. Guion de pruebas funcionales

### Caso 1 — Registro de nuevo pasajero y recarga en `/pasajeros`

**Laptop 1:** abre `http://127.0.0.1:8000/pasajeros`.

1. En `Registrar pasajero`, ingresa:
   - `DNI (8 dígitos)`: `20000001`
   - `Nombres`: `Sofía Quispe`
   - `Saldo inicial (opcional)`: `5.00`
2. Pulsa **Registrar**.

**Resultado esperado** en `#aviso-alta` (verde):

```text
Pasajero registrado: Sofía Quispe · S/ 5.00
```

En `Pasajeros registrados` aparece la fila `20000001 | Sofía Quispe | S/ 5.00 | — | Recargar`.

3. En esa fila pulsa **Recargar**. En el modal `Recarga rápida` verifica que `#dni-recarga` muestre `20000001` e ingresa `Monto (S/)`: `4.00`.
4. Pulsa **Confirmar**.

**Resultado esperado** en `#aviso-recarga` (verde):

```text
Recarga: S/ 4.00 · Saldo actual: S/ 9.00
```

La celda `#saldo-20000001` queda en `S/ 9.00` y el modal se cierra.

**Pruebas negativas rápidas:**

- Registrar de nuevo `20000001` → aviso rojo `DNI ya registrado`.
- Recarga con monto `0` o negativo → aviso rojo `El monto debe ser mayor a cero`.

---

### Caso 2 — Inicio de turno en `/control-turno`

**Importante:** los casos 3 a 6 requieren muchos avances de paradero. Inicia el turno principal con una hora **lejana** (por ejemplo `20:00` si en Lima son las `01:42`). La prueba del cierre automático a 1–2 minutos se hace al final, en el **Caso 6B**, para que no corte el recorrido a mitad de la demo.

**Laptop 1:** abre `http://127.0.0.1:8000/control-turno`.

1. Verifica el banner `No hay turno activo — inicie un turno para habilitar el recorrido.`
2. Completa:
   - `Chofer`: `Carlos Ruiz`
   - `Placa`: `ABC-123`
   - `Hora fin programada (HH:MM)`: una hora estrictamente mayor a la actual en hora de Lima. Para consultarla:

     ```bash
     TZ=America/Lima date '+%H:%M'
     ```

     Ejemplo: si marca `01:42`, usa `20:00`.
3. Pulsa **Iniciar turno**.

**Resultado esperado en Laptop 1:**

- Desaparece el banner y el formulario; aparece `Control de turno · Simulador de recorrido`.
- `Chofer / placa`: `Carlos Ruiz` / `ABC-123`.
- `Modalidad / paso`: `IDA · 1`.
- `Paradero actual`: `1 · Av. La Paz / Costanera · San Miguel`.
- En `Recorrido (32 paraderos)`, el bloque `1` queda resaltado con borde verde.
- En `Mapa de la ruta`, aparecen los 32 paraderos y el bus marcado como `IDA` en el paradero 1.
- `Resumen de penalidades al finalizar`: `0 evasor(es) × S/ 3.00 = S/ 0.00`.

**Resultado esperado en Laptop 2** (`/puerta-trasera`), sin recargar:

- Desaparece `No hay turno activo`.
- `Chofer` `Carlos Ruiz`, `Placa` `ABC-123`.
- `Paradero actual`: `1 · Av. La Paz / Costanera`.
- `Sentido / paso`: `IDA · 1`; `Pasajeros a bordo (0)`.

**Prueba negativa:** volver a pulsar **Iniciar turno** (recarga la página y envía de nuevo) muestra `No se pudo iniciar el turno: Ya existe un turno ABIERTO`.

**Cómo probar el cierre automático programado a 1–2 minutos (ejecutar en Caso 6B):**

```bash
TZ=America/Lima date '+%H:%M'; TZ=America/Lima date -d '+2 minutes' '+%H:%M'
```

Usa el segundo valor como `Hora fin programada`. El scheduler verifica cada **15 segundos** en zona `America/Lima`. Si el resultado cruza la medianoche (por ejemplo `23:59` → `00:01`), **no lo uses**: el comparador solo mira `HH:MM` y cerraría de inmediato; usa el cierre manual o espera a que la hora vuelva a empezar.

---

### Caso 3 — Subida válida y rechazos en `/puerta-delantera`

**Laptop 1:** abre `http://127.0.0.1:8000/puerta-delantera`. El campo `DNI (8 dígitos)` tiene foco automático; escribe y pulsa `Enter`.

#### 3.1 Subida válida (no descuenta saldo)

Ingresa `10000001` (Ana Peña, S/ 12.00) estando en paso 1.

**Resultado esperado** en `#feedback-subida` (verde):

```text
Subida registrada: Ana Peña subió en Av. La Paz / Costanera (1). Saldo actual: S/ 12.00
```

Clave: el saldo sigue siendo **S/ 12.00**; la subida **no cobra ni retiene**. El importe se descontará al bajar.

En `/pasajeros`, el filtro `EN_CURSO` muestra el viaje de Ana con `Monto S/ 0.00` y `Paso bajada —`.

#### 3.2 Rechazo por DNI inexistente

Ingresa `99999999`.

**Resultado esperado** (rojo): `DNI no registrado`.

#### 3.3 Rechazo por saldo menor a S/ 3.00

Ingresa `10000008` (Hugo, S/ 2.00) → rojo: `Saldo insuficiente`.
Prueba también `10000009` (S/ 1.00) y `10000010` (S/ 0.00): mismo resultado.

El mensaje desaparece sola a los 2,5 s y el campo vuelve a enfocarse.

---

### Caso 4 — Regla anti-evasión en abordaje

Sin haber bajado todavía a Ana (`10000001`), vuelve a escanear ese mismo DNI en `/puerta-delantera`.

**Resultado esperado** (rojo):

```text
Viaje EN_CURSO activo
```

El sistema mantiene un único viaje `EN_CURSO` por DNI; un segundo escaneo se rechaza aunque esté en otro paradero o turno. Para reintentar una subida con ese DNI, primero hay que registrar su bajada o cerrar el turno.

---

### Caso 5 — Sincronización WebSocket, giro en el terminal norte y cobro escalonado

Deja abiertas estas pestañas:

- Laptop 1: `/control-turno` y `/puerta-delantera`.
- Laptop 2: `/puerta-trasera`.

Cada pulsación de **Avanzar al Siguiente Paradero** (en Laptop 1) incrementa `paso_actual` en 1 y emite `paradero_actualizado` por `ws://<host>/ws/bus`. Todas las pantallas se actualizan solas y el marcador del bus se desplaza en el mapa sin recargar.

**Hitos del recorrido** (partiendo del paso 1):

| Clics acumulados | Paso | Modalidad | Paradero en Laptop 1 | Laptop 2 (`/puerta-trasera`) |
|---:|---:|---|---|---|
| 0 | 1 | IDA | `1 · Av. La Paz / Costanera · San Miguel` | `1 · Av. La Paz / Costanera`, `IDA · 1` |
| 30 | 31 | IDA | `31 · Av. Chimpu Ocllo · Carabayllo - Terminal Norte` | `31 · Av. Chimpu Ocllo`, `IDA · 31` |
| 31 | 32 | IDA | `32 · Av. Manuel Prado / Km 22 · Carabayllo - Fin Norte` | `32 · Av. Manuel Prado / Km 22`, `IDA · 32` |
| 32 | 33 | **VUELTA** | `31 · Av. Chimpu Ocllo · Carabayllo - Terminal Norte` | `31 · Av. Chimpu Ocllo`, `VUELTA · 33` |
| 36 | 37 | VUELTA | `27 · Av. Sangarará · Comas` | `27 · Av. Sangarará`, `VUELTA · 37` |
| 39 | 40 | VUELTA | `24 · Av. Víctor Andrés Belaúnde · Comas` | `24 · Av. Víctor Andrés Belaúnde`, `VUELTA · 40` |

En `/puerta-delantera`, el indicador `Paradero actual` pasa de `32 / 32` a `31 / 32` y `Sentido` cambia de `IDA` a `VUELTA` en el mismo clic. El contador **no se reinicia** (sigue 33, 34, 35…).

#### Paso 5.1 — Subir a Bruno en el terminal norte

Al llegar al **paso 32**, escanea en Laptop 1: `10000002`.

```text
Subida registrada: Bruno Rojas subió en Av. Manuel Prado / Km 22 (32). Saldo actual: S/ 15.50
```

#### Paso 5.2 — Subir a Carla al girar

Al llegar al **paso 33**, escanea: `10000003`.

```text
Subida registrada: Carla Vega subió en Av. Chimpu Ocllo (31). Saldo actual: S/ 10.00
```

#### Paso 5.3 — Bajadas en Laptop 2 en el paso 37

Avanza hasta el **paso 37** (`27 · Av. Sangarará`). En `/puerta-trasera`, escanea `10000001` y luego `10000002`.

Para Ana (subió en paso 1 → 36 tramos, tarifa máxima):

```text
Bajada registrada: Ana Peña. Subió en Av. La Paz / Costanera (paso 1) y bajó en Av. Sangarará (paso 37). 36 tramos · Tarifa: S/ 3.00 · Saldo actual: S/ 9.00
```

Para Bruno (subió en paso 32, IDA; bajó en paso 37, VUELTA → 5 tramos):

```text
Bajada registrada: Bruno Rojas. Subió en Av. Manuel Prado / Km 22 (paso 32) y bajó en Av. Sangarará (paso 37). 5 tramos · Tarifa: S/ 1.00 · Saldo actual: S/ 14.50
```

**Punto clave:** `tramos = paso_bajada - paso_subida = 37 - 32 = 5`, es decir **positivo aunque haya girado** en el terminal. No aparece ningún número negativo.

En Laptop 1, la tabla `Pasajeros a bordo` pierde las filas de Ana y Bruno por el evento `bajada_registrada` (WS), sin recargar.

#### Paso 5.4 — Bajada de 7 tramos en el paso 40

Avanza hasta el **paso 40** (`24 · Av. Víctor Andrés Belaúnde`). Escanea `10000003` en Laptop 2:

```text
Bajada registrada: Carla Vega. Subió en Av. Chimpu Ocllo (paso 33) y bajó en Av. Víctor Andrés Belaúnde (paso 40). 7 tramos · Tarifa: S/ 1.50 · Saldo actual: S/ 8.50
```

Así quedan demostrados tres escalones de la tarifa: S/ 3.00 (36 tramos), S/ 1.00 (5 tramos) y S/ 1.50 (7 tramos).

El manifiesto de Laptop 2 y el contador `a bordo` de `/puerta-delantera` se actualizan de inmediato con los eventos `subida_registrada` y `bajada_registrada`, sin esperar al siguiente paradero ni recargar la página.

---

### Caso 6 — Evasión en bajada y cierre de turno

#### 6A. Cierre manual

1. Estando en el **paso 40**, escanea en Laptop 1 (`/puerta-delantera`) el DNI `10000006` (Fernando Díaz, S/ 11.25). Aparece:

   ```text
   Subida registrada: Fernando Díaz subió en Av. Víctor Andrés Belaúnde (24). Saldo actual: S/ 11.25
   ```

2. **No** escanees su bajada en Laptop 2.
3. En `/control-turno`, pulsa **Finalizar Turno Ahora**.

**Resultado esperado en Laptop 1:**

- Vuelve el banner `No hay turno activo — inicie un turno para habilitar el recorrido.` y el formulario de inicio.
- `Resumen de penalidades al finalizar`: `1 evasor(es) × S/ 3.00 = S/ 3.00`.

**Resultado esperado en Laptop 2**, sin recargar: `No hay turno activo`, todos los campos en `—`, `Pasajeros a bordo (0)`.

**Verificación en `/pasajeros`:**

- Filtro `COMPLETADO`: Ana `S/ 3.00`, Bruno `S/ 1.00`, Carla `S/ 1.50`.
- Filtro `CERRADO_PENALIDAD`: Fernando, `Paso bajada —`, `Monto S/ 3.00`.
- La fila de Fernando en `Pasajeros registrados` debe mostrar `S/ 8.25` (11.25 − 3.00).

Comprobación por API (opcional):

```bash
curl -s http://127.0.0.1:8000/api/pasajeros/10000006
curl -s 'http://127.0.0.1:8000/api/viajes?dni=10000006'
```

Debe reflejar saldo `8.25`, estado `CERRADO_PENALIDAD` y monto `3.00`. El descuento es `min(S/ 3.00, saldo)`, por eso un pasajero con S/ 2.00 solo perdería S/ 2.00 y nunca quedaría con saldo negativo.

#### 6B. Cierre automático a 2 minutos (comprueba lo explicado en el Caso 2)

1. Calcula la hora:

   ```bash
   TZ=America/Lima date '+%H:%M'; TZ=America/Lima date -d '+2 minutes' '+%H:%M'
   ```

2. En `/control-turno`, inicia un turno nuevo con `Chofer` `Carlos Ruiz`, `Placa` `ABC-123` y esa hora de fin (solo si el `HH:MM` resultante es mayor que el actual; si pasó la medianoche, omite esta subprueba).
3. En `/puerta-delantera`, escanea `10000004` (Diego Soto, S/ 20.00) y **no lo bajes** en Laptop 2.
4. Mantén abiertas las dos laptops y espera hasta 2 min 15 s (el job revisa cada 15 s).

**Resultado esperado:**

- Aparece `turno_finalizado` por WebSocket en ambas laptops: se muestra `No hay turno activo` sin recargar y el resumen `1 evasor(es) × S/ 3.00 = S/ 3.00`.
- El viaje de Diego queda `CERRADO_PENALIDAD`, monto `S/ 3.00`, y su saldo baja de `S/ 20.00` a `S/ 17.00`.
- Nuevas verificaciones del scheduler no vuelven a descontar ni a emitir el evento.

---

### Caso 7 — Módulo Inteligente en `/dashboard`

**Laptop 1:** abre `http://127.0.0.1:8000/dashboard` (título `Dashboard inteligente`, subtítulo `Demanda proyectada y riesgo de evasión en la Av. Universitaria.`).

#### 7.1 Métricas

Las cuatro tarjetas muestran:

- `MAE`: error absoluto medio del modelo de demanda sobre el 20% de validación. **Menor es mejor**; por ejemplo `0.83` significa que, en promedio, la predicción se desvía 0.83 pasajeros por combinación de paradero/sentido/hora/día.
- `R²`: proporción de varianza explicada. **1 es ideal**, `0` equivale a predecir la media y un valor negativo indica peor que la media; el código fuerza `0.0` si el valor no es finito.
- `Registros de entrenamiento`: 5.000 viajes sintéticos + los viajes reales cerrados de la BD. Si seguiste la guía con BD y artefactos limpios: **5.005** tras los 5 viajes reales creados (3 completados + 2 con penalidad).
- `Alertas activas`: suma de alertas de saturación (siempre los 5 paraderos con mayor demanda) y de evasión. Por tanto será **al menos 5**.

Los valores se formatean con 2 decimales (locale `es-PE`). Son métricas del modelo entrenado con datos sintéticos + reales de la demo, no una garantía de precisión operativa.

#### 7.2 Filtro de predicción por hora y sentido

1. En `Hora`, elige `07:00`; en `Sentido`, elige `IDA`; pulsa **Aplicar filtros**.
2. La gráfica `Demanda por paradero` debe mostrar **32 barras** numeradas del 1 al 32, con los cinco paraderos de mayor demanda en rojo.
3. Cambia a `Hora` `18:00` y `Sentido` `VUELTA`; pulsa de nuevo **Aplicar filtros**. Las barras y las barras rojas cambian.

> Cambiar los `<select>` no dispara la consulta: hay que pulsar **Aplicar filtros**. Al cargar la página, la hora inicial es la hora local del navegador y el sentido es `IDA`.

#### 7.3 Tabla de alertas de evasión

En `Pasajeros en riesgo de evasión` aparecen columnas `DNI | Tasa de evasión | Total de viajes`, ordenadas por tasa descendente. Si el modelo no marca ningún perfil en riesgo, se muestra:

```text
No hay alertas de evasión activas.
```

Estas alertas son señales de riesgo del modelo (`IsolationForest`), **no** las penalidades cobradas en el Caso 6.

#### 7.4 Reentrenamiento en vivo

Con los viajes de los casos 3–6 ya cerrados, pulsa **Reentrenar IA con Viajes Reales**:

1. El botón se deshabilita y aparece `Reentrenando modelos…`.
2. Al terminar: `Modelo actualizado correctamente.`; el botón se habilita de nuevo.
3. Las tarjetas `MAE`, `R²`, `Registros de entrenamiento` y `Alertas activas` se actualizan sin recargar la página, y la gráfica/alertas se consultan otra vez con los filtros actuales.

Si falla, aparece `Error: <mensaje>` y se conservan los últimos datos válidos. El reentrenamiento **lee** `data/buses.db` y sobrescribe los artefactos `data/modelo_demanda.joblib`, `data/modelo_evasion.joblib` y `data/metricas_ml.json`; **no modifica la base de datos**.

---

## 4. Solución de problemas rápida

| Síntoma | Causa / acción |
|---|---|
| `python -m pytest` dice `No module named pytest` | Usa el venv: `source .venv/bin/activate` y luego `python -m pytest -q`. |
| Laptop 2 no conecta | Verifica `http://<IP_LAPTOP_1>:8000/control-turno` desde Laptop 2 y abre el puerto 8000 en el firewall. Usa `ip -4 addr show scope global` en Laptop 1. |
| Indicador `Sincronización interrumpida` | El cliente reconecta solo (1, 2, 4… hasta 8 s) y restaura el estado con `estado_actual`; espera unos segundos. |
| `No hay turno activo` al escanear | Inicia turno en `/control-turno` desde Laptop 1. |
| `DNI no registrado` | El DNI no está en `/api/pasajeros`; usa los de la tabla del punto 2 o regístralo en `/pasajeros`. |
| `Saldo insuficiente` al subir | El saldo debe ser ≥ S/ 3.00; recarga en `/pasajeros`. |
| `Viaje EN_CURSO activo` | El DNI ya tiene un viaje abierto; bájalo en Laptop 2 o cierra el turno. |
| La gráfica del dashboard no aparece | Chart.js/Tailwind vienen de CDN; revisa la conexión a Internet de la Laptop 1. |
| El turno se cerró solo antes de tiempo | La hora programada era <= la hora actual de Lima o cruzó medianoche; reinicia con una hora mayor y consulta `TZ=America/Lima date '+%H:%M'`. |

### Notas de consistencia código/especificaciones

- `openspec/specs/turno-conductor/spec.md` describe el giro sur como `VUELTA` en paso 63 e `IDA` en 64, pero la implementación (`core/ruta.py`) usa el ciclo `1..32` IDA y `33..62` VUELTA: el **paso 63 ya es paradero 1 en IDA**. Esta guía sigue el comportamiento implementado y cubierto por las pruebas.
- La lectora trasera acepta localmente 6 dígitos y muestra `Esperando validación del chofer…`, pero la API exige siempre 8 dígitos. Para una bajada real usa 8.
- En la API/WS, `ABIERTO` se muestra como `ACTIVO` y `CERRADO` como `COMPLETADO`; internamente `core/` conserva `ABIERTO`/`CERRADO`.
