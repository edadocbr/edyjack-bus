from decimal import Decimal

from core.servicios import ServicioPasajeros


def test_flujo_completo_con_eventos_y_saldos(cliente_api):
    with cliente_api.websocket_connect("/ws/bus") as websocket:
        assert websocket.receive_json()["tipo"] == "estado_actual"

        registro = cliente_api.post(
            "/api/pasajeros",
            json={"dni": "12345678", "nombres": "Ana Peña", "saldo_inicial": 20.0},
        )
        assert registro.status_code == 201

        inicio = cliente_api.post(
            "/api/turnos/iniciar",
            json={
                "chofer": "Carlos Ruiz",
                "placa_bus": "ABC-123",
                "hora_fin_programada": "20:00",
            },
        )
        id_turno = inicio.json()["turno"]["id"]
        assert websocket.receive_json()["tipo"] == "turno_iniciado"

        subida = cliente_api.post("/api/lectora/subida", json={"dni": "12345678"})
        assert subida.status_code == 201
        assert websocket.receive_json()["tipo"] == "subida_registrada"
        assert ServicioPasajeros(cliente_api.app.state.proveedor).consultar_saldo(
            "12345678"
        ) == Decimal("20.00")

        for _ in range(6):
            avance = cliente_api.post(f"/api/turnos/{id_turno}/avanzar-paradero")
            assert avance.status_code == 200
            evento = websocket.receive_json()
            assert evento["tipo"] == "paradero_actualizado"
        assert evento["datos"]["turno"]["paso_actual"] == 7

        bajada = cliente_api.post("/api/lectora/bajada", json={"dni": "12345678"})
        assert bajada.status_code == 200
        assert Decimal(str(bajada.json()["monto"])) == Decimal("1.00")
        assert bajada.json()["estado"] == "COMPLETADO"
        assert websocket.receive_json()["tipo"] == "bajada_registrada"

        cierre = cliente_api.post(f"/api/turnos/{id_turno}/finalizar")
        evento = websocket.receive_json()
        assert cierre.json()["viajes_penalizados"] == 0
        assert evento["tipo"] == "turno_finalizado"
        assert evento["datos"]["turno"]["estado"] == "CERRADO"

    detalle = cliente_api.get("/api/pasajeros/12345678").json()
    viajes = cliente_api.get("/api/viajes").json()
    assert Decimal(str(detalle["saldo"])) == Decimal("19.00")
    assert len(viajes) == 1
    assert viajes[0]["estado"] == "COMPLETADO"
    assert viajes[0]["tramos"] == 6
