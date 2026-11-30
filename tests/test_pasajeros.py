import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal

import pytest

from core.errores import (
    DniInvalido,
    MontoInvalido,
    PasajeroNoEncontrado,
    PasajeroYaExistente,
)
from core.modelos import Pasajero
from core.servicios import ServicioPasajeros
from data.db import conectar
from data.repositorios import RepositoriosSQLite

AHORA = datetime.now(timezone.utc)


@pytest.fixture
def contexto(tmp_path):
    ruta = tmp_path / "buses.db"
    proveedor = RepositoriosSQLite(ruta)
    return ServicioPasajeros(proveedor, lambda: AHORA), proveedor, ruta


def test_registro_valido(contexto):
    servicio, _, _ = contexto
    assert servicio.registrar_pasajero("12345678").dni == "12345678"


@pytest.mark.parametrize("dni", ["1234567", "123456789"])
def test_dni_con_longitud_incorrecta(contexto, dni):
    servicio, _, _ = contexto
    with pytest.raises(DniInvalido):
        servicio.registrar_pasajero(dni)


@pytest.mark.parametrize("dni", ["1234567a", "abcdefgh", "1234 678"])
def test_dni_con_caracteres_no_numericos(contexto, dni):
    servicio, _, _ = contexto
    with pytest.raises(DniInvalido):
        servicio.registrar_pasajero(dni)


def test_dni_duplicado_no_modifica_al_pasajero(contexto):
    servicio, proveedor, _ = contexto
    servicio.registrar_pasajero("12345678")
    servicio.recargar_saldo("12345678", Decimal("10.00"))
    with pytest.raises(PasajeroYaExistente):
        servicio.registrar_pasajero("12345678")
    with proveedor.transaccion() as repos:
        assert repos.pasajeros.obtener("12345678").saldo == Decimal("10.00")


def test_saldo_inicial_cero(contexto):
    servicio, _, _ = contexto
    servicio.registrar_pasajero("87654321")
    assert servicio.consultar_saldo("87654321") == Decimal("0.00")


def test_recargas_acumulativas(contexto):
    servicio, _, ruta = contexto
    servicio.registrar_pasajero("12345678")
    servicio.recargar_saldo("12345678", Decimal("10.00"))
    recarga = servicio.recargar_saldo("12345678", Decimal("5.50"))
    assert servicio.consultar_saldo("12345678") == Decimal("15.50")
    assert recarga.monto == Decimal("5.50")
    assert recarga.fecha_hora == AHORA
    with closing(conectar(ruta)) as conexion:
        total = conexion.execute(
            "SELECT COUNT(*) FROM recargas WHERE dni = '12345678'"
        ).fetchone()[0]
    assert total == 2


@pytest.mark.parametrize("monto", [Decimal("0"), Decimal("-1.00")])
def test_monto_de_recarga_invalido(contexto, monto):
    servicio, proveedor, _ = contexto
    servicio.registrar_pasajero("12345678")
    with pytest.raises(MontoInvalido):
        servicio.recargar_saldo("12345678", monto)
    with proveedor.transaccion() as repos:
        assert repos.pasajeros.obtener("12345678").saldo == Decimal("0.00")


def test_recarga_a_dni_no_registrado(contexto):
    servicio, _, _ = contexto
    with pytest.raises(PasajeroNoEncontrado):
        servicio.recargar_saldo("12345678", Decimal("10.00"))


def test_descuento_mayor_al_saldo_es_rechazado(contexto):
    _, proveedor, _ = contexto
    with proveedor.transaccion() as repos:
        repos.pasajeros.crear(Pasajero("12345678", Decimal("1.00")))
    with proveedor.transaccion() as repos, pytest.raises(sqlite3.IntegrityError):
        repos.pasajeros.guardar_saldo("12345678", Decimal("-2.00"))
    with proveedor.transaccion() as repos:
        assert repos.pasajeros.obtener("12345678").saldo == Decimal("1.00")
