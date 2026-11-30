from datetime import datetime, timezone
from decimal import Decimal

import pytest

from core.errores import (
    PasajeroNoEncontrado,
    SaldoInsuficiente,
    TurnoNoAbierto,
    ViajeEnCursoExistente,
)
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


def _registrar(servicio_pasajeros, dni, saldo):
    servicio_pasajeros.registrar_pasajero(dni)
    if saldo > Decimal("0"):
        servicio_pasajeros.recargar_saldo(dni, saldo)


def test_subida_valida_no_cobra_y_toma_el_paso_del_turno(contexto):
    turnos, pasajeros, viajes, proveedor = contexto
    turnos.abrir_turno()
    for _ in range(4):
        turnos.avanzar_paso()
    _registrar(pasajeros, "12345678", Decimal("10.00"))

    viaje = viajes.subir_pasajero("12345678")

    assert viaje.estado is EstadoViaje.EN_CURSO
    assert viaje.paso_subida == 5
    assert pasajeros.consultar_saldo("12345678") == Decimal("10.00")
    with proveedor.transaccion() as repos:
        assert repos.viajes.obtener_en_curso("12345678").id == viaje.id


def test_subida_con_saldo_minimo(contexto):
    turnos, pasajeros, viajes, _ = contexto
    turnos.abrir_turno()
    _registrar(pasajeros, "12345678", Decimal("3.00"))
    viajes.subir_pasajero("12345678")
    assert pasajeros.consultar_saldo("12345678") == Decimal("3.00")


def test_subida_con_dni_no_registrado(contexto):
    turnos, _, viajes, proveedor = contexto
    turnos.abrir_turno()
    with pytest.raises(PasajeroNoEncontrado):
        viajes.subir_pasajero("12345678")
    with proveedor.transaccion() as repos:
        assert repos.viajes.obtener_en_curso("12345678") is None


def test_subida_con_viaje_en_curso_previo(contexto):
    turnos, pasajeros, viajes, proveedor = contexto
    turnos.abrir_turno()
    _registrar(pasajeros, "12345678", Decimal("10.00"))
    original = viajes.subir_pasajero("12345678")
    with pytest.raises(ViajeEnCursoExistente):
        viajes.subir_pasajero("12345678")
    with proveedor.transaccion() as repos:
        assert repos.viajes.obtener_en_curso("12345678").id == original.id


def test_subida_con_saldo_insuficiente(contexto):
    turnos, pasajeros, viajes, proveedor = contexto
    turnos.abrir_turno()
    _registrar(pasajeros, "12345678", Decimal("2.99"))
    with pytest.raises(SaldoInsuficiente):
        viajes.subir_pasajero("12345678")
    with proveedor.transaccion() as repos:
        assert repos.viajes.obtener_en_curso("12345678") is None


def test_subida_sin_turno_abierto(contexto):
    _, pasajeros, viajes, _ = contexto
    _registrar(pasajeros, "12345678", Decimal("10.00"))
    with pytest.raises(TurnoNoAbierto):
        viajes.subir_pasajero("12345678")
