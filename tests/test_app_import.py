from fastapi.testclient import TestClient

from app.main import app


def test_app_se_importa_y_expone_openapi():
    assert app.title == "Edyjack Bus API"
    assert app.openapi()["info"]["title"] == "Edyjack Bus API"


def test_openapi_responde_con_lifespan(tmp_path, monkeypatch):
    monkeypatch.setenv("EDYJACK_DB_PATH", str(tmp_path / "buses.db"))
    monkeypatch.setenv("EDYJACK_ML_DIR", str(tmp_path / "ml"))
    with TestClient(app) as client:
        respuesta = client.get("/openapi.json")
    assert respuesta.status_code == 200
    assert respuesta.json()["info"]["title"] == "Edyjack Bus API"
