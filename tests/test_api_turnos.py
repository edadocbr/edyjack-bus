from decimal import Decimal

from core.servicios import ServicioPasajeros, ServicioViajes


def test_iniciar_turno_devuelve_estado_operativo(cliente_api):
    respuesta = cliente_api.post(
        "/api/turnos/iniciar",
        json={
            "chofer": "Carlos Ruiz",
            "placa_bus": "ABC-123",
            "hora_fin_programada": "20:00",
        },
    )

    assert respuesta.status_code == 201
    turno = respuesta.json()["turno"]
    assert turno["estado"] == "ACTIVO"
    assert turno["chofer"] == "Carlos Ruiz"
    assert turno["placa_bus"] == "ABC-123"
    assert turno["hora_fin_programada"] == "20:00"
    assert turno["paso_actual"] == 1
    assert turno["paradero"]["numero"] == 1
    assert turno["modalidad"] == "IDA"


def test_iniciar_rechaza_duplicado_y_hora_invalida(cliente_api):
    datos = {
        "chofer": "Carlos Ruiz",
        "placa_bus": "ABC-123",
        "hora_fin_programada": "20:00",
    }
    assert cliente_api.post("/api/turnos/iniciar", json=datos).status_code == 201

    duplicado = cliente_api.post("/api/turnos/iniciar", json=datos)
    invalido = cliente_api.post(
        "/api/turnos/iniciar",
        json={**datos, "hora_fin_programada": "25:00"},
    )

    assert duplicado.status_code == 409
    assert invalido.status_code == 422


def test_consultar_activo_con_pasajeros_a_bordo(cliente_api):
    proveedor = cliente_api.app.state.proveedor
    id_turno = cliente_api.post(
        "/api/turnos/iniciar",
        json={
            "chofer": "Carlos",
            "placa_bus": "ABC-123",
            "hora_fin_programada": "20:00",
        },
    ).json()["turno"]["id"]
    pasajeros = ServicioPasajeros(proveedor)
    for dni in ("12345678", "87654321"):
        pasajeros.registrar_pasajero(dni, "Pasajero", Decimal("10.00"))
        ServicioViajes(proveedor).subir_pasajero(dni)
    for _ in range(4):
        cliente_api.post(f"/api/turnos/{id_turno}/avanzar-paradero")

    respuesta = cliente_api.get("/api/turnos/activo")

    assert respuesta.status_code == 200
    turno = respuesta.json()["turno"]
    assert turno["paso_actual"] == 5
    assert turno["paradero"]["numero"] == 5
    assert turno["modalidad"] == "IDA"
    assert {p["dni"] for p in turno["pasajeros_a_bordo"]} == {
        "12345678",
        "87654321",
    }


def test_giros_en_extremos(cliente_api):
    proveedor = cliente_api.app.state.proveedor
    cliente_api.post(
        "/api/turnos/iniciar",
        json={
            "chofer": "Carlos",
            "placa_bus": "ABC-123",
            "hora_fin_programada": "20:00",
        },
    )
    with proveedor.transaccion() as repos:
        turno = repos.turnos.obtener_abierto()
        turno.paso_actual = 32
        repos.turnos.guardar(turno)
        id_turno = turno.id

    norte = cliente_api.post(f"/api/turnos/{id_turno}/avanzar-paradero").json()["turno"]
    assert (norte["paso_actual"], norte["paradero"]["numero"], norte["modalidad"]) == (
        33,
        31,
        "VUELTA",
    )

    with proveedor.transaccion() as repos:
        turno = repos.turnos.obtener_abierto()
        turno.paso_actual = 63
        repos.turnos.guardar(turno)

    sur = cliente_api.post(f"/api/turnos/{id_turno}/avanzar-paradero").json()["turno"]
    assert (sur["paso_actual"], sur["paradero"]["numero"], sur["modalidad"]) == (
        64,
        2,
        "IDA",
    )


def test_avanzar_con_id_ajeno_es_rechazado(cliente_api):
    cliente_api.post(
        "/api/turnos/iniciar",
        json={
            "chofer": "Carlos",
            "placa_bus": "ABC-123",
            "hora_fin_programada": "20:00",
        },
    )

    respuesta = cliente_api.post("/api/turnos/999/avanzar-paradero")

    assert respuesta.status_code == 404
    assert cliente_api.get("/api/turnos/activo").json()["turno"]["paso_actual"] == 1


def test_finalizar_reporta_viajes_penalizados(cliente_api):
    proveedor = cliente_api.app.state.proveedor
    id_turno = cliente_api.post(
        "/api/turnos/iniciar",
        json={
            "chofer": "Carlos",
            "placa_bus": "ABC-123",
            "hora_fin_programada": "20:00",
        },
    ).json()["turno"]["id"]
    pasajeros = ServicioPasajeros(proveedor)
    for dni in ("12345678", "87654321"):
        pasajeros.registrar_pasajero(dni, "Pasajero", Decimal("10.00"))
        ServicioViajes(proveedor).subir_pasajero(dni)

    respuesta = cliente_api.post(f"/api/turnos/{id_turno}/finalizar")

    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["viajes_penalizados"] == 2
    assert cuerpo["turno"]["estado"] == "CERRADO"
    with proveedor.transaccion() as repos:
        assert repos.turnos.obtener_abierto() is None
    assert cliente_api.get("/api/turnos/activo").status_code == 404
