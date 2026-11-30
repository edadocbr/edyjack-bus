from __future__ import annotations

import json
import os
import threading
from contextlib import closing
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from core.ruta import catalogo
from data.db import RUTA_DB, conectar
from ml import directorio_datos
from ml.caracteristicas import (
    clasificacion_evasion,
    desde_pasos,
    perfil_por_dni,
    sentido_binario,
    vector_evasion,
)
from ml.entrenar import entrenar_desde_dataframe, rutas_artefactos
from ml.generar_dataset import COLUMNAS, generar

_BLOQUEO = threading.Lock()
PARADEROS = catalogo()
ESTADOS_REALES = ("CERRADO", "CERRADO_PENALIDAD")


def ruta_base_de_datos() -> Path:
    return Path(os.getenv("EDYJACK_DB_PATH", str(RUTA_DB)))


def leer_viajes_reales(ruta_db: Path | None = None) -> pd.DataFrame:
    destino = Path(ruta_db) if ruta_db else ruta_base_de_datos()
    if not destino.exists():
        return pd.DataFrame(columns=list(COLUMNAS))

    with closing(conectar(destino)) as conexion:
        filas = conexion.execute(
            """
            SELECT dni, paso_subida, paso_bajada, tramos, monto_centavos,
                   estado, fecha_subida
            FROM viajes
            WHERE estado IN (?, ?)
            """,
            ESTADOS_REALES,
        ).fetchall()

    registros = []
    for fila in filas:
        datos = desde_pasos(
            fila["paso_subida"], fila["fecha_subida"], fila["paso_bajada"]
        )
        paradero = PARADEROS[int(datos["paradero_orden"]) - 1]
        tramos = fila["tramos"]
        if tramos is None:
            tramos = datos.get("tramos", 1)
        registros.append(
            {
                "fecha": datetime.fromisoformat(fila["fecha_subida"]).date().isoformat(),
                "hora": datos["hora"],
                "dia_semana": datos["dia_semana"],
                "dni": fila["dni"],
                "paradero_orden": datos["paradero_orden"],
                "paradero_nombre": paradero.nombre,
                "distrito": paradero.distrito,
                "sentido": datos["sentido"],
                "sentido_binario": datos["sentido_binario"],
                "tramos": int(tramos),
                "estado": (
                    "CERRADO_PENALIDAD"
                    if fila["estado"] == "CERRADO_PENALIDAD"
                    else "COMPLETADO"
                ),
                "monto": int(fila["monto_centavos"]) / 100,
            }
        )
    return pd.DataFrame(registros, columns=list(COLUMNAS))


def conjunto_entrenamiento(directorio: Path | None = None) -> pd.DataFrame:
    base = Path(directorio) if directorio else directorio_datos()
    origen = base / "historico_viajes.csv"
    if not origen.exists():
        generar(origen)
    sintetico = pd.read_csv(origen, dtype={"dni": str})
    reales = leer_viajes_reales()
    if reales.empty:
        return sintetico
    return pd.concat([sintetico, reales], ignore_index=True)[list(COLUMNAS)]


def asegurar_artefactos(directorio: Path | None = None) -> None:
    base = Path(directorio) if directorio else directorio_datos()
    artefactos = rutas_artefactos(base)
    if all(artefacto.exists() for artefacto in artefactos):
        return
    with _BLOQUEO:
        if all(artefacto.exists() for artefacto in artefactos):
            return
        entrenar_desde_dataframe(conjunto_entrenamiento(base), base)


def reentrenar(directorio: Path | None = None) -> dict[str, object]:
    base = Path(directorio) if directorio else directorio_datos()
    with _BLOQUEO:
        return entrenar_desde_dataframe(conjunto_entrenamiento(base), base)


def cargar_metricas(directorio: Path | None = None) -> dict[str, object]:
    asegurar_artefactos(directorio)
    _, _, ruta = rutas_artefactos(directorio)
    return json.loads(ruta.read_text(encoding="utf-8"))


def predecir_demanda(
    hora: int | None = None, sentido: str | None = None, directorio: Path | None = None
) -> dict[str, object]:
    asegurar_artefactos(directorio)
    hora_efectiva = datetime.now().hour if hora is None else int(hora)
    if not 0 <= hora_efectiva <= 23:
        raise ValueError("La hora debe estar entre 0 y 23")
    sentido_efectivo = "IDA" if sentido is None else str(sentido).strip().upper()
    sentido_codificado = sentido_binario(sentido_efectivo)
    dia_semana = datetime.now().weekday()

    ruta_demanda, _, _ = rutas_artefactos(directorio)
    modelo = joblib.load(ruta_demanda)
    variables = np.array(
        [
            [paradero.numero, sentido_codificado, hora_efectiva, dia_semana]
            for paradero in PARADEROS
        ],
        dtype=float,
    )
    valores = np.clip(modelo.predict(variables), 0, None)
    predicciones = [
        {
            "paradero_orden": paradero.numero,
            "paradero_nombre": paradero.nombre,
            "distrito": paradero.distrito,
            "demanda_proyectada": round(float(valor), 2),
        }
        for paradero, valor in zip(PARADEROS, valores)
    ]
    mas_demandados = sorted(
        predicciones,
        key=lambda fila: (-fila["demanda_proyectada"], fila["paradero_orden"]),
    )[:5]

    return {
        "hora": hora_efectiva,
        "sentido": sentido_efectivo,
        "dia_semana": dia_semana,
        "predicciones": predicciones,
        "alertas_saturacion": [
            {
                "paradero_orden": fila["paradero_orden"],
                "paradero_nombre": fila["paradero_nombre"],
                "distrito": fila["distrito"],
                "demanda_proyectada": fila["demanda_proyectada"],
            }
            for fila in mas_demandados
        ],
    }


def alertas_evasion(directorio: Path | None = None) -> list[dict[str, object]]:
    asegurar_artefactos(directorio)
    _, ruta_evasion, _ = rutas_artefactos(directorio)
    modelo = joblib.load(ruta_evasion)
    perfil = perfil_por_dni(conjunto_entrenamiento(directorio))
    vectores = np.array(
        [vector_evasion(fila) for _, fila in perfil.iterrows()], dtype=float
    )
    clasificaciones = modelo.predict(vectores)
    en_riesgo = []
    for (_, fila), prediccion in zip(perfil.iterrows(), clasificaciones):
        if clasificacion_evasion(int(prediccion)) != "RIESGO_EVASION":
            continue
        en_riesgo.append(
            {
                "dni": str(fila["dni"]),
                "tasa_evasion": round(float(fila["tasa_evasion"]), 4),
                "total_viajes": int(fila["total_viajes"]),
                "clasificacion": "RIESGO_EVASION",
            }
        )
    return sorted(
        en_riesgo, key=lambda fila: (-fila["tasa_evasion"], fila["total_viajes"])
    )


def predecir(
    hora: int | None = None, sentido: str | None = None, directorio: Path | None = None
) -> dict[str, object]:
    asegurar_artefactos(directorio)
    respuesta = predecir_demanda(hora, sentido, directorio)
    respuesta["metricas"] = cargar_metricas(directorio)
    respuesta["alertas_evasion"] = alertas_evasion(directorio)
    return respuesta
