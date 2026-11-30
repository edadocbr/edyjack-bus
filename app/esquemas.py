from datetime import time
from decimal import Decimal
from typing import Any

from core.modelos import EstadoTurno, EstadoViaje, Pasajero, Recarga, Viaje
from pydantic import BaseModel, ConfigDict, Field

DNI_PATTERN = r"^\d{8}$"


def estado_turno_api(estado: EstadoTurno | str) -> str:
    valor = estado.value if isinstance(estado, EstadoTurno) else estado
    if valor == EstadoTurno.ABIERTO.value:
        return "ACTIVO"
    return valor


def estado_viaje_api(estado: EstadoViaje | str) -> str:
    valor = estado.value if isinstance(estado, EstadoViaje) else estado
    if valor == EstadoViaje.CERRADO.value:
        return "COMPLETADO"
    return valor


def estado_viaje_dominio(valor: str) -> EstadoViaje:
    if valor == "COMPLETADO":
        return EstadoViaje.CERRADO
    if valor in (EstadoViaje.EN_CURSO.value, EstadoViaje.CERRADO_PENALIDAD.value):
        return EstadoViaje(valor)
    raise ValueError(f"Estado de viaje no válido: {valor}")


class ModeloEntrada(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class PasajeroCrearRequest(ModeloEntrada):
    dni: str = Field(pattern=DNI_PATTERN)
    nombres: str = Field(min_length=1)
    saldo_inicial: Decimal = Field(default=Decimal("0.00"), ge=0)


class RecargaRequest(ModeloEntrada):
    monto: Decimal = Field(gt=0)


class TurnoIniciarRequest(ModeloEntrada):
    chofer: str = Field(min_length=1)
    placa_bus: str = Field(min_length=1)
    hora_fin_programada: time


class LectoraRequest(ModeloEntrada):
    dni: str = Field(pattern=DNI_PATTERN)


class PasajeroVista(BaseModel):
    dni: str
    nombres: str
    saldo: Decimal
    en_curso: bool


class RecargaVista(BaseModel):
    id: int
    dni: str
    monto: Decimal
    fecha_hora: str


class ParaderoVista(BaseModel):
    numero: int
    nombre: str
    distrito: str


class TurnoVistaApi(BaseModel):
    id: int
    estado: str
    chofer: str
    placa_bus: str
    hora_fin_programada: str | None
    paso_actual: int
    paradero: ParaderoVista
    modalidad: str
    fecha_inicio: str
    fecha_fin: str | None
    pasajeros_a_bordo: list[dict[str, Any]]


class EstadoTurnoResponse(BaseModel):
    turno: TurnoVistaApi | None


class TurnoFinalizadoResponse(BaseModel):
    turno: TurnoVistaApi
    viajes_penalizados: int


class ViajeVista(BaseModel):
    id: int
    dni: str
    turno_id: int
    paso_subida: int
    paso_bajada: int | None
    tramos: int | None
    monto: Decimal
    estado: str
    fecha_subida: str
    fecha_bajada: str | None


class PasajeroDetalleVista(PasajeroVista):
    viajes_recientes: list[ViajeVista]


class RespuestaError(BaseModel):
    detail: str | list[dict[str, Any]]
    motivo: str


def viaje_vista(viaje: Viaje) -> ViajeVista:
    return ViajeVista(
        id=viaje.id,
        dni=viaje.dni,
        turno_id=viaje.turno_id,
        paso_subida=viaje.paso_subida,
        paso_bajada=viaje.paso_bajada,
        tramos=viaje.tramos,
        monto=viaje.monto,
        estado=estado_viaje_api(viaje.estado),
        fecha_subida=viaje.fecha_subida.isoformat(),
        fecha_bajada=viaje.fecha_bajada.isoformat() if viaje.fecha_bajada else None,
    )


def recarga_vista(recarga: Recarga) -> RecargaVista:
    return RecargaVista(
        id=recarga.id,
        dni=recarga.dni,
        monto=recarga.monto,
        fecha_hora=recarga.fecha_hora.isoformat(),
    )


def pasajero_vista(pasajero: Pasajero, en_curso: bool) -> PasajeroVista:
    return PasajeroVista(
        dni=pasajero.dni,
        nombres=pasajero.nombres,
        saldo=pasajero.saldo,
        en_curso=en_curso,
    )
