import sqlite3
from datetime import datetime, timezone
from decimal import Decimal

import pytest

from core.modelos import EstadoTurno, EstadoViaje, Pasajero, Recarga, Turno, Viaje
from data.repositorios import RepositoriosSQLite

AHORA = datetime.now(timezone.utc)


@pytest.fixture
def proveedor(tmp_path):
    return RepositoriosSQLite(tmp_path / "buses.db")


def test_persistencia_round_trip(proveedor):
    with proveedor.transaccion() as repos:
        turno = repos.turnos.crear(
            Turno(0, EstadoTurno.ABIERTO, 1, AHORA)
        )
        repos.pasajeros.crear(Pasajero("12345678", Decimal("10.00")))
        recarga = repos.recargas.registrar(
            Recarga(0, "12345678", Decimal("5.50"), AHORA)
        )
        viaje = repos.viajes.crear(
            Viaje(0, "12345678", turno.id, 3, EstadoViaje.EN_CURSO, AHORA)
        )

    with proveedor.transaccion() as repos:
        assert repos.turnos.obtener_abierto().paso_actual == 1
        assert repos.pasajeros.obtener("12345678").saldo == Decimal("10.00")
        assert repos.viajes.obtener_en_curso("12345678").paso_subida == 3
        assert repos.viajes.listar_en_curso(turno.id)[0].id == viaje.id
        assert repos.viajes.listar_por_dni("12345678")[0].id == viaje.id
        assert recarga.id > 0


def test_actualizacion_de_viaje_persiste_estado_y_monto(proveedor):
    with proveedor.transaccion() as repos:
        turno = repos.turnos.crear(Turno(0, EstadoTurno.ABIERTO, 1, AHORA))
        repos.pasajeros.crear(Pasajero("12345678", Decimal("10.00")))
        viaje = repos.viajes.crear(
            Viaje(0, "12345678", turno.id, 5, EstadoViaje.EN_CURSO, AHORA)
        )
        viaje.paso_bajada = 11
        viaje.tramos = 6
        viaje.monto = Decimal("1.00")
        viaje.estado = EstadoViaje.CERRADO
        viaje.fecha_bajada = AHORA
        repos.viajes.guardar(viaje)

    with proveedor.transaccion() as repos:
        guardado = repos.viajes.listar_por_dni("12345678")[0]
        assert guardado.estado is EstadoViaje.CERRADO
        assert guardado.tramos == 6
        assert guardado.monto == Decimal("1.00")


def test_saldo_negativo_es_rechazado_por_la_base(proveedor):
    with proveedor.transaccion() as repos:
        repos.pasajeros.crear(Pasajero("12345678", Decimal("1.00")))

    with proveedor.transaccion() as repos, pytest.raises(sqlite3.IntegrityError):
        repos.pasajeros.guardar_saldo("12345678", Decimal("-1.00"))

    with proveedor.transaccion() as repos:
        assert repos.pasajeros.obtener("12345678").saldo == Decimal("1.00")


def test_transaccion_revierte_cambios_ante_error(proveedor):
    class ErrorPrueba(Exception):
        pass

    with pytest.raises(ErrorPrueba):
        with proveedor.transaccion() as repos:
            repos.pasajeros.crear(Pasajero("12345678", Decimal("5.00")))
            raise ErrorPrueba()

    with proveedor.transaccion() as repos:
        assert repos.pasajeros.obtener("12345678") is None
