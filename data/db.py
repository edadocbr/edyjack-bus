import sqlite3
from contextlib import closing
from pathlib import Path

from core.ruta import PARADEROS

RUTA_DB = Path(__file__).resolve().parent / "buses.db"

ESQUEMA = """
CREATE TABLE IF NOT EXISTS paraderos (
    numero INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL,
    distrito TEXT NOT NULL,
    lat REAL,
    lng REAL
);

CREATE TABLE IF NOT EXISTS turnos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    estado TEXT NOT NULL CHECK (estado IN ('ABIERTO', 'CERRADO')),
    paso_actual INTEGER NOT NULL CHECK (paso_actual >= 1),
    fecha_inicio TEXT NOT NULL,
    fecha_fin TEXT,
    chofer TEXT NOT NULL DEFAULT '',
    placa_bus TEXT NOT NULL DEFAULT '',
    hora_fin_programada TEXT
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_turno_abierto
    ON turnos(estado) WHERE estado = 'ABIERTO';

CREATE TABLE IF NOT EXISTS pasajeros (
    dni TEXT PRIMARY KEY
        CHECK (length(dni) = 8 AND dni GLOB '[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]'),
    saldo_centavos INTEGER NOT NULL CHECK (saldo_centavos >= 0),
    nombres TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS recargas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dni TEXT NOT NULL REFERENCES pasajeros(dni),
    monto_centavos INTEGER NOT NULL CHECK (monto_centavos > 0),
    fecha_hora TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS viajes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dni TEXT NOT NULL REFERENCES pasajeros(dni),
    turno_id INTEGER NOT NULL REFERENCES turnos(id),
    paso_subida INTEGER NOT NULL CHECK (paso_subida >= 1),
    paso_bajada INTEGER,
    tramos INTEGER,
    monto_centavos INTEGER NOT NULL DEFAULT 0 CHECK (monto_centavos >= 0),
    estado TEXT NOT NULL
        CHECK (estado IN ('EN_CURSO', 'CERRADO', 'CERRADO_PENALIDAD')),
    fecha_subida TEXT NOT NULL,
    fecha_bajada TEXT
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_viaje_en_curso
    ON viajes(dni) WHERE estado = 'EN_CURSO';
"""

MIGRACIONES = {
    "paraderos": {
        "lat": "REAL",
        "lng": "REAL",
    },
    "turnos": {
        "chofer": "TEXT NOT NULL DEFAULT ''",
        "placa_bus": "TEXT NOT NULL DEFAULT ''",
        "hora_fin_programada": "TEXT",
    },
    "pasajeros": {
        "nombres": "TEXT NOT NULL DEFAULT ''",
    },
}


def conectar(ruta: Path = RUTA_DB) -> sqlite3.Connection:
    conexion = sqlite3.connect(ruta, timeout=10, isolation_level=None)
    conexion.row_factory = sqlite3.Row
    conexion.execute("PRAGMA foreign_keys = ON")
    return conexion


def _columnas(conexion: sqlite3.Connection, tabla: str) -> set[str]:
    return {fila["name"] for fila in conexion.execute(f"PRAGMA table_info({tabla})")}


def migrar(ruta: Path = RUTA_DB) -> None:
    with closing(conectar(ruta)) as conexion:
        for tabla, columnas in MIGRACIONES.items():
            existentes = _columnas(conexion, tabla)
            for nombre, definicion in columnas.items():
                if nombre not in existentes:
                    conexion.execute(
                        f"ALTER TABLE {tabla} ADD COLUMN {nombre} {definicion}"
                    )


def inicializar(ruta: Path = RUTA_DB) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with closing(conectar(ruta)) as conexion:
        conexion.executescript(ESQUEMA)
        migrar(ruta)
        conexion.executemany(
            "INSERT INTO paraderos (numero, nombre, distrito, lat, lng) "
            "VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(numero) DO UPDATE SET lat = excluded.lat, lng = excluded.lng",
            [(p.numero, p.nombre, p.distrito, p.lat, p.lng) for p in PARADEROS],
        )
