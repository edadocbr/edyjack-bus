import sqlite3
from datetime import datetime, time, timezone
from decimal import Decimal

from core.modelos import EstadoTurno, Pasajero, Turno
from data.db import inicializar
from data.repositorios import RepositoriosSQLite

AHORA = datetime.now(timezone.utc)

ESQUEMA_ANTIGUO = """
CREATE TABLE turnos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    estado TEXT NOT NULL CHECK (estado IN ('ABIERTO', 'CERRADO')),
    paso_actual INTEGER NOT NULL CHECK (paso_actual >= 1),
    fecha_inicio TEXT NOT NULL,
    fecha_fin TEXT
);
CREATE TABLE pasajeros (
    dni TEXT PRIMARY KEY,
    saldo_centavos INTEGER NOT NULL CHECK (saldo_centavos >= 0)
);
INSERT INTO pasajeros (dni, saldo_centavos) VALUES ('12345678', 1000);
INSERT INTO turnos (estado, paso_actual, fecha_inicio)
VALUES ('ABIERTO', 1, '2026-01-01T08:00:00+00:00');
"""


def test_migracion_idempotente_preserva_datos(tmp_path):
    ruta = tmp_path / "antigua.db"
    with sqlite3.connect(ruta) as conexion:
        conexion.executescript(ESQUEMA_ANTIGUO)

    inicializar(ruta)
    inicializar(ruta)

    with sqlite3.connect(ruta) as conexion:
        columnas_turno = {
            fila[1] for fila in conexion.execute("PRAGMA table_info(turnos)")
        }
        columnas_pasajero = {
            fila[1] for fila in conexion.execute("PRAGMA table_info(pasajeros)")
        }
        assert {
            "chofer",
            "placa_bus",
            "hora_fin_programada",
        } <= columnas_turno
        assert "nombres" in columnas_pasajero
        assert conexion.execute("SELECT COUNT(*) FROM turnos").fetchone()[0] == 1
        assert conexion.execute("SELECT COUNT(*) FROM pasajeros").fetchone()[0] == 1
        assert conexion.execute(
            "SELECT saldo_centavos FROM pasajeros WHERE dni = ?", ("12345678",)
        ).fetchone()[0] == 1000


def test_repositorios_persisten_metadata(tmp_path):
    proveedor = RepositoriosSQLite(tmp_path / "nueva.db")

    with proveedor.transaccion() as repos:
        turno = repos.turnos.crear(
            Turno(
                0,
                EstadoTurno.ABIERTO,
                1,
                AHORA,
                chofer="Carlos Ruiz",
                placa_bus="ABC-123",
                hora_fin_programada=time(20, 0),
            )
        )
        repos.pasajeros.crear(
            Pasajero("87654321", Decimal("12.00"), "María Torres")
        )

    with proveedor.transaccion() as repos:
        leido = repos.turnos.obtener_abierto()
        pasajero = repos.pasajeros.obtener("87654321")
        listado = repos.pasajeros.listar_todos()
        todos_viajes = repos.viajes.listar_todos()

    assert leido is not None
    assert leido.id == turno.id
    assert leido.chofer == "Carlos Ruiz"
    assert leido.placa_bus == "ABC-123"
    assert leido.hora_fin_programada == time(20, 0)
    assert pasajero is not None
    assert pasajero.nombres == "María Torres"
    assert pasajero.saldo == Decimal("12.00")
    assert [p.dni for p in listado] == ["87654321"]
    assert listado[0].saldo == Decimal("12.00")
    assert todos_viajes == []
