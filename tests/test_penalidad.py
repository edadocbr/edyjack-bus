from datetime import datetime, timezone
from decimal import Decimal

import pytest

from core.modelos import EstadoViaje
from core.servicios import ServicioPasajeros, ServicioTurno, ServicioViajes
from data.repositorios import RepositoriosSQLite

AHORA = datetime.now(timezone.utc)


@pytest.fixture
def contexto(tmp_path):
    proveedor = RepositoriosSQLite(tmp_path / "buses.db")
    return (
        ServicioTurno(proveedor, lambda: AHORA),
        ServicioPasajeros(proveedor, lambda: AHORA),
        ServicioViajes(proveedor, lambda: AHORA),
        proveedor,
    )


def _pasajero_con_viaje(contexto, dni, saldo, tramos=0):
    turnos, pasajeros, viajes, _ = contexto
    pasajeros.registrar_pasajero(dni)
    pasajeros.recargar_saldo(dni, saldo)
    viaje = viajes.subir_pasajero(dni)
    for _ in range(tramos):
        turnos.avanzar_paso()
    return viaje


def test_cierre_penaliza_dos_viajes_en_curso(contexto):
    turnos, pasajeros, viajes, proveedor = contexto
    turnos.abrir_turno()
    primero = _pasajero_con_viaje(contexto, "12345678", Decimal("10.00"))
    segundo = _pasajero_con_viaje(contexto, "87654321", Decimal("10.00"))

    turnos.cerrar_turno()

    with proveedor.transaccion() as repos:
        for dni, viaje in (("12345678", primero), ("87654321", segundo)):
            guardado = repos.viajes.obtener_en_curso(dni)
            assert guardado is None
            historial = repos.viajes.listar_por_dni(dni)
            assert historial[0].estado is EstadoViaje.CERRADO_PENALIDAD
            assert historial[0].monto == Decimal("3.00")
            assert historial[0].tramos is None
            assert repos.pasajeros.obtener(dni).saldo == Decimal("7.00")


def test_cierre_sin_viajes_pendientes_no_genera_penalidad(contexto):
    turnos, pasajeros, _, proveedor = contexto
    turnos.abrir_turno()
    pasajeros.registrar_pasajero("12345678")
    pasajeros.recargar_saldo("12345678", Decimal("10.00"))

    turnos.cerrar_turno()

    assert pasajeros.consultar_saldo("12345678") == Decimal("10.00")
    with proveedor.transaccion() as repos:
        assert repos.viajes.listar_por_dni("12345678") == []


def test_penalidad_con_saldo_exacto(contexto):
    turnos, pasajeros, _, proveedor = contexto
    turnos.abrir_turno()
    _pasajero_con_viaje(contexto, "12345678", Decimal("3.00"))

    turnos.cerrar_turno()

    assert pasajeros.consultar_saldo("12345678") == Decimal("0.00")
    with proveedor.transaccion() as repos:
        assert repos.viajes.listar_por_dni("12345678")[0].estado is EstadoViaje.CERRADO_PENALIDAD


def test_penalidad_con_saldo_menor_al_minimo(contexto):
    turnos, pasajeros, _, proveedor = contexto
    turnos.abrir_turno()
    _pasajero_con_viaje(contexto, "12345678", Decimal("3.00"))
    with proveedor.transaccion() as repos:
        repos.pasajeros.guardar_saldo("12345678", Decimal("1.00"))

    turnos.cerrar_turno()

    assert pasajeros.consultar_saldo("12345678") == Decimal("0.00")
    with proveedor.transaccion() as repos:
        viaje = repos.viajes.listar_por_dni("12345678")[0]
        assert viaje.estado is EstadoViaje.CERRADO_PENALIDAD
        assert viaje.monto == Decimal("1.00")
    with proveedor.transaccion() as repos:
        assert repos.turnos.obtener_abierto() is None


def test_viajes_ya_cerrados_no_se_penalizan(contexto):
    turnos, pasajeros, viajes, proveedor = contexto
    turnos.abrir_turno()
    cerrado = _pasajero_con_viaje(contexto, "12345678", Decimal("10.00"))
    viajes.bajar_pasajero("12345678")
    pendiente = _pasajero_con_viaje(contexto, "87654321", Decimal("10.00"))

    turnos.cerrar_turno()

    with proveedor.transaccion() as repos:
        historial_cerrado = repos.viajes.listar_por_dni("12345678")
        assert historial_cerrado[0].estado is EstadoViaje.CERRADO
        assert historial_cerrado[0].monto == Decimal("0.00")
        assert historial_cerrado[0].id == cerrado.id
        historial_pendiente = repos.viajes.listar_por_dni("87654321")
        assert historial_pendiente[0].estado is EstadoViaje.CERRADO_PENALIDAD
        assert historial_pendiente[0].id == pendiente.id
    assert pasajeros.consultar_saldo("12345678") == Decimal("10.00")
    assert pasajeros.consultar_saldo("87654321") == Decimal("7.00")
