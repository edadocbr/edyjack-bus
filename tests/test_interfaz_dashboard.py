import os
import re
from pathlib import Path

from fastapi.testclient import TestClient

from ml.entrenar import rutas_artefactos


def test_dashboard_hereda_navegacion_y_carga_cdn(cliente_api: TestClient):
    respuesta = cliente_api.get("/dashboard")

    assert respuesta.status_code == 200
    html = respuesta.text
    assert 'href="/dashboard"' in html
    assert "ring-2 ring-white" in html
    assert "cdn.jsdelivr.net/npm/chart.js" in html
    assert "Reentrenar IA con Viajes Reales" in html
    for id_elemento in (
        "kpi-mae",
        "kpi-r2",
        "kpi-registros",
        "kpi-alertas",
        "grafica-demanda",
        "tabla-evasores",
        "sin-evasores",
    ):
        assert f'id="{id_elemento}"' in html


def test_dashboard_ofrece_24_horas_y_dos_sentidos(cliente_api: TestClient):
    html = cliente_api.get("/dashboard").text
    valores = re.findall(r'<option value="([^"]+)">', html)

    assert set(str(hora) for hora in range(24)).issubset(set(valores))
    assert "IDA" in valores
    assert "VUELTA" in valores


def test_dashboard_genera_artefactos_si_faltan(cliente_api: TestClient):
    artefactos = rutas_artefactos(Path(os.environ["EDYJACK_ML_DIR"]))
    for artefacto in artefactos:
        artefacto.unlink(missing_ok=True)

    respuesta = cliente_api.get("/dashboard")

    assert respuesta.status_code == 200
    assert all(artefacto.exists() for artefacto in artefactos)


def test_js_redibuja_las_32_barras_y_refresca_tras_reentrenar(cliente_api: TestClient):
    javascript = cliente_api.get("/static/js/dashboard.js")

    assert javascript.status_code == 200
    codigo = javascript.text
    assert "new Chart" in codigo
    assert "predicciones" in codigo
    assert "alertas_saturacion" in codigo
    assert "/api/ml/reentrenar" in codigo
    assert "estado.datos.metricas = metricas" in codigo

    datos = cliente_api.get(
        "/api/ml/predicciones", params={"hora": 8, "sentido": "IDA"}
    ).json()
    assert len(datos["predicciones"]) == 32
    assert len(datos["alertas_saturacion"]) == 5
