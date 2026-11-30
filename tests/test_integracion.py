from datetime import datetime, timezone
from decimal import Decimal

import pytest

from core.errores import TurnoNoAbierto
from core.modelos import EstadoTurno, EstadoViaje
from core.servicios import ServicioPasajeros, ServicioTurno, ServicioViajes
from core.ruta import modalidad_de_paso, paradero_de_paso
from data.repositorios import RepositoriosSQLite

AHORA = datetime.now(timezone.utc)


def recorrido_completo(proveedor):
    turnos = ServicioTurno(proveedor, lambda: AHORA)
    pasajeros = ServicioPasajeros(proveedor, lambda: AHORA)
    viajes = ServicioViajes(proveedor, lambda: AHORA)

    turnos.abrir_turno()
    for dni, saldo in (("11111111", "10.00"), ("22222222", "3.00")):
        pasajeros.registrar_pasajero(dni)
        pasajeros.recargar_saldo(dni, Decimal(saldo))

    for _ in range(31):
        turnos.avanzar_paso()
    assert turnos.consultar_turno().turno.paso_actual == 32
    assert paradero_de_paso(32).numero == 32

    viaje_a = viajes.subir_pasajero("11111111")
    assert viaje_a.paso_subida == 32

    for _ in range(5):
        turnos.avanzar_paso()
    assert modalidad_de_paso(turnos.consultar_turno().turno.paso_actual).value == "VUELTA"

    viaje_a = viajes.bajar_pasajero("11111111")
    viajes.subir_pasajero("22222222")

    for _ in range(27):
        turnos.avanzar_paso()
    assert turnos.consultar_turno().turno.paso_actual == 64
    assert paradero_de_paso(64).numero == 2

    turno = turnos.cerrar_turno()
    with pytest.raises(TurnoNoAbierto):
        turnos.avanzar_paso()

    return {
        "turno": turno,
        "saldo_a": pasajeros.consultar_saldo("11111111"),
        "saldo_b": pasajeros.consultar_saldo("22222222"),
        "viaje_a": viajes.historial("11111111")[0],
        "viaje_b": viajes.historial("22222222")[0],
    }


def test_recorrido_integral_con_dos_pasajeros(tmp_path):
    resultado = recorrido_completo(RepositoriosSQLite(tmp_path / "buses.db"))

    assert resultado["turno"].estado is EstadoTurno.CERRADO
    assert resultado["saldo_a"] == Decimal("9.00")
    assert resultado["saldo_b"] == Decimal("0.00")
    assert resultado["viaje_a"].estado is EstadoViaje.CERRADO
    assert resultado["viaje_a"].tramos == 5
    assert resultado["viaje_a"].monto == Decimal("1.00")
    assert resultado["viaje_b"].estado is EstadoViaje.CERRADO_PENALIDAD
    assert resultado["viaje_b"].monto == Decimal("3.00")
