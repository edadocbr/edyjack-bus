from decimal import Decimal

from fastapi.testclient import TestClient

from app.main import app
from scripts.seed import main


def test_seed_es_idempotente_y_expone_saldos(cliente_api):
    main()
    main()

    respuesta = cliente_api.get("/api/pasajeros")
    assert respuesta.status_code == 200
    pasajeros = respuesta.json()
    assert len(pasajeros) == 10
    saldos = {p["dni"]: Decimal(str(p["saldo"])) for p in pasajeros}
    assert saldos["10000001"] == Decimal("12.00")
    assert saldos["10000008"] == Decimal("2.00")
    assert sum(1 for saldo in saldos.values() if saldo >= Decimal("10")) == 7
    assert sum(1 for saldo in saldos.values() if saldo < Decimal("3")) == 3


def test_seed_respeta_ruta_explicita(tmp_path, monkeypatch):
    ruta = tmp_path / "semilla.db"
    main(ruta)
    main(ruta)
    monkeypatch.setenv("EDYJACK_DB_PATH", str(ruta))
    monkeypatch.setenv("EDYJACK_ML_DIR", str(tmp_path / "ml"))

    with TestClient(app) as cliente:
        respuesta = cliente.get("/api/pasajeros")

    assert len(respuesta.json()) == 10
