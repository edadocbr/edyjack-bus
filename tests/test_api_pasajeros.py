from decimal import Decimal

from core.servicios import ServicioPasajeros, ServicioTurno, ServicioViajes


def test_registrar_pasajero_con_saldo_inicial(cliente_api):
    respuesta = cliente_api.post(
        "/api/pasajeros",
        json={"dni": "12345678", "nombres": "Ana Peña", "saldo_inicial": 12.5},
    )

    assert respuesta.status_code == 201
    cuerpo = respuesta.json()
    assert cuerpo["dni"] == "12345678"
    assert cuerpo["nombres"] == "Ana Peña"
    assert Decimal(str(cuerpo["saldo"])) == Decimal("12.50")
    assert cuerpo["en_curso"] is False


def test_registrar_dni_duplicado_devuelve_409(cliente_api):
    datos = {"dni": "12345678", "nombres": "Ana Peña"}
    assert cliente_api.post("/api/pasajeros", json=datos).status_code == 201

    respuesta = cliente_api.post("/api/pasajeros", json=datos)

    assert respuesta.status_code == 409
    assert respuesta.json()["motivo"] == "pasajero_ya_registrado"


def test_listado_marca_pasajeros_con_viaje_en_curso(cliente_api):
    proveedor = cliente_api.app.state.proveedor
    ServicioTurno(proveedor).abrir_turno("Carlos", "ABC-123", "20:00")
    servicio_pasajeros = ServicioPasajeros(proveedor)
    servicio_pasajeros.registrar_pasajero("12345678", "Ana Peña", Decimal("10.00"))
    servicio_pasajeros.registrar_pasajero("87654321", "Luis Paz", Decimal("10.00"))
    ServicioViajes(proveedor).subir_pasajero("12345678")

    respuesta = cliente_api.get("/api/pasajeros")

    assert respuesta.status_code == 200
    por_dni = {p["dni"]: p for p in respuesta.json()}
    assert por_dni["12345678"]["en_curso"] is True
    assert por_dni["87654321"]["en_curso"] is False


def test_detalle_devuelve_diez_viajes_recientes(cliente_api):
    proveedor = cliente_api.app.state.proveedor
    ServicioTurno(proveedor).abrir_turno("Carlos", "ABC-123", "20:00")
    ServicioPasajeros(proveedor).registrar_pasajero(
        "12345678", "Ana Peña", Decimal("100.00")
    )
    viajes = ServicioViajes(proveedor)
    for _ in range(12):
        viajes.subir_pasajero("12345678")
        viajes.bajar_pasajero("12345678")

    respuesta = cliente_api.get("/api/pasajeros/12345678")

    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["nombres"] == "Ana Peña"
    assert len(cuerpo["viajes_recientes"]) == 10
    assert {v["estado"] for v in cuerpo["viajes_recientes"]} == {"COMPLETADO"}


def test_recarga_invalida_y_dni_no_registrado(cliente_api):
    invalida = cliente_api.post(
        "/api/pasajeros/12345678/recargar", json={"monto": 0}
    )
    no_registrado = cliente_api.post(
        "/api/pasajeros/12345678/recargar", json={"monto": 5}
    )

    assert invalida.status_code == 422
    assert no_registrado.status_code == 404
    assert no_registrado.json()["motivo"] == "pasajero_no_registrado"
