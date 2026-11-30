# Tasks

## 1. Estructura y contratos del núcleo

- [x] 1.1 Crear los paquetes `core/`, `data/` y `tests/` con sus `__init__.py`, además de `requirements-dev.txt` con pytest, y verificar que `python -m pytest --collect-only` termina sin errores de importación
- [x] 1.2 Definir los enums `EstadoTurno`, `Modalidad` y `EstadoViaje`, los tipos de dominio en `core/modelos.py` y las excepciones de regla de negocio en `core/errores.py`, y verificar que `python -c "import core.modelos"` funciona sin importar FastAPI ni sqlite3
- [x] 1.3 Declarar los `Protocol` de repositorios en `core/puertos.py` y verificar con una prueba de escaneo de imports que `core/` no depende de `data/` ni de librerías de terceros

## 2. Dominio de ruta y tarifas

- [x] 2.1 Implementar en `core/ruta.py` el catálogo inmutable de los 32 paraderos y las funciones de correspondencia paso ↔ paradero, y verificar que `tests/test_ruta.py` cubre los 32 nombres, los extremos, los pasos 1/32/33/62/63/64 y la modalidad IDA/VUELTA
- [x] 2.2 Implementar en `core/tarifas.py` el cálculo de tramos y la tarifa escalonada con `Decimal`, y verificar que `tests/test_tarifas.py` usa casos paramétricos para 0, 1, 6, 7, 12, 13, 18, 19, 24, 25 y 40 tramos

## 3. Persistencia SQLite

- [x] 3.1 Implementar `data/db.py` con el esquema de paraderos, turnos, pasajeros, recargas y viajes, el índice único parcial de viajes `EN_CURSO` y la siembra de los 32 paraderos en `data/buses.db`, y verificar con `tests/test_db.py` que existen 32 filas y que un segundo viaje activo del mismo DNI es rechazado
- [x] 3.2 Implementar `data/repositorios.py` con operaciones atómicas `BEGIN IMMEDIATE` para turnos, pasajeros, recargas y viajes, y verificar con `tests/test_repositorios.py` la persistencia round-trip y que el saldo nunca queda negativo

## 4. Turno del chofer

- [x] 4.1 Implementar los casos de uso `abrir_turno`, `avanzar_paso`, `consultar_turno` y `cerrar_turno` en `core/servicios.py`, y verificar con `tests/test_turno.py` la apertura en paso 1, el rechazo de un segundo turno ABIERTO, los avances 1→2 y 32→33 y 63→64, la consulta en paso 4 y el rechazo de cierre sin turno ABIERTO

## 5. Pasajeros y saldo

- [x] 5.1 Implementar `registrar_pasajero`, `consultar_saldo` y `recargar_saldo` con validación de DNI de 8 dígitos, y verificar con `tests/test_pasajeros.py` el registro válido, las longitudes 7 y 9, los caracteres no numéricos, el DNI duplicado, el saldo inicial S/ 0.00, las recargas de S/ 10.00 y S/ 5.50, el monto inválido y la recarga a DNI inexistente

## 6. Viajes, tarifas y penalidades

- [x] 6.1 Implementar `subir_pasajero` validando DNI registrado, ausencia de viaje EN_CURSO y saldo ≥ S/ 3.00 sin cobrar al subir, y verificar con `tests/test_subida.py` la subida válida con `paso_subida` del turno, el saldo exacto de S/ 3.00, el DNI inexistente, la doble subida, el saldo S/ 2.99 y la ausencia de turno ABIERTO
- [x] 6.2 Implementar `bajar_pasajero` calculando `tramos = paso_bajada - paso_subida`, descontando la tarifa y cerrando el viaje como CERRADO, y verificar con `tests/test_bajada.py` el cobro de S/ 1.00 por 6 tramos, los giros en terminales, los 0 tramos sin cobro, la bajada sin viaje activo y el saldo insuficiente
- [x] 6.3 Implementar la penalidad de `cerrar_turno` que convierte los viajes EN_CURSO en CERRADO_PENALIDAD y descuenta S/ 3.00 por cada uno, y verificar con `tests/test_penalidad.py` el caso de dos pasajeros, el cierre sin pendientes, el saldo exacto de S/ 3.00 y la conservación de los viajes ya CERRADO
- [x] 6.4 Implementar la consulta del historial de viajes y verificar con `tests/test_historial.py` que se muestran DNI, pasos, tramos, monto y estado tanto para CERRADO como para CERRADO_PENALIDAD

## 7. Verificación integral

- [x] 7.1 Ejecutar un recorrido completo sobre `data/buses.db` con dos pasajeros, avances, un giro en terminal, una bajada y un cierre con penalidad, y verificar que `python -m pytest` pasa y que los saldos finales coinciden con los cálculos manuales
- [x] 7.2 Verificar que `openspec validate dominio-ruta-tarifas --strict` pasa y que ningún archivo de `core/` importa FastAPI, SQLAlchemy ni pandas
