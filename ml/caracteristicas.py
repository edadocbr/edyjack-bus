from __future__ import annotations

from datetime import datetime
from typing import Mapping

import pandas as pd

from core.ruta import catalogo, modalidad_de_paso, numero_de_paradero

CANTIDAD_PARADEROS = len(catalogo())
COLUMNAS_DEMANDA = ("paradero_orden", "sentido_binario", "hora", "dia_semana")
COLUMNAS_EVASION = (
    "total_viajes",
    "cantidad_evasiones",
    "tasa_evasion",
    "tramos_promedio",
)
ESTADO_PENALIDAD = "CERRADO_PENALIDAD"


def sentido_binario(sentido: str) -> int:
    valor = str(sentido).strip().upper()
    if valor == "IDA":
        return 0
    if valor == "VUELTA":
        return 1
    raise ValueError("El sentido debe ser IDA o VUELTA")


def vector_demanda(
    paradero_orden: int, sentido: str, hora: int, dia_semana: int
) -> list[float]:
    paradero = int(paradero_orden)
    hora_entera = int(hora)
    dia_entero = int(dia_semana)
    if not 1 <= paradero <= CANTIDAD_PARADEROS:
        raise ValueError(f"El paradero debe estar entre 1 y {CANTIDAD_PARADEROS}")
    if not 0 <= hora_entera <= 23:
        raise ValueError("La hora debe estar entre 0 y 23")
    if not 0 <= dia_entero <= 6:
        raise ValueError("El día de la semana debe estar entre 0 y 6")
    return [
        float(paradero),
        float(sentido_binario(sentido)),
        float(hora_entera),
        float(dia_entero),
    ]


def desde_pasos(
    paso_subida: int, fecha_subida: str, paso_bajada: int | None = None
) -> dict[str, int | str]:
    momento = datetime.fromisoformat(fecha_subida)
    sentido = modalidad_de_paso(int(paso_subida)).value
    resultado: dict[str, int | str] = {
        "paradero_orden": numero_de_paradero(int(paso_subida)),
        "sentido": sentido,
        "sentido_binario": sentido_binario(sentido),
        "hora": momento.hour,
        "dia_semana": momento.weekday(),
    }
    if paso_bajada is not None:
        resultado["tramos"] = int(paso_bajada) - int(paso_subida)
    return resultado


def perfil_por_dni(registros: pd.DataFrame) -> pd.DataFrame:
    datos = registros.copy()
    datos["_evasion"] = (datos["estado"] == ESTADO_PENALIDAD).astype(int)
    agrupado = datos.groupby("dni", sort=True).agg(
        total_viajes=("dni", "size"),
        cantidad_evasiones=("_evasion", "sum"),
        tramos_promedio=("tramos", "mean"),
    )
    agrupado["cantidad_evasiones"] = agrupado["cantidad_evasiones"].astype(int)
    agrupado["tasa_evasion"] = (
        agrupado["cantidad_evasiones"] / agrupado["total_viajes"]
    ).astype(float)
    agrupado["tramos_promedio"] = (
        agrupado["tramos_promedio"].fillna(0.0).astype(float)
    )
    return agrupado[list(COLUMNAS_EVASION)].reset_index()


def vector_evasion(perfil: Mapping[str, object]) -> list[float]:
    return [float(perfil[columna]) for columna in COLUMNAS_EVASION]


def clasificacion_evasion(prediccion: int) -> str:
    return "RIESGO_EVASION" if int(prediccion) == -1 else "NORMAL"
