from typing import Literal

from fastapi import APIRouter, Query
from pydantic import BaseModel

from ml.predictor import asegurar_artefactos, predecir, reentrenar

router = APIRouter(prefix="/api/ml", tags=["ml"])


class MetricasMLVista(BaseModel):
    mae: float
    r2: float
    mae_demanda: float | None = None
    r2_demanda: float | None = None
    precision_evasion: float | None = None
    total_evasores_detectados: int
    total_perfiles: int
    total_registros_entrenamiento: int
    fecha_entrenamiento: str


class PrediccionParaderoVista(BaseModel):
    paradero_orden: int
    paradero_nombre: str
    distrito: str
    demanda_proyectada: float


class PrediccionesResponse(BaseModel):
    hora: int
    sentido: str
    dia_semana: int
    predicciones: list[PrediccionParaderoVista]
    alertas_saturacion: list[PrediccionParaderoVista]
    alertas_evasion: list[dict]
    metricas: MetricasMLVista


@router.get("/predicciones", response_model=PrediccionesResponse)
def predicciones(
    hora: int | None = Query(default=None, ge=0, le=23),
    sentido: Literal["IDA", "VUELTA"] | None = None,
) -> dict:
    asegurar_artefactos()
    return predecir(hora, sentido)


@router.post("/reentrenar", response_model=MetricasMLVista)
def reentrenar_ml() -> dict:
    asegurar_artefactos()
    return reentrenar()
