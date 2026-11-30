from datetime import datetime, timezone
from decimal import Decimal

import pytest

from core.errores import SaldoInsuficiente, ViajeNoEncontrado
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


def _preparar(contexto, saldo=Decimal("10.00"), paso=1):
    turnos, pasajeros, viajes, proveedor = contexto
    turnos.abrir_turno()
    pasajeros.registrar_pasajero("12345678")
    pasajeros.recargar_saldo("12345678", saldo)
    if paso != 1:
        with proveedor.transaccion() as repos:
            turno = repos.turnos.obtener_abierto()
            turno.paso_actual = paso
            repos.turnos.guardar(turno)
    viajes.subir_pasajero("12345678")
    return turnos, pasajeros, viajes, proveedor


def _avanzar(turnos, cantidad):
    for _ in range(cantidad):
        turnos.avanzar_paso()


def test_bajada_cobra_un_sol_por_seis_tramos(contexto):
    turnos, pasajeros, viajes, proveedor = _preparar(contexto, paso=5)
    _avanzar(turnos, 6)

    viaje = viajes.bajar_pasajero("12345678")

    assert viaje.estado is EstadoViaje.CERRADO
    assert viaje.tramos == 6
    assert viaje.paso_bajada == 11
    assert viaje.monto == Decimal("1.00")
    assert pasajeros.consultar_saldo("12345678") == Decimal("9.00")
    with proveedor.transaccion() as repos:
        assert repos.viajes.obtener_en_curso("12345678") is None


def test_bajada_despues_de_giro_en_terminal_norte(contexto):
    turnos, pasajeros, viajes, _ = _preparar(contexto, paso=30)
    _avanzar(turnos, 5)

    viaje = viajes.bajar_pasajero("12345678")

    assert viaje.tramos == 5
    assert viaje.monto == Decimal("1.00")
    assert pasajeros.consultar_saldo("12345678") == Decimal("9.00")


def test_bajada_despues_de_giro_en_terminal_sur(contexto):
    turnos, pasajeros, viajes, _ = _preparar(contexto, paso=63)
    _avanzar(turnos, 1)

    viaje = viajes.bajar_pasajero("12345678")

    assert viaje.tramos == 1
    assert viaje.monto == Decimal("1.00")
    assert pasajeros.consultar_saldo("12345678") == Decimal("9.00")


def test_bajada_sin_avance_no_cobra(contexto):
    turnos, pasajeros, viajes, _ = _preparar(contexto)

    viaje = viajes.bajar_pasajero("12345678")

    assert viaje.tramos == 0
    assert viaje.monto == Decimal("0.00")
    assert pasajeros.consultar_saldo("12345678") == Decimal("10.00")


def test_bajada_sin_viaje_en_curso(contexto):
    turnos, _, viajes, _ = contexto
    turnos.abrir_turno()
    with pytest.raises(ViajeNoEncontrado):
        viajes.bajar_pasajero("12345678")


def test_bajada_con_saldo_insuficiente_para_la_tarifa(contexto):
    turnos, pasajeros, viajes, proveedor = _preparar(contexto, paso=5)
    _avanzar(turnos, 6)
    with proveedor.transaccion() as repos:
        repos.pasajeros.guardar_saldo("12345678", Decimal("0.50"))

    with pytest.raises(SaldoInsuficiente):
        viajes.bajar_pasajero("12345678")

    with proveedor.transaccion() as repos:
        assert repos.viajes.obtener_en_curso("12345678") is not None
        assert repos.pasajeros.obtener("12345678").saldo == Decimal("0.50")
