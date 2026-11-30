from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest

from ml.caracteristicas import perfil_por_dni, vector_evasion
from ml.entrenar import (
    entrenar_desde_dataframe,
    rutas_artefactos,
)
from ml.generar_dataset import generar_dataframe


@pytest.fixture(scope="module")
def registros() -> pd.DataFrame:
    return generar_dataframe()


@pytest.fixture(scope="module")
def resultado_entrenamiento(
    registros: pd.DataFrame, tmp_path_factory: pytest.TempPathFactory
) -> tuple[dict[str, object], Path]:
    directorio = tmp_path_factory.mktemp("entrenamiento")
    metricas = entrenar_desde_dataframe(registros, directorio)
    return metricas, directorio


def test_entrenamiento_escribe_los_tres_artefactos(resultado_entrenamiento):
    _, directorio = resultado_entrenamiento
    demanda, evasion, metricas = rutas_artefactos(directorio)

    assert demanda.is_file()
    assert evasion.is_file()
    assert metricas.is_file()


def test_metricas_reales_son_finitas(resultado_entrenamiento):
    metricas, _ = resultado_entrenamiento

    assert isinstance(metricas["mae"], float) and np.isfinite(metricas["mae"])
    assert isinstance(metricas["r2"], float) and np.isfinite(metricas["r2"])
    assert metricas["mae"] == metricas["mae_demanda"]
    assert metricas["r2"] == metricas["r2_demanda"]
    assert metricas["total_registros_entrenamiento"] == 5000
    assert datetime.fromisoformat(str(metricas["fecha_entrenamiento"]))


def test_perfil_con_evasiones_reiteradas_es_riesgo(
    registros: pd.DataFrame, resultado_entrenamiento
):
    metricas, directorio = resultado_entrenamiento
    ruta_demanda, ruta_evasion, _ = rutas_artefactos(directorio)
    modelo_evasion = joblib.load(ruta_evasion)
    modelo_demanda = joblib.load(ruta_demanda)
    perfil = perfil_por_dni(registros)
    vectores = np.array(
        [vector_evasion(fila) for _, fila in perfil.iterrows()], dtype=float
    )
    predicciones_evasion = modelo_evasion.predict(vectores)
    mas_evasor = perfil.sort_values("cantidad_evasiones", ascending=False).iloc[0]
    prediccion = modelo_evasion.predict(
        np.array([vector_evasion(mas_evasor)], dtype=float)
    )[0]

    assert prediccion == -1
    assert (predicciones_evasion == -1).sum() == metricas[
        "total_evasores_detectados"
    ]

    demanda_predicha = modelo_demanda.predict(
        np.array([[6.0, 0.0, 8.0, 0.0], [31.0, 1.0, 19.0, 4.0]])
    )
    assert np.isfinite(demanda_predicha).all()
    assert (demanda_predicha >= 0).all()


def test_columnas_faltantes_se_rechazan():
    with pytest.raises(ValueError, match="Faltan columnas"):
        entrenar_desde_dataframe(pd.DataFrame({"dni": ["11111111"]}))
