from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

from core.servicios import ServicioPasajeros, ServicioTurno, ServicioViajes


def test_ws_envia_estado_vacio_al_conectar(cliente_api):
    with cliente_api.websocket_connect("/ws/bus") as websocket:
        mensaje = websocket.receive_json()

    assert mensaje["tipo"] == "estado_actual"
    assert mensaje["datos"]["turno"] is None


def test_ws_envia_estado_completo_del_turno(cliente_api):
    proveedor = cliente_api.app.state.proveedor
    ServicioTurno(proveedor).abrir_turno("Carlos", "ABC-123", "20:00")
    pasajeros = ServicioPasajeros(proveedor)
    pasajeros.registrar_pasajero("12345678", "Ana Peña", Decimal("10.00"))
    ServicioViajes(proveedor).subir_pasajero("12345678")
    for _ in range(6):
        ServicioTurno(proveedor).avanzar_paso()

    with cliente_api.websocket_connect("/ws/bus") as websocket:
        mensaje = websocket.receive_json()

    turno = mensaje["datos"]["turno"]
    assert mensaje["tipo"] == "estado_actual"
    assert turno["chofer"] == "Carlos"
    assert turno["hora_fin_programada"] == "20:00"
    assert turno["paso_actual"] == 7
    assert turno["paradero"]["numero"] == 7
    assert turno["pasajeros_a_bordo"] == [
        {"dni": "12345678", "paso_subida": 1}
    ]


def test_ws_retira_conexiones_al_desconectar(cliente_api):
    gestor = cliente_api.app.state.gestor
    with cliente_api.websocket_connect("/ws/bus") as websocket:
        websocket.receive_json()
        assert gestor.cantidad() == 1

    assert gestor.cantidad() == 0


def test_cliente_cerrado_no_afecta_al_otro(cliente_api):
    gestor = cliente_api.app.state.gestor
    with (
        cliente_api.websocket_connect("/ws/bus") as primero,
        cliente_api.websocket_connect("/ws/bus") as segundo,
    ):
        primero.receive_json()
        segundo.receive_json()
        assert gestor.cantidad() == 2

        primero.close()
        cliente_api.post(
            "/api/turnos/iniciar",
            json={
                "chofer": "Carlos",
                "placa_bus": "ABC-123",
                "hora_fin_programada": "20:00",
            },
        )

        assert segundo.receive_json()["tipo"] == "turno_iniciado"
        assert gestor.cantidad() == 1


def test_difusion_desde_hilo_externo(cliente_api):
    gestor = cliente_api.app.state.gestor
    with cliente_api.websocket_connect("/ws/bus") as websocket:
        websocket.receive_json()
        mensaje = {"tipo": "prueba", "datos": {"ok": True}}
        with ThreadPoolExecutor(max_workers=1) as pool:
            futuro = pool.submit(
                gestor.difundir_desde_hilo,
                mensaje,
                cliente_api.app.state.loop,
            )
            futuro.result(timeout=2)

        assert websocket.receive_json() == mensaje
