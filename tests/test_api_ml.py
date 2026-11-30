import os
from datetime import datetime
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from ml.entrenar import rutas_artefactos


def test_rutas_ml_conviven_con_las_existentes(cliente_api: TestClient):
    rutas = set(app.openapi()["paths"])

    assert {"/api/ml/predicciones", "/api/ml/reentrenar"}.issubset(rutas)
    for prefijo in (
        "/api/turnos",
        "/api/pasajeros",
        "/api/lectora/subida",
        "/api/lectora/bajada",
        "/api/viajes",
    ):
        assert any(ruta.startswith(prefijo) for ruta in rutas)


def test_consulta_sin_parametros_devuelve_cuatro_secciones(cliente_api: TestClient):
    respuesta = cliente_api.get("/api/ml/predicciones")

    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert len(datos["predicciones"]) == 32
    assert len(datos["alertas_saturacion"]) == 5
    assert isinstance(datos["alertas_evasion"], list)
    assert datos["metricas"]["total_registros_entrenamiento"] == 5000
    assert datos["sentido"] == "IDA"


def test_consulta_con_hora_y_sentido(cliente_api: TestClient):
    respuesta = cliente_api.get(
        "/api/ml/predicciones", params={"hora": 18, "sentido": "VUELTA"}
    )

    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["hora"] == 18
    assert datos["sentido"] == "VUELTA"
    assert [
        prediccion["paradero_orden"] for prediccion in datos["predicciones"]
    ] == list(range(1, 33))


def test_sentido_invalido_devuelve_422(cliente_api: TestClient):
    respuesta = cliente_api.get(
        "/api/ml/predicciones", params={"sentido": "DIAGONAL"}
    )

    assert respuesta.status_code == 422
    assert "IDA" in respuesta.text and "VUELTA" in respuesta.text


def test_bootstrap_recrea_artefactos_ausentes(cliente_api: TestClient):
    directorio = Path(os.environ["EDYJACK_ML_DIR"])
    artefactos = rutas_artefactos(directorio)
    for artefacto in artefactos:
        artefacto.unlink(missing_ok=True)

    respuesta = cliente_api.get("/api/ml/predicciones")

    assert respuesta.status_code == 200
    assert all(artefacto.exists() for artefacto in artefactos)


def test_reentrenamiento_dos_veces_actualiza_la_fecha(cliente_api: TestClient):
    primera = cliente_api.post("/api/ml/reentrenar")
    segunda = cliente_api.post("/api/ml/reentrenar")

    assert primera.status_code == 200
    assert segunda.status_code == 200
    datos_primera = primera.json()
    datos_segunda = segunda.json()
    for clave in (
        "mae",
        "r2",
        "total_registros_entrenamiento",
        "total_evasores_detectados",
        "fecha_entrenamiento",
    ):
        assert clave in datos_segunda
    assert datetime.fromisoformat(datos_segunda["fecha_entrenamiento"]) >= (
        datetime.fromisoformat(datos_primera["fecha_entrenamiento"])
    )
