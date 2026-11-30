from decimal import Decimal

from core.servicios import ServicioPasajeros


def _iniciar(cliente_api):
    return cliente_api.post(
        "/api/turnos/iniciar",
        json={
            "chofer": "Carlos",
            "placa_bus": "ABC-123",
            "hora_fin_programada": "20:00",
        },
    ).json()["turno"]["id"]


def _registrar(cliente_api, dni, saldo):
    ServicioPasajeros(cliente_api.app.state.proveedor).registrar_pasajero(
        dni, "Pasajero", Decimal(str(saldo))
    )


def test_subida_con_saldo_justo_no_descuenta(cliente_api):
    id_turno = _iniciar(cliente_api)
    _registrar(cliente_api, "12345678", "3.00")

    respuesta = cliente_api.post("/api/lectora/subida", json={"dni": "12345678"})

    assert respuesta.status_code == 201
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "EN_CURSO"
    assert cuerpo["turno_id"] == id_turno
    assert cuerpo["paso_subida"] == 1
    assert ServicioPasajeros(cliente_api.app.state.proveedor).consultar_saldo(
        "12345678"
    ) == Decimal("3.00")


def test_subida_rechazada_por_saldo(cliente_api):
    _iniciar(cliente_api)
    _registrar(cliente_api, "12345678", "2.99")

    respuesta = cliente_api.post("/api/lectora/subida", json={"dni": "12345678"})

    assert respuesta.status_code == 400
    assert respuesta.json()["motivo"] == "saldo_insuficiente"


def test_subida_rechazada_por_dni_no_registrado_o_viaje_previo(cliente_api):
    _iniciar(cliente_api)
    _registrar(cliente_api, "12345678", "10.00")
    assert cliente_api.post(
        "/api/lectora/subida", json={"dni": "12345678"}
    ).status_code == 201

    no_registrado = cliente_api.post(
        "/api/lectora/subida", json={"dni": "87654321"}
    )
    duplicado = cliente_api.post("/api/lectora/subida", json={"dni": "12345678"})

    assert no_registrado.status_code == 404
    assert no_registrado.json()["motivo"] == "pasajero_no_registrado"
    assert duplicado.status_code == 409
    assert duplicado.json()["motivo"] == "viaje_en_curso"


def test_subida_rechazada_sin_turno_activo(cliente_api):
    respuesta = cliente_api.post("/api/lectora/subida", json={"dni": "12345678"})
    assert respuesta.status_code == 404
    assert respuesta.json()["motivo"] == "turno_no_activo"


def test_bajada_tarifas_de_seis_y_veinticinco_tramos(cliente_api):
    id_turno = _iniciar(cliente_api)
    _registrar(cliente_api, "12345678", "10.00")
    _registrar(cliente_api, "87654321", "10.00")
    cliente_api.post("/api/lectora/subida", json={"dni": "12345678"})
    cliente_api.post("/api/lectora/subida", json={"dni": "87654321"})

    for _ in range(6):
        cliente_api.post(f"/api/turnos/{id_turno}/avanzar-paradero")
    seis = cliente_api.post("/api/lectora/bajada", json={"dni": "12345678"})
    assert seis.status_code == 200
    assert seis.json()["tramos"] == 6
    assert Decimal(str(seis.json()["monto"])) == Decimal("1.00")
    assert seis.json()["estado"] == "COMPLETADO"

    for _ in range(19):
        cliente_api.post(f"/api/turnos/{id_turno}/avanzar-paradero")
    veinticinco = cliente_api.post("/api/lectora/bajada", json={"dni": "87654321"})
    assert veinticinco.status_code == 200
    assert veinticinco.json()["tramos"] == 25
    assert Decimal(str(veinticinco.json()["monto"])) == Decimal("3.00")


def test_bajada_rechazada_sin_viaje_en_curso(cliente_api):
    _iniciar(cliente_api)
    _registrar(cliente_api, "12345678", "10.00")

    respuesta = cliente_api.post("/api/lectora/bajada", json={"dni": "12345678"})

    assert respuesta.status_code == 404
    assert respuesta.json()["motivo"] == "viaje_no_en_curso"
