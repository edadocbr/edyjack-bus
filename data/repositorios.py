import sqlite3
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import datetime, time
from decimal import Decimal
from pathlib import Path
from typing import Iterator, Sequence

from core.modelos import (
    EstadoTurno,
    EstadoViaje,
    Pasajero,
    Recarga,
    Turno,
    Viaje,
    desde_centavos,
    a_centavos,
)
from data.db import RUTA_DB, conectar, inicializar


def _leer_fecha(valor: str | None) -> datetime | None:
    return datetime.fromisoformat(valor) if valor else None


def _escribir_fecha(valor: datetime | None) -> str | None:
    return valor.isoformat() if valor else None


def _leer_hora(valor: str | None) -> time | None:
    return time.fromisoformat(valor) if valor else None


def _escribir_hora(valor: time | None) -> str | None:
    return valor.strftime("%H:%M") if valor else None


class RepositorioTurnosSQLite:
    def __init__(self, conexion: sqlite3.Connection):
        self._conexion = conexion

    def crear(self, turno: Turno) -> Turno:
        cursor = self._conexion.execute(
            "INSERT INTO turnos "
            "(estado, paso_actual, fecha_inicio, fecha_fin, chofer, placa_bus, "
            "hora_fin_programada) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                turno.estado.value,
                turno.paso_actual,
                _escribir_fecha(turno.fecha_inicio),
                _escribir_fecha(turno.fecha_fin),
                turno.chofer,
                turno.placa_bus,
                _escribir_hora(turno.hora_fin_programada),
            ),
        )
        turno.id = cursor.lastrowid
        return turno

    def obtener_abierto(self) -> Turno | None:
        fila = self._conexion.execute(
            "SELECT * FROM turnos WHERE estado = 'ABIERTO'"
        ).fetchone()
        return _turno_desde(fila) if fila else None

    def guardar(self, turno: Turno) -> None:
        self._conexion.execute(
            "UPDATE turnos SET estado = ?, paso_actual = ?, fecha_fin = ?, "
            "chofer = ?, placa_bus = ?, hora_fin_programada = ? WHERE id = ?",
            (
                turno.estado.value,
                turno.paso_actual,
                _escribir_fecha(turno.fecha_fin),
                turno.chofer,
                turno.placa_bus,
                _escribir_hora(turno.hora_fin_programada),
                turno.id,
            ),
        )


class RepositorioPasajerosSQLite:
    def __init__(self, conexion: sqlite3.Connection):
        self._conexion = conexion

    def crear(self, pasajero: Pasajero) -> Pasajero:
        self._conexion.execute(
            "INSERT INTO pasajeros (dni, saldo_centavos, nombres) VALUES (?, ?, ?)",
            (pasajero.dni, a_centavos(pasajero.saldo), pasajero.nombres),
        )
        return pasajero

    def obtener(self, dni: str) -> Pasajero | None:
        fila = self._conexion.execute(
            "SELECT * FROM pasajeros WHERE dni = ?", (dni,)
        ).fetchone()
        return _pasajero_desde(fila) if fila else None

    def listar_todos(self) -> Sequence[Pasajero]:
        filas = self._conexion.execute(
            "SELECT * FROM pasajeros ORDER BY dni"
        ).fetchall()
        return [_pasajero_desde(fila) for fila in filas]

    def guardar_saldo(self, dni: str, saldo: Decimal) -> None:
        self._conexion.execute(
            "UPDATE pasajeros SET saldo_centavos = ? WHERE dni = ?",
            (a_centavos(saldo), dni),
        )


class RepositorioRecargasSQLite:
    def __init__(self, conexion: sqlite3.Connection):
        self._conexion = conexion

    def registrar(self, recarga: Recarga) -> Recarga:
        cursor = self._conexion.execute(
            "INSERT INTO recargas (dni, monto_centavos, fecha_hora) VALUES (?, ?, ?)",
            (recarga.dni, a_centavos(recarga.monto), _escribir_fecha(recarga.fecha_hora)),
        )
        recarga = Recarga(
            id=cursor.lastrowid,
            dni=recarga.dni,
            monto=recarga.monto,
            fecha_hora=recarga.fecha_hora,
        )
        return recarga


