from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from core.ruta import catalogo
from core.tarifas import tarifa_por_tramos
from ml import directorio_datos
from ml.caracteristicas import ESTADO_PENALIDAD

SEMILLA = 20261130
FECHA_REFERENCIA = date(2026, 11, 30)
DIAS = 30
TOTAL_VIAJES = 5000
CANTIDAD_DNIS = 120
CANTIDAD_EVASORES = 10
TOTAL_PENALIDADES = 300

COLUMNAS = (
    "fecha",
    "hora",
    "dia_semana",
    "dni",
    "paradero_orden",
    "paradero_nombre",
    "distrito",
    "sentido",
    "sentido_binario",
    "tramos",
    "estado",
    "monto",
)

PARADEROS = catalogo()


def _horarios() -> pd.DataFrame:
    fechas = [FECHA_REFERENCIA - timedelta(days=d) for d in range(DIAS - 1, -1, -1)]
    filas = []
    for fecha in fechas:
        dia_semana = fecha.weekday()
        factor_semana = 0.35 if dia_semana >= 5 else 1.0
        for hora in range(24):
            if 7 <= hora <= 8:
                peso = 9.0
            elif 18 <= hora <= 19:
                peso = 7.0
            elif 6 <= hora <= 22:
                peso = 1.6
            else:
                peso = 0.25
            filas.append((fecha, hora, dia_semana, peso * factor_semana))
    return pd.DataFrame(filas, columns=["fecha", "hora", "dia_semana", "peso"])


def _pesos_paradero(hora: int, sentido: str) -> np.ndarray:
    pesos = np.full(len(PARADEROS), 1.0)
    destinos = np.array([3, 4, 6])
    origenes = np.arange(20, 33)
    if 7 <= hora <= 8 and sentido == "IDA":
        pesos[destinos - 1] = 12.0
        pesos[origenes - 1] = 4.0
    elif 18 <= hora <= 19 and sentido == "VUELTA":
        pesos[origenes - 1] = 12.0
        pesos[destinos - 1] = 4.0
    else:
        pesos[14:20] = 2.0
    return pesos / pesos.sum()


def _dnis(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    valores: set[int] = set()
    while len(valores) < CANTIDAD_DNIS:
        valores.add(int(rng.integers(10_000_000, 99_999_999)))
    todos = np.array([f"{valor:08d}" for valor in sorted(valores)])
    rng.shuffle(todos)
    return todos, todos[:CANTIDAD_EVASORES]


def generar_dataframe(semilla: int = SEMILLA) -> pd.DataFrame:
    rng = np.random.default_rng(semilla)
    horarios = _horarios()
    probabilidades = horarios["peso"].to_numpy() / horarios["peso"].sum()
    indices = rng.choice(len(horarios), size=TOTAL_VIAJES, p=probabilidades)
    seleccion = horarios.iloc[indices].reset_index(drop=True)

    horas = seleccion["hora"].to_numpy()
    probabilidad_ida = np.where(
        (horas >= 7) & (horas <= 8),
        0.85,
        np.where((horas >= 18) & (horas <= 19), 0.15, 0.5),
    )
    sentidos = np.where(rng.random(TOTAL_VIAJES) < probabilidad_ida, "IDA", "VUELTA")

    dnis, dnis_evasion = _dnis(rng)
    viajes_dni = rng.choice(dnis, size=TOTAL_VIAJES)
    indices_perfil = np.flatnonzero(np.isin(viajes_dni, dnis_evasion))
    rng.shuffle(indices_perfil)
    otros = np.setdiff1d(np.arange(TOTAL_VIAJES), indices_perfil)
    seleccionados = np.concatenate(
        (indices_perfil, rng.permutation(otros))
    )[:TOTAL_PENALIDADES]
    penalizados = np.zeros(TOTAL_VIAJES, dtype=bool)
    penalizados[seleccionados] = True

    numeros_paradero = np.empty(TOTAL_VIAJES, dtype=int)
    for indice, (hora, sentido) in enumerate(zip(horas, sentidos)):
        pesos = _pesos_paradero(int(hora), str(sentido))
        numeros_paradero[indice] = rng.choice(len(PARADEROS), p=pesos) + 1

    tramos = rng.integers(1, 31, size=TOTAL_VIAJES)
    estados = np.where(penalizados, ESTADO_PENALIDAD, "COMPLETADO")
    montos = np.array(
        [
            3.0 if penalizado else float(tarifa_por_tramos(int(tramo)))
            for penalizado, tramo in zip(penalizados, tramos)
        ]
    )
    nombres = [PARADEROS[numero - 1].nombre for numero in numeros_paradero]
    distritos = [PARADEROS[numero - 1].distrito for numero in numeros_paradero]

    return pd.DataFrame(
        {
            "fecha": seleccion["fecha"].astype(str),
            "hora": horas,
            "dia_semana": seleccion["dia_semana"].to_numpy(),
            "dni": viajes_dni,
            "paradero_orden": numeros_paradero,
            "paradero_nombre": nombres,
            "distrito": distritos,
            "sentido": sentidos,
            "sentido_binario": np.where(sentidos == "IDA", 0, 1),
            "tramos": tramos,
            "estado": estados,
            "monto": montos,
        },
        columns=list(COLUMNAS),
    )


def generar(ruta: Path | None = None, semilla: int = SEMILLA) -> Path:
    destino = Path(ruta) if ruta else directorio_datos() / "historico_viajes.csv"
    destino.parent.mkdir(parents=True, exist_ok=True)
    generar_dataframe(semilla).to_csv(destino, index=False)
    return destino
