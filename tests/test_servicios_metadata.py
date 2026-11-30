import sqlite3
from datetime import datetime, time, timezone
from decimal import Decimal

import pytest

from core.errores import HoraFinInvalida, MontoInvalido, NombresInvalidos
from core.servicios import ServicioPasajeros, ServicioTurno
from data.repositorios import RepositoriosSQLite

AHORA = datetime.now(timezone.utc)


def _conteo_recargas(ruta) -> int:
    with sqlite3.connect(ruta) as conexion:
        return conexion.execute("SELECT COUNT(*) FROM recargas").fetchone()[0]


def test_registro_con_saldo_inicial_crea_recarga(tmp_path):
    ruta = tmp_path / "bus.db"
    servicio = ServicioPasajeros(RepositoriosSQLite(ruta), reloj=lambda: AHORA)

    pasajero = servicio.registrar_pasajero(
        "12345678", "Ana Peña", Decimal("12.50")
    )

    assert pasajero.nombres == "Ana Peña"
    assert servicio.consultar_saldo("12345678") == Decimal("12.50")
    assert _conteo_recargas(ruta) == 1


def test_registro_sin_saldo_inicial_no_crea_recarga(tmp_path):
    ruta = tmp_path / "bus.db"
    servicio = ServicioPasajeros(RepositoriosSQLite(ruta), reloj=lambda: AHORA)

    pasajero = servicio.registrar_pasajero("12345678", "Ana Peña")

    assert pasajero.saldo == Decimal("0.00")
    assert _conteo_recargas(ruta) == 0


def test_registro_rechaza_nombres_vacios(tmp_path):
    servicio = ServicioPasajeros(
        RepositoriosSQLite(tmp_path / "bus.db"), reloj=lambda: AHORA
    )

    with pytest.raises(NombresInvalidos):
        servicio.registrar_pasajero("12345678", "")


def test_registro_rechaza_saldo_inicial_negativo(tmp_path):
    servicio = ServicioPasajeros(
        RepositoriosSQLite(tmp_path / "bus.db"), reloj=lambda: AHORA
    )

    with pytest.raises(MontoInvalido):
        servicio.registrar_pasajero("12345678", "Ana Peña", Decimal("-0.01"))


def test_abrir_turno_persiste_metadata(tmp_path):
    servicio = ServicioTurno(
        RepositoriosSQLite(tmp_path / "bus.db"), reloj=lambda: AHORA
    )

    turno = servicio.abrir_turno(
        "Carlos Ruiz", "ABC-123", "20:00"
    )

    assert turno.chofer == "Carlos Ruiz"
    assert turno.placa_bus == "ABC-123"
    assert turno.hora_fin_programada == time(20, 0)
    assert servicio.consultar_turno().turno == turno


def test_abrir_turno_rechaza_hora_invalida(tmp_path):
    servicio = ServicioTurno(
        RepositoriosSQLite(tmp_path / "bus.db"), reloj=lambda: AHORA
    )

    with pytest.raises(HoraFinInvalida):
        servicio.abrir_turno("Carlos Ruiz", "ABC-123", "25:00")
