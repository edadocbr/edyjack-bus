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
    )


def _registrar_con_saldo(pasajeros, saldo):
    pasajeros.registrar_pasajero("12345678")
    pasajeros.recargar_saldo("12345678", saldo)


def test_historial_de_viaje_cerrado_por_bajada(contexto):
    turnos, pasajeros, viajes = contexto
    turnos.abrir_turno()
    _registrar_con_saldo(pasajeros, Decimal("10.00"))
    turnos.avanzar_paso()
    viajes.subir_pasajero("12345678")
    for _ in range(6):
        turnos.avanzar_paso()
    viajes.bajar_pasajero("12345678")

    historial = viajes.historial("12345678")

    assert len(historial) == 1
    viaje = historial[0]
    assert viaje.dni == "12345678"
    assert viaje.turno_id == 1
    assert viaje.paso_subida == 2
    assert viaje.paso_bajada == 8
    assert viaje.tramos == 6
    assert viaje.monto == Decimal("1.00")
    assert viaje.estado is EstadoViaje.CERRADO


def test_historial_de_viaje_cerrado_por_penalidad(contexto):
    turnos, pasajeros, viajes = contexto
    turnos.abrir_turno()
    _registrar_con_saldo(pasajeros, Decimal("3.00"))
    viajes.subir_pasajero("12345678")
    turnos.cerrar_turno()

    historial = viajes.historial("12345678")

    assert len(historial) == 1
    viaje = historial[0]
    assert viaje.dni == "12345678"
    assert viaje.paso_subida == 1
    assert viaje.paso_bajada is None
    assert viaje.tramos is None
    assert viaje.monto == Decimal("3.00")
    assert viaje.estado is EstadoViaje.CERRADO_PENALIDAD
