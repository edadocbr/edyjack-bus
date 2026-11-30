import re
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi import status

from core.servicios import ServicioPasajeros, ServicioTurno

RAIZ = Path(__file__).resolve().parents[1]


def test_control_turno_sin_turno(cliente_api):
    respuesta = cliente_api.get("/control-turno")

    assert respuesta.status_code == 200
    assert "Iniciar turno" in respuesta.text
    assert "No hay turno activo" in respuesta.text
    assert 'id="form-iniciar"' in respuesta.text
    assert len(re.findall(r'id="paradero-\d+"', respuesta.text)) == 32
    assert respuesta.text.count('"lat"') == 32
    assert respuesta.text.count('"lng"') == 32
    assert '"lat": -12.0846' in respuesta.text
    assert '"lat": -11.8689' in respuesta.text
    assert "formato HH:MM" in (RAIZ / "app/static/js/control-turno.js").read_text(encoding="utf-8")


def test_control_turno_con_turno_activo(cliente_api):
    proveedor = cliente_api.app.state.proveedor
    ServicioTurno(proveedor).abrir_turno("Carlos Ruiz", "ABC-123", "20:00")

    respuesta = cliente_api.get("/control-turno")

    assert respuesta.status_code == 200
    assert "Carlos Ruiz" in respuesta.text
    assert "ABC-123" in respuesta.text
    assert ">IDA<" in respuesta.text
    assert ">1<" in respuesta.text
    assert "1 · Av. La Paz / Costanera" in respuesta.text
    assert "Avanzar al Siguiente Paradero" in respuesta.text


def test_hora_invalida_devuelve_422(cliente_api):
    respuesta = cliente_api.post(
        "/api/turnos/iniciar",
        json={"chofer": "Carlos", "placa_bus": "ABC-123", "hora_fin_programada": "25:70"},
    )

    assert respuesta.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_transiciones_de_recorrido(cliente_api):
    proveedor = cliente_api.app.state.proveedor
    ServicioTurno(proveedor).abrir_turno("Carlos", "ABC-123", "20:00")
    id_turno = ServicioTurno(proveedor).consultar_turno().turno.id

    for _ in range(31):
        estado = cliente_api.post(f"/api/turnos/{id_turno}/avanzar-paradero").json()["turno"]
    assert estado["paso_actual"] == 32
    assert estado["paradero"]["numero"] == 32
    assert estado["modalidad"] == "IDA"

    estado = cliente_api.post(f"/api/turnos/{id_turno}/avanzar-paradero").json()["turno"]
    assert estado["paso_actual"] == 33
    assert estado["paradero"]["numero"] == 31
    assert estado["modalidad"] == "VUELTA"

    for _ in range(30):
        cliente_api.post(f"/api/turnos/{id_turno}/avanzar-paradero")
    estado = cliente_api.post(f"/api/turnos/{id_turno}/avanzar-paradero").json()["turno"]
    assert estado["paso_actual"] == 64
    assert estado["paradero"]["numero"] == 2
    assert estado["modalidad"] == "IDA"


@pytest.mark.parametrize(
    ("cantidad_evasores", "penalidad_total", "saldo_esperado"),
    [(2, "6.00", "7.00"), (0, "0.00", "10.00")],
)
def test_finalizar_con_y_sin_evasores(
    cliente_api, cantidad_evasores, penalidad_total, saldo_esperado
):
    proveedor = cliente_api.app.state.proveedor
    ServicioPasajeros(proveedor).registrar_pasajero("11111111", "Ana Peña", Decimal("10.00"))
    ServicioPasajeros(proveedor).registrar_pasajero("22222222", "Luis Ruiz", Decimal("10.00"))
    ServicioTurno(proveedor).abrir_turno("Carlos", "ABC-123", "20:00")
    id_turno = ServicioTurno(proveedor).consultar_turno().turno.id
    for dni in ["11111111", "22222222"][:cantidad_evasores]:
        cliente_api.post("/api/lectora/subida", json={"dni": dni})

    respuesta = cliente_api.post(f"/api/turnos/{id_turno}/finalizar")

    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["viajes_penalizados"] == cantidad_evasores
    assert datos["turno"]["estado"] == "CERRADO"
    penalidad = Decimal(penalidad_total)
    assert penalidad == Decimal("3.00") * cantidad_evasores
    for dni in ["11111111", "22222222"]:
        saldo = cliente_api.get(f"/api/pasajeros/{dni}").json()["saldo"]
        assert saldo == saldo_esperado
