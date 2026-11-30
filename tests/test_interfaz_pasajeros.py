from decimal import Decimal

import pytest
from fastapi import status

from core.servicios import ServicioPasajeros, ServicioTurno


def test_render_de_la_vista_de_pasajeros(cliente_api):
    respuesta = cliente_api.get("/pasajeros")

    assert respuesta.status_code == 200
    assert 'id="form-pasajero"' in respuesta.text
    assert 'id="modal-recarga"' in respuesta.text
    for filtro in ("TODOS", "EN_CURSO", "COMPLETADO", "CERRADO_PENALIDAD"):
        assert f'value="{filtro}"' in respuesta.text
    assert 'value="TODOS" selected' in respuesta.text


def test_alta_correcta_y_dni_duplicado(cliente_api):
    correcta = cliente_api.post(
        "/api/pasajeros",
        json={"dni": "11111111", "nombres": "Ana Peña", "saldo_inicial": "10.00"},
    )
    duplicada = cliente_api.post(
        "/api/pasajeros",
        json={"dni": "11111111", "nombres": "Otro Nombre", "saldo_inicial": "0.00"},
    )

    assert correcta.status_code == status.HTTP_201_CREATED
    assert correcta.json()["saldo"] == "10.00"
    assert duplicada.status_code == status.HTTP_409_CONFLICT
    assert duplicada.json()["motivo"] == "pasajero_ya_registrado"


def test_recarga_actualiza_saldo_y_rechaza_monto_cero(cliente_api):
    proveedor = cliente_api.app.state.proveedor
    ServicioPasajeros(proveedor).registrar_pasajero("11111111", "Ana Peña", Decimal("10.00"))

    recarga = cliente_api.post(
        "/api/pasajeros/11111111/recargar", json={"monto": "5.50"}
    )
    cero = cliente_api.post(
        "/api/pasajeros/11111111/recargar", json={"monto": "0"}
    )

    assert recarga.status_code == status.HTTP_201_CREATED
    assert recarga.json()["monto"] == "5.50"
    assert cliente_api.get("/api/pasajeros/11111111").json()["saldo"] == "15.50"
    assert cero.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert cliente_api.get("/api/pasajeros/11111111").json()["saldo"] == "15.50"


def test_badge_en_curso_y_filtros_de_historial(cliente_api):
    proveedor = cliente_api.app.state.proveedor
    ServicioPasajeros(proveedor).registrar_pasajero("11111111", "Ana Peña", Decimal("10.00"))
    ServicioPasajeros(proveedor).registrar_pasajero("22222222", "Luis Ruiz", Decimal("10.00"))
    ServicioTurno(proveedor).abrir_turno("Carlos", "ABC-123", "20:00")
    id_turno = ServicioTurno(proveedor).consultar_turno().turno.id
    cliente_api.post("/api/lectora/subida", json={"dni": "11111111"})
    for _ in range(3):
        ServicioTurno(proveedor).avanzar_paso()
    cliente_api.post("/api/lectora/bajada", json={"dni": "11111111"})
    cliente_api.post("/api/lectora/subida", json={"dni": "22222222"})
    en_curso = cliente_api.get("/api/pasajeros").json()
    assert any(p["dni"] == "22222222" and p["en_curso"] is True for p in en_curso)
    cliente_api.post(f"/api/turnos/{id_turno}/finalizar")

    lista = cliente_api.get("/api/pasajeros").json()
    assert any(p["dni"] == "22222222" and p["en_curso"] is False for p in lista)

    def viajes_de(filtro):
        url = "/api/viajes" if filtro == "TODOS" else f"/api/viajes?estado={filtro}"
        return cliente_api.get(url).json()

    estados = {
        filtro: [viaje["estado"] for viaje in viajes_de(filtro)]
        for filtro in ("TODOS", "EN_CURSO", "COMPLETADO", "CERRADO_PENALIDAD")
    }
    assert sorted(estados["TODOS"]) == ["CERRADO_PENALIDAD", "COMPLETADO"]
    assert estados["EN_CURSO"] == []
    assert estados["COMPLETADO"] == ["COMPLETADO"]
    assert estados["CERRADO_PENALIDAD"] == ["CERRADO_PENALIDAD"]
