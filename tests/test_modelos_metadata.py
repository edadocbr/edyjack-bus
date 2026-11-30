from datetime import datetime, time, timezone
from decimal import Decimal

import pytest

from core.errores import HoraFinInvalida, NombresInvalidos
from core.modelos import (
    EstadoTurno,
    Pasajero,
    Turno,
    validar_hora_fin,
    validar_nombres,
)

AHORA = datetime.now(timezone.utc)


def test_turno_admite_metadata_con_valores_por_defecto():
    turno = Turno(0, EstadoTurno.ABIERTO, 1, AHORA)
    assert turno.chofer == ""
    assert turno.placa_bus == ""
    assert turno.hora_fin_programada is None


def test_turno_conserva_metadata():
    turno = Turno(
        0,
        EstadoTurno.ABIERTO,
        1,
        AHORA,
        chofer="Carlos Ruiz",
        placa_bus="ABC-123",
        hora_fin_programada=time(20, 0),
    )
    assert turno.chofer == "Carlos Ruiz"
    assert turno.placa_bus == "ABC-123"
    assert turno.hora_fin_programada == time(20, 0)


def test_pasajero_admite_nombres_con_valor_por_defecto():
    pasajero = Pasajero("12345678", Decimal("10.00"))
    assert pasajero.nombres == ""


@pytest.mark.parametrize("valor", ["20:00", time(20, 0), None])
def test_validar_hora_fin_acepta_valores_validos(valor):
    assert validar_hora_fin(valor) == (time(20, 0) if valor is not None else None)


@pytest.mark.parametrize("valor", ["25:00", "20:60", "8:00", "20:00:00", 2000])
def test_validar_hora_fin_rechaza_valores_invalidos(valor):
    with pytest.raises(HoraFinInvalida):
        validar_hora_fin(valor)


def test_validar_nombres_acepta_texto_no_vacio():
    assert validar_nombres("  Ana Peña  ") == "Ana Peña"


@pytest.mark.parametrize("valor", ["", "   "])
def test_validar_nombres_rechaza_texto_vacio(valor):
    with pytest.raises(NombresInvalidos):
        validar_nombres(valor)
