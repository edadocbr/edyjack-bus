from decimal import Decimal
from pathlib import Path

from core.servicios import ServicioPasajeros, ServicioTurno

RAIZ = Path(__file__).resolve().parents[1]


def test_puerta_delantera_sin_turno(cliente_api):
    respuesta = cliente_api.get("/puerta-delantera")

    assert respuesta.status_code == 200
    assert "No hay turno activo" in respuesta.text
    assert 'id="dni-delantero"' in respuesta.text
    assert "autofocus" in respuesta.text
    assert 'pattern="[0-9]{8}"' in respuesta.text
    assert "/api/lectora/subida" in respuesta.text


def test_puerta_delantera_con_turno_activo(cliente_api):
    proveedor = cliente_api.app.state.proveedor
    ServicioTurno(proveedor).abrir_turno("Carlos Ruiz", "ABC-123", "20:00")
    for _ in range(5):
        ServicioTurno(proveedor).avanzar_paso()

    respuesta = cliente_api.get("/puerta-delantera")

    assert "Carlos Ruiz" in respuesta.text
    assert "ABC-123" in respuesta.text
    assert "20:00" in respuesta.text
    assert "6 / 32" in respuesta.text
    assert "Av. Venezuela / UNMSM" in respuesta.text
    assert ">IDA<" in respuesta.text


def test_motivos_de_rechazo_de_subida_estan_traducidos():
    contenido = (RAIZ / "app/static/js/lectoras.js").read_text(encoding="utf-8")

    for motivo, texto in (
        ("pasajero_no_registrado", "DNI no registrado"),
        ("saldo_insuficiente", "Saldo insuficiente"),
        ("viaje_en_curso", "Viaje EN_CURSO activo"),
        ("turno_no_activo", "No hay turno activo"),
    ):
        assert f'{motivo}: "{texto}"' in contenido


def test_rechazos_de_subida_devuelven_motivo(cliente_api):
    proveedor = cliente_api.app.state.proveedor
    sin_turno = cliente_api.post("/api/lectora/subida", json={"dni": "12345678"})
    assert sin_turno.status_code == 404
    assert sin_turno.json()["motivo"] == "turno_no_activo"

    ServicioPasajeros(proveedor).registrar_pasajero("12345678", "Ana Peña", Decimal("2.00"))
    ServicioTurno(proveedor).abrir_turno("Carlos", "ABC-123", "20:00")
    sin_saldo = cliente_api.post("/api/lectora/subida", json={"dni": "12345678"})
    assert sin_saldo.status_code == 400
    assert sin_saldo.json()["motivo"] == "saldo_insuficiente"

    desconocido = cliente_api.post("/api/lectora/subida", json={"dni": "99999999"})
    assert desconocido.status_code == 404
    assert desconocido.json()["motivo"] == "pasajero_no_registrado"

    ServicioPasajeros(proveedor).recargar_saldo("12345678", Decimal("8.00"))
    assert cliente_api.post("/api/lectora/subida", json={"dni": "12345678"}).status_code == 201
    duplicado = cliente_api.post("/api/lectora/subida", json={"dni": "12345678"})
    assert duplicado.status_code == 409
    assert duplicado.json()["motivo"] == "viaje_en_curso"


def test_puerta_trasera_sin_turno(cliente_api):
    respuesta = cliente_api.get("/puerta-trasera")

    assert respuesta.status_code == 200
    assert "No hay turno activo" in respuesta.text
    assert "Esperando validación del chofer" in respuesta.text
    assert 'id="dni-trasero"' in respuesta.text
    assert "autofocus" in respuesta.text
    assert 'pattern="[0-9]{6}|[0-9]{8}"' in respuesta.text


def test_puerta_trasera_con_manifiesto(cliente_api):
    proveedor = cliente_api.app.state.proveedor
    ServicioPasajeros(proveedor).registrar_pasajero("12345678", "Ana Peña", Decimal("10.00"))
    ServicioTurno(proveedor).abrir_turno("Carlos Ruiz", "ABC-123", "20:00")
    for _ in range(4):
        ServicioTurno(proveedor).avanzar_paso()
    cliente_api.post("/api/lectora/subida", json={"dni": "12345678"})
    for _ in range(5):
        ServicioTurno(proveedor).avanzar_paso()

    respuesta = cliente_api.get("/puerta-trasera")

    assert respuesta.status_code == 200
    assert "Carlos Ruiz" in respuesta.text
    assert "10 · Av. Perú" in respuesta.text
    assert 'id="fila-12345678"' in respuesta.text
    assert ">1<" in respuesta.text


def test_rechazo_bajada_sin_viaje_no_toca_saldo(cliente_api):
    proveedor = cliente_api.app.state.proveedor
    ServicioPasajeros(proveedor).registrar_pasajero("12345678", "Ana Peña", Decimal("10.00"))

    sin_turno = cliente_api.post("/api/lectora/bajada", json={"dni": "12345678"})
    ServicioTurno(proveedor).abrir_turno("Carlos Ruiz", "ABC-123", "20:00")
    sin_viaje = cliente_api.post("/api/lectora/bajada", json={"dni": "12345678"})

    assert sin_turno.json()["motivo"] == "turno_no_activo"
    assert sin_viaje.status_code == 404
    assert sin_viaje.json()["motivo"] == "viaje_no_en_curso"
    assert cliente_api.get("/api/pasajeros/12345678").json()["saldo"] == "10.00"


def test_texto_rechazo_bajada_esta_traducido():
    contenido = (RAIZ / "app/static/js/lectoras.js").read_text(encoding="utf-8")

    assert 'viaje_no_en_curso: "El DNI no tiene viaje EN_CURSO en el turno activo"' in contenido
