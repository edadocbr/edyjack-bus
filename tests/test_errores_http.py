from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.errores import motivo_de, registrar_manejadores
from core.errores import (
    DniInvalido,
    PasajeroYaExistente,
    SaldoInsuficiente,
    TurnoNoAbierto,
    ViajeNoEncontrado,
)

app = FastAPI()
registrar_manejadores(app)


class Entrada(BaseModel):
    dni: str


@app.get("/validacion")
def validacion():
    raise DniInvalido("DNI inválido")


@app.get("/conflicto")
def conflicto():
    raise PasajeroYaExistente("Ya existe")


@app.get("/no-encontrado")
def no_encontrado():
    raise TurnoNoAbierto("Sin turno")


@app.get("/saldo")
def saldo():
    raise SaldoInsuficiente("Saldo insuficiente")


@app.post("/pydantic")
def pydantic(entrada: Entrada):
    return entrada


cliente = TestClient(app)


def test_errores_devuelven_codigos_y_motivos():
    casos = [
        ("/validacion", 422, "dni_invalido"),
        ("/conflicto", 409, "pasajero_ya_registrado"),
        ("/no-encontrado", 404, "turno_no_activo"),
        ("/saldo", 400, "saldo_insuficiente"),
    ]
    for ruta, codigo, motivo in casos:
        respuesta = cliente.get(ruta)
        assert respuesta.status_code == codigo
        assert respuesta.json()["motivo"] == motivo


def test_error_de_pydantic_es_422():
    respuesta = cliente.post("/pydantic", json={"dni": 123})
    assert respuesta.status_code == 422
    assert respuesta.json()["motivo"] == "validacion"


def test_motivo_de_errores_especificos():
    assert motivo_de(SaldoInsuficiente("x")) == "saldo_insuficiente"
    assert motivo_de(ViajeNoEncontrado("x")) == "viaje_no_en_curso"
