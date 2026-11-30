from __future__ import annotations

import json
import math
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPRegressor

from ml import directorio_datos
from ml.caracteristicas import (
    COLUMNAS_DEMANDA,
    COLUMNAS_EVASION,
    perfil_por_dni,
    vector_evasion,
)
from ml.generar_dataset import generar

SEMILLA = 20261130
CONTAMINACION = 0.06
COLUMNAS_REQUERIDAS = {
    "dni",
    "estado",
    "tramos",
    "paradero_orden",
    "sentido",
    "hora",
    "dia_semana",
}


def rutas_artefactos(directorio: Path | None = None) -> tuple[Path, Path, Path]:
    base = Path(directorio) if directorio else directorio_datos()
    return (
        base / "modelo_demanda.joblib",
        base / "modelo_evasion.joblib",
        base / "metricas_ml.json",
    )


def _escribir_atomico(ruta: Path, escribir: Callable[[Path], None]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    descriptor, nombre_temporal = tempfile.mkstemp(
        prefix=f".{ruta.name}.", dir=ruta.parent
    )
    os.close(descriptor)
    temporal = Path(nombre_temporal)
    try:
        escribir(temporal)
        os.replace(temporal, ruta)
    finally:
        if temporal.exists():
            temporal.unlink()


def _conjunto_demanda(registros: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    agrupado = (
        registros.groupby(list(COLUMNAS_DEMANDA)).size().reset_index(name="demanda")
    )
    x = agrupado[list(COLUMNAS_DEMANDA)].to_numpy(dtype=float)
    y = agrupado["demanda"].to_numpy(dtype=float)
    return x, y


def entrenar_desde_dataframe(
    registros: pd.DataFrame, directorio: Path | None = None
) -> dict[str, object]:
    faltantes = COLUMNAS_REQUERIDAS.difference(registros.columns)
    if faltantes:
        raise ValueError(f"Faltan columnas: {', '.join(sorted(faltantes))}")

    ruta_demanda, ruta_evasion, ruta_metricas = rutas_artefactos(directorio)
    x, y = _conjunto_demanda(registros)
    x_entrenamiento, x_validacion, y_entrenamiento, y_validacion = train_test_split(
        x, y, test_size=0.2, random_state=SEMILLA
    )
    modelo_demanda = MLPRegressor(
        hidden_layer_sizes=(32, 16),
        max_iter=600,
        learning_rate_init=0.005,
        random_state=SEMILLA,
    )
    modelo_demanda.fit(x_entrenamiento, y_entrenamiento)
    predicciones = np.clip(modelo_demanda.predict(x_validacion), 0, None)
    error_absoluto = float(mean_absolute_error(y_validacion, predicciones))
    r2 = float(r2_score(y_validacion, predicciones))
    if not math.isfinite(r2):
        r2 = 0.0

    perfil = perfil_por_dni(registros)
    x_evasion = np.array(
        [vector_evasion(fila) for _, fila in perfil.iterrows()], dtype=float
    )
    modelo_evasion = IsolationForest(
        contamination=CONTAMINACION, n_estimators=100, random_state=SEMILLA
    )
    modelo_evasion.fit(x_evasion)
    riesgo_detectado = int((modelo_evasion.predict(x_evasion) == -1).sum())

    metricas: dict[str, object] = {
        "mae": round(error_absoluto, 4),
        "r2": round(r2, 4),
        "mae_demanda": round(error_absoluto, 4),
        "r2_demanda": round(r2, 4),
        "precision_evasion": None,
        "total_evasores_detectados": riesgo_detectado,
        "total_perfiles": int(len(perfil)),
        "total_registros_entrenamiento": int(len(registros)),
        "fecha_entrenamiento": datetime.now(timezone.utc).isoformat(),
    }

    _escribir_atomico(
        ruta_demanda, lambda destino: joblib.dump(modelo_demanda, destino)
    )
    _escribir_atomico(
        ruta_evasion, lambda destino: joblib.dump(modelo_evasion, destino)
    )
    _escribir_atomico(
        ruta_metricas,
        lambda destino: destino.write_text(
            json.dumps(metricas, ensure_ascii=False, indent=2), encoding="utf-8"
        ),
    )
    return metricas


def entrenar(
    ruta_csv: Path | None = None, directorio: Path | None = None
) -> dict[str, object]:
    base = Path(directorio) if directorio else directorio_datos()
    origen = Path(ruta_csv) if ruta_csv else base / "historico_viajes.csv"
    if not origen.exists():
        generar(origen)
    registros = pd.read_csv(origen, dtype={"dni": str})
    return entrenar_desde_dataframe(registros, base)
