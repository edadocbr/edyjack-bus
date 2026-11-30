from decimal import Decimal

from core.servicios import ServicioPasajeros


def test_eventos_del_ciclo_y_de_lectoras(cliente_api):
    proveedor = cliente_api.app.state.proveedor
    pasajeros = ServicioPasajeros(proveedor)
    pasajeros.registrar_pasajero("12345678", "Ana Peña", Decimal("10.00"))
    pasajeros.registrar_pasajero("87654321", "Luis Paz", Decimal("2.99"))

    with cliente_api.websocket_connect("/ws/bus") as websocket:
        assert websocket.receive_json()["tipo"] == "estado_actual"

        inicio = cliente_api.post(
            "/api/turnos/iniciar",
            json={
                "chofer": "Carlos",
                "placa_bus": "ABC-123",
                "hora_fin_programada": "20:00",
            },
        )
        id_turno = inicio.json()["turno"]["id"]
        mensaje = websocket.receive_json()
        assert mensaje["tipo"] == "turno_iniciado"
        assert mensaje["datos"]["turno"]["chofer"] == "Carlos"

        subida = cliente_api.post("/api/lectora/subida", json={"dni": "12345678"})
        mensaje = websocket.receive_json()
        assert subida.status_code == 201
        assert mensaje["tipo"] == "subida_registrada"
        assert mensaje["datos"]["paso_subida"] == 1

        rechazo_subida = cliente_api.post(
            "/api/lectora/subida", json={"dni": "87654321"}
        )
        mensaje = websocket.receive_json()
        assert rechazo_subida.status_code == 400
        assert mensaje["tipo"] == "subida_rechazada"
        assert mensaje["datos"]["motivo"] == "saldo_insuficiente"

        avance = cliente_api.post(f"/api/turnos/{id_turno}/avanzar-paradero")
        mensaje = websocket.receive_json()
        assert avance.status_code == 200
        assert mensaje["tipo"] == "paradero_actualizado"
        assert mensaje["datos"]["turno"]["paso_actual"] == 2

        bajada = cliente_api.post("/api/lectora/bajada", json={"dni": "12345678"})
        mensaje = websocket.receive_json()
        assert bajada.status_code == 200
        assert mensaje["tipo"] == "bajada_registrada"
        assert mensaje["datos"]["dni"] == "12345678"

        rechazo_bajada = cliente_api.post(
            "/api/lectora/bajada", json={"dni": "12345678"}
        )
        mensaje = websocket.receive_json()
        assert rechazo_bajada.status_code == 404
        assert mensaje["tipo"] == "bajada_rechazada"
        assert mensaje["datos"]["motivo"] == "viaje_no_en_curso"

        cierre = cliente_api.post(f"/api/turnos/{id_turno}/finalizar")
        mensaje = websocket.receive_json()
        assert cierre.status_code == 200
        assert mensaje["tipo"] == "turno_finalizado"
        assert mensaje["datos"]["turno"]["estado"] == "CERRADO"


def test_subida_y_bajada_llegan_a_dos_clientes(cliente_api):
    proveedor = cliente_api.app.state.proveedor
    pasajeros = ServicioPasajeros(proveedor)
    pasajeros.registrar_pasajero("12345678", "Ana Peña", Decimal("10.00"))
    pasajeros.registrar_pasajero("87654321", "Luis Paz", Decimal("10.00"))

    with (
        cliente_api.websocket_connect("/ws/bus") as primero,
        cliente_api.websocket_connect("/ws/bus") as segundo,
    ):
        for cliente in (primero, segundo):
            assert cliente.receive_json()["tipo"] == "estado_actual"

        cliente_api.post(
            "/api/turnos/iniciar",
            json={
                "chofer": "Carlos",
                "placa_bus": "ABC-123",
                "hora_fin_programada": "20:00",
            },
        )
        for cliente in (primero, segundo):
            assert cliente.receive_json()["tipo"] == "turno_iniciado"

        subida = cliente_api.post("/api/lectora/subida", json={"dni": "12345678"})
        assert subida.status_code == 201
        for cliente in (primero, segundo):
            mensaje = cliente.receive_json()
            assert mensaje["tipo"] == "subida_registrada"
            assert mensaje["datos"]["dni"] == "12345678"

        cliente_api.post("/api/lectora/subida", json={"dni": "87654321"})
        for cliente in (primero, segundo):
            assert cliente.receive_json()["tipo"] == "subida_registrada"

        bajada = cliente_api.post("/api/lectora/bajada", json={"dni": "12345678"})
        assert bajada.status_code == 200
        for cliente in (primero, segundo):
            mensaje = cliente.receive_json()
            assert mensaje["tipo"] == "bajada_registrada"
            assert mensaje["datos"]["dni"] == "12345678"
