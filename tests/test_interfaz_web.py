from pathlib import Path

import pytest

RUTAS = (
    "/puerta-delantera",
    "/puerta-trasera",
    "/control-turno",
    "/pasajeros",
)
RAIZ = Path(__file__).resolve().parents[1]


def test_raiz_redirige_a_control_turno(cliente_api):
    respuesta = cliente_api.get("/", follow_redirects=False)

    assert respuesta.status_code == 307
    assert respuesta.headers["location"] == "/control-turno"


@pytest.mark.parametrize("ruta", RUTAS)
def test_vista_html_comparte_navegacion(cliente_api, ruta):
    respuesta = cliente_api.get(ruta)

    assert respuesta.status_code == 200
    assert "text/html" in respuesta.headers["content-type"]
    for enlace in (*RUTAS, "/dashboard"):
        assert f'href="{enlace}"' in respuesta.text
    assert "cdn.tailwindcss.com" in respuesta.text
    assert 'id="estado-conexion"' in respuesta.text
    assert "/static/js/bus.js" in respuesta.text


def test_static_js_disponible(cliente_api):
    respuesta = cliente_api.get("/static/js/bus.js")

    assert respuesta.status_code == 200
    assert "window.location.host" in respuesta.text
    assert "/ws/bus" in respuesta.text


def test_cliente_websocket_despacha_todos_los_eventos():
    contenido = (RAIZ / "app/static/js/bus.js").read_text(encoding="utf-8")

    for tipo in (
        "estado_actual",
        "turno_iniciado",
        "paradero_actualizado",
        "turno_finalizado",
        "subida_registrada",
        "bajada_registrada",
        "subida_rechazada",
        "bajada_rechazada",
    ):
        assert f'"{tipo}"' in contenido
    assert "setTimeout(conectar" in contenido
    assert 'protocol === "https:" ? "wss" : "ws"' in contenido
