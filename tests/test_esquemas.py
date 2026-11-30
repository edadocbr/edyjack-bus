from datetime import time
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.esquemas import (
    LectoraRequest,
    PasajeroCrearRequest,
    RecargaRequest,
    TurnoIniciarRequest,
    estado_turno_api,
    estado_viaje_api,
    estado_viaje_dominio,
)
from core.modelos import EstadoTurno, EstadoViaje


def test_mapeo_estados_turno():
    assert estado_turno_api(EstadoTurno.ABIERTO) == "ACTIVO"
    assert estado_turno_api(EstadoTurno.CERRADO) == "CERRADO"


def test_mapeo_estados_viaje_en_ambos_sentidos():
    assert estado_viaje_api(EstadoViaje.CERRADO) == "COMPLETADO"
    assert estado_viaje_dominio("COMPLETADO") is EstadoViaje.CERRADO
    assert estado_viaje_dominio("EN_CURSO") is EstadoViaje.EN_CURSO
    assert estado_viaje_api(EstadoViaje.CERRADO_PENALIDAD) == "CERRADO_PENALIDAD"
    assert (
        estado_viaje_dominio("CERRADO_PENALIDAD") is EstadoViaje.CERRADO_PENALIDAD
    )


def test_estado_viaje_desconocido_es_rechazado():
    with pytest.raises(ValueError):
        estado_viaje_dominio("CERRADO")


def test_modelos_aceptan_entradas_validas():
    pasajero = PasajeroCrearRequest(
        dni="12345678", nombres="Ana Peña", saldo_inicial=Decimal("3.00")
    )
    recarga = RecargaRequest(monto=Decimal("5.00"))
    turno = TurnoIniciarRequest(
        chofer="Carlos Ruiz", placa_bus="ABC-123", hora_fin_programada=time(20, 0)
    )
    lectora = LectoraRequest(dni="87654321")

    assert pasajero.dni == "12345678"
    assert pasajero.saldo_inicial == Decimal("3.00")
    assert recarga.monto == Decimal("5.00")
    assert turno.hora_fin_programada == time(20, 0)
    assert lectora.dni == "87654321"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"dni": "123", "nombres": "Ana"},
        {"dni": "12345678", "nombres": "   "},
        {"dni": "12345678", "nombres": "Ana", "saldo_inicial": Decimal("-1")},
    ],
)
def test_pasajero_crear_rechaza_entradas_invalidas(kwargs):
    with pytest.raises(ValidationError):
        PasajeroCrearRequest(**kwargs)


@pytest.mark.parametrize("monto", [Decimal("0"), Decimal("-1")])
def test_recarga_rechaza_montos_no_positivos(monto):
    with pytest.raises(ValidationError):
        RecargaRequest(monto=monto)


def test_turno_iniciar_rechaza_hora_invalida():
    with pytest.raises(ValidationError):
        TurnoIniciarRequest(
            chofer="Carlos Ruiz", placa_bus="ABC-123", hora_fin_programada="25:00"
        )
