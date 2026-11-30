import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def cliente_api(tmp_path, monkeypatch):
    monkeypatch.setenv("EDYJACK_DB_PATH", str(tmp_path / "buses.db"))
    monkeypatch.setenv("EDYJACK_ML_DIR", str(tmp_path / "ml"))
    with TestClient(app) as cliente:
        yield cliente
