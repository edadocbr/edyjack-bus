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


def _preparar(cliente_api):
    id_turno = _iniciar(cliente_api)
    pasajeros = ServicioPasajeros(cliente_api.app.state.proveedor)
    for dni in ("12345678", "87654321"):
        pasajeros.registrar_pasajero(dni, "Pasajero", Decimal("10.00"))
    cliente_api.post("/api/lectora/subida", json={"dni": "12345678"})
    cliente_api.post("/api/lectora/bajada", json={"dni": "12345678"})
    cliente_api.post("/api/lectora/subida", json={"dni": "87654321"})
    return id_turno


def test_listar_viajes_sin_filtros_y_por_turno(cliente_api):
    id_turno = _preparar(cliente_api)

    todos = cliente_api.get("/api/viajes")
    por_turno = cliente_api.get("/api/viajes", params={"turno_id": id_turno})

    assert todos.status_code == 200
    assert len(todos.json()) == 2
    assert len(por_turno.json()) == 2
    assert {v["estado"] for v in todos.json()} == {"COMPLETADO", "EN_CURSO"}


def test_listar_por_estado_traduciendo_completado(cliente_api):
    _preparar(cliente_api)

    completados = cliente_api.get("/api/viajes", params={"estado": "COMPLETADO"})
    en_curso = cliente_api.get("/api/viajes", params={"estado": "EN_CURSO"})

    assert [v["dni"] for v in completados.json()] == ["12345678"]
    assert [v["dni"] for v in en_curso.json()] == ["87654321"]


def test_listar_penalizados_y_combinacion_sin_resultados(cliente_api):
    id_turno = _preparar(cliente_api)

    cierre = cliente_api.post(f"/api/turnos/{id_turno}/finalizar")
    penalizados = cliente_api.get(
        "/api/viajes", params={"estado": "CERRADO_PENALIDAD"}
    )
    sin_resultados = cliente_api.get(
        "/api/viajes",
        params={
            "turno_id": id_turno,
            "dni": "87654321",
            "estado": "COMPLETADO",
        },
    )

    assert cierre.status_code == 200
    assert [v["dni"] for v in penalizados.json()] == ["87654321"]
    assert sin_resultados.json() == []


def test_filtro_estado_invalido_es_422(cliente_api):
    respuesta = cliente_api.get("/api/viajes", params={"estado": "CERRADO"})
    assert respuesta.status_code == 422
