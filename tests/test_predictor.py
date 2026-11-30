import os
from contextlib import closing
from pathlib import Path

import pytest

from data.db import conectar, inicializar
from ml.predictor import (
    alertas_evasion,
    asegurar_artefactos,
    leer_viajes_reales,
    predecir,
    predecir_demanda,
    reentrenar,
    rutas_artefactos,
)


@pytest.fixture
def directorio(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("EDYJACK_ML_DIR", str(tmp_path / "ml"))
    monkeypatch.setenv("EDYJACK_DB_PATH", str(tmp_path / "buses.db"))
    return tmp_path / "ml"


def test_prediccion_de_08_ida_devuelve_32_paraderos(directorio: Path):
    respuesta = predecir_demanda(8, "IDA", directorio)

    assert respuesta["hora"] == 8
    assert respuesta["sentido"] == "IDA"
    assert len(respuesta["predicciones"]) == 32
    assert [p["paradero_orden"] for p in respuesta["predicciones"]] == list(
        range(1, 33)
    )
    assert all(p["demanda_proyectada"] >= 0 for p in respuesta["predicciones"])


def test_prediccion_de_18_vuelta_usa_el_sentido_inverso(directorio: Path):
    ida = predecir_demanda(8, "IDA", directorio)
    vuelta = predecir_demanda(18, "VUELTA", directorio)

    assert vuelta["hora"] == 18
    assert vuelta["sentido"] == "VUELTA"
    assert ida["predicciones"] != vuelta["predicciones"]


def test_parametros_omitidos_usan_hora_actual_e_ida(directorio: Path):
    respuesta = predecir_demanda(directorio=directorio)

    assert respuesta["sentido"] == "IDA"
    assert 0 <= respuesta["hora"] <= 23


def test_sentido_invalido_se_rechaza(directorio: Path):
    with pytest.raises(ValueError, match="IDA o VUELTA"):
        predecir_demanda(8, "DIAGONAL", directorio)


def test_alertas_de_saturacion_son_los_cinco_mayores(directorio: Path):
    respuesta = predecir_demanda(8, "IDA", directorio)
    predicciones = respuesta["predicciones"]
    alertas = respuesta["alertas_saturacion"]
    esperados = sorted(
        predicciones,
        key=lambda fila: (-fila["demanda_proyectada"], fila["paradero_orden"]),
    )[:5]

    assert len(alertas) == 5
    assert [alerta["paradero_orden"] for alerta in alertas] == [
        fila["paradero_orden"] for fila in esperados
    ]
    valores = [alerta["demanda_proyectada"] for alerta in alertas]
    assert valores == sorted(valores, reverse=True)
    por_orden = {fila["paradero_orden"]: fila for fila in predicciones}
    for alerta in alertas:
        assert alerta["demanda_proyectada"] == por_orden[
            alerta["paradero_orden"]
        ]["demanda_proyectada"]


def test_alertas_de_evasion_estan_ordenadas_por_tasa(directorio: Path):
    respuesta = predecir(directorio=directorio)
    alertas = respuesta["alertas_evasion"]

    assert alertas
    tasas = [alerta["tasa_evasion"] for alerta in alertas]
    assert tasas == sorted(tasas, reverse=True)
    assert all(alerta["clasificacion"] == "RIESGO_EVASION" for alerta in alertas)
    assert all(len(alerta["dni"]) == 8 for alerta in alertas)
    assert respuesta["metricas"]["total_evasores_detectados"] >= len(alertas)


def test_reentrenamiento_sin_viajes_reales_no_modifica_la_base(
    directorio: Path, monkeypatch: pytest.MonkeyPatch
):
    ruta_db = Path(os.environ["EDYJACK_DB_PATH"])
    inicializar(ruta_db)
    antes = ruta_db.read_bytes()

    metricas = reentrenar(directorio)

    assert metricas["total_registros_entrenamiento"] == 5000
    assert ruta_db.read_bytes() == antes


def test_lectura_y_reentrenamiento_con_viaje_real(
    directorio: Path, monkeypatch: pytest.MonkeyPatch
):
    ruta_db = Path(os.environ["EDYJACK_DB_PATH"])
    inicializar(ruta_db)
    with closing(conectar(ruta_db)) as conexion:
        conexion.execute(
            "INSERT INTO pasajeros (dni, saldo_centavos, nombres) VALUES (?, ?, ?)",
            ("87654321", 500, "Viaje Real"),
        )
        conexion.execute(
            "INSERT INTO turnos (estado, paso_actual, fecha_inicio) VALUES (?, ?, ?)",
            ("CERRADO", 40, "2026-11-30T08:00:00"),
        )
        conexion.execute(
            """
            INSERT INTO viajes (
                dni, turno_id, paso_subida, paso_bajada, tramos,
                monto_centavos, estado, fecha_subida, fecha_bajada
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "87654321",
                1,
                33,
                40,
                7,
                300,
                "CERRADO_PENALIDAD",
                "2026-11-30T08:15:00",
                "2026-11-30T08:45:00",
            ),
        )
    antes = ruta_db.read_bytes()

    reales = leer_viajes_reales()
    metricas = reentrenar(directorio)

    assert len(reales) == 1
    assert reales.iloc[0]["sentido"] == "VUELTA"
    assert reales.iloc[0]["paradero_orden"] == 31
    assert reales.iloc[0]["estado"] == "CERRADO_PENALIDAD"
    assert metricas["total_registros_entrenamiento"] == 5001
    assert ruta_db.read_bytes() == antes


def test_bootstrap_recrea_metricas_faltantes(directorio: Path):
    asegurar_artefactos(directorio)
    _, _, ruta_metricas = rutas_artefactos(directorio)
    ruta_metricas.unlink()

    respuesta = predecir(8, "IDA", directorio)

    assert ruta_metricas.exists()
    assert len(respuesta["predicciones"]) == 32
    assert respuesta["metricas"]["total_registros_entrenamiento"] == 5000