class RepositorioViajesSQLite:
    def __init__(self, conexion: sqlite3.Connection):
        self._conexion = conexion

    def crear(self, viaje: Viaje) -> Viaje:
        cursor = self._conexion.execute(
            "INSERT INTO viajes (dni, turno_id, paso_subida, estado, fecha_subida) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                viaje.dni,
                viaje.turno_id,
                viaje.paso_subida,
                viaje.estado.value,
                _escribir_fecha(viaje.fecha_subida),
            ),
        )
        viaje.id = cursor.lastrowid
        return viaje

    def guardar(self, viaje: Viaje) -> None:
        self._conexion.execute(
            "UPDATE viajes SET paso_bajada = ?, tramos = ?, monto_centavos = ?, "
            "estado = ?, fecha_bajada = ? WHERE id = ?",
            (
                viaje.paso_bajada,
                viaje.tramos,
                a_centavos(viaje.monto),
                viaje.estado.value,
                _escribir_fecha(viaje.fecha_bajada),
                viaje.id,
            ),
        )

    def obtener_en_curso(self, dni: str) -> Viaje | None:
        fila = self._conexion.execute(
            "SELECT * FROM viajes WHERE dni = ? AND estado = 'EN_CURSO'", (dni,)
        ).fetchone()
        return _viaje_desde(fila) if fila else None

    def listar_en_curso(self, turno_id: int) -> Sequence[Viaje]:
        filas = self._conexion.execute(
            "SELECT * FROM viajes WHERE turno_id = ? AND estado = 'EN_CURSO' ORDER BY id",
            (turno_id,),
        ).fetchall()
        return [_viaje_desde(fila) for fila in filas]

    def listar_por_dni(self, dni: str) -> Sequence[Viaje]:
        filas = self._conexion.execute(
            "SELECT * FROM viajes WHERE dni = ? ORDER BY id", (dni,)
        ).fetchall()
        return [_viaje_desde(fila) for fila in filas]

    def listar_todos(self) -> Sequence[Viaje]:
        filas = self._conexion.execute(
            "SELECT * FROM viajes ORDER BY id"
        ).fetchall()
        return [_viaje_desde(fila) for fila in filas]


@dataclass(frozen=True)
class ContenedorRepositorios:
    turnos: RepositorioTurnosSQLite
    pasajeros: RepositorioPasajerosSQLite
    recargas: RepositorioRecargasSQLite
    viajes: RepositorioViajesSQLite


class RepositoriosSQLite:
    def __init__(self, ruta: Path = RUTA_DB):
        self.ruta = ruta
        inicializar(ruta)

    @contextmanager
    def transaccion(self) -> Iterator[ContenedorRepositorios]:
        with closing(conectar(self.ruta)) as conexion:
            conexion.execute("BEGIN IMMEDIATE")
            try:
                yield ContenedorRepositorios(
                    turnos=RepositorioTurnosSQLite(conexion),
                    pasajeros=RepositorioPasajerosSQLite(conexion),
                    recargas=RepositorioRecargasSQLite(conexion),
                    viajes=RepositorioViajesSQLite(conexion),
                )
            except BaseException:
                conexion.execute("ROLLBACK")
                raise
            else:
                conexion.execute("COMMIT")


def _turno_desde(fila: sqlite3.Row) -> Turno:
    return Turno(
        id=fila["id"],
        estado=EstadoTurno(fila["estado"]),
        paso_actual=fila["paso_actual"],
        fecha_inicio=datetime.fromisoformat(fila["fecha_inicio"]),
        fecha_fin=_leer_fecha(fila["fecha_fin"]),
        chofer=fila["chofer"],
        placa_bus=fila["placa_bus"],
        hora_fin_programada=_leer_hora(fila["hora_fin_programada"]),
    )


def _pasajero_desde(fila: sqlite3.Row) -> Pasajero:
    return Pasajero(
        dni=fila["dni"],
        saldo=desde_centavos(fila["saldo_centavos"]),
        nombres=fila["nombres"],
    )


def _viaje_desde(fila: sqlite3.Row) -> Viaje:
    return Viaje(
        id=fila["id"],
        dni=fila["dni"],
        turno_id=fila["turno_id"],
        paso_subida=fila["paso_subida"],
        estado=EstadoViaje(fila["estado"]),
        fecha_subida=datetime.fromisoformat(fila["fecha_subida"]),
        paso_bajada=fila["paso_bajada"],
        tramos=fila["tramos"],
        monto=desde_centavos(fila["monto_centavos"]),
        fecha_bajada=_leer_fecha(fila["fecha_bajada"]),
    )
