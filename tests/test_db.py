import sqlite3
from contextlib import closing
from datetime import datetime, timezone

import pytest

from data.db import conectar, inicializar

FECHA = datetime.now(timezone.utc).isoformat()


@pytest.fixture
def ruta_db(tmp_path):
    ruta = tmp_path / "buses.db"
    inicializar(ruta)
    return ruta


def test_inicializar_siembra_32_paraderos(ruta_db):
    with closing(conectar(ruta_db)) as conexion:
        filas = conexion.execute(
            "SELECT numero, nombre, distrito FROM paraderos ORDER BY numero"
        ).fetchall()
    assert len(filas) == 32
    assert filas[0]["nombre"] == "Av. La Paz / Costanera"
    assert filas[31]["nombre"] == "Av. Manuel Prado / Km 22"


def test_inicializar_es_idempotente(ruta_db):
    inicializar(ruta_db)
    with closing(conectar(ruta_db)) as conexion:
        total = conexion.execute("SELECT COUNT(*) FROM paraderos").fetchone()[0]
    assert total == 32


def test_inicializar_siembra_coordenadas(ruta_db):
    with closing(conectar(ruta_db)) as conexion:
        filas = conexion.execute(
            "SELECT numero, lat, lng FROM paraderos ORDER BY numero"
        ).fetchall()
    assert len(filas) == 32
    assert (filas[0]["lat"], filas[0]["lng"]) == (-12.0846, -77.0928)
    assert (filas[31]["lat"], filas[31]["lng"]) == (-11.8689, -77.0324)


def test_migracion_agrega_coordenadas_sin_cambiar_nombres(tmp_path):
    ruta = tmp_path / "buses_anteriores.db"
    with sqlite3.connect(ruta) as conexion:
        conexion.execute(
            "CREATE TABLE paraderos ("
            "numero INTEGER PRIMARY KEY, nombre TEXT NOT NULL, distrito TEXT NOT NULL)"
        )
        conexion.execute(
            "INSERT INTO paraderos (numero, nombre, distrito) VALUES (1, 'Nombre previo', 'Distrito previo')"
        )

    inicializar(ruta)

    with closing(conectar(ruta)) as conexion:
        fila = conexion.execute(
            "SELECT nombre, distrito, lat, lng FROM paraderos WHERE numero = 1"
        ).fetchone()
        total = conexion.execute("SELECT COUNT(*) FROM paraderos").fetchone()[0]
    assert fila["nombre"] == "Nombre previo"
    assert fila["distrito"] == "Distrito previo"
    assert (fila["lat"], fila["lng"]) == (-12.0846, -77.0928)
    assert total == 32


def test_indice_unico_rechaza_dos_viajes_en_curso(ruta_db):
    with closing(conectar(ruta_db)) as conexion:
        turno_id = conexion.execute(
            "INSERT INTO turnos (estado, paso_actual, fecha_inicio) VALUES ('ABIERTO', 1, ?)",
            (FECHA,),
        ).lastrowid
        conexion.execute(
            "INSERT INTO pasajeros (dni, saldo_centavos) VALUES ('12345678', 1000)"
        )
        conexion.execute(
            "INSERT INTO viajes (dni, turno_id, paso_subida, estado, fecha_subida) "
            "VALUES ('12345678', ?, 1, 'EN_CURSO', ?)",
            (turno_id, FECHA),
        )
        with pytest.raises(sqlite3.IntegrityError):
            conexion.execute(
                "INSERT INTO viajes (dni, turno_id, paso_subida, estado, fecha_subida) "
                "VALUES ('12345678', ?, 2, 'EN_CURSO', ?)",
                (turno_id, FECHA),
            )
