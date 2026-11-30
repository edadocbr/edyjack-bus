from typing import Literal

from fastapi import APIRouter, Depends, status

from app.dependencias import obtener_gestor, obtener_proveedor
from app.errores import motivo_de
from app.esquemas import (
    LectoraRequest,
    ViajeVista,
    estado_viaje_dominio,
    viaje_vista,
)
from app.ws import GestorConexiones
from core.errores import ErrorDominio
from core.puertos import ProveedorRepositorios
from core.servicios import ServicioPasajeros, ServicioViajes

router = APIRouter(prefix="/api", tags=["viajes"])

EstadoViajeFiltro = Literal["EN_CURSO", "COMPLETADO", "CERRADO_PENALIDAD"]


async def _difundir_rechazo(
    gestor: GestorConexiones, tipo: str, dni: str, error: ErrorDominio
) -> None:
    await gestor.difundir(
        {"tipo": tipo, "datos": {"dni": dni, "motivo": motivo_de(error)}}
    )


@router.post(
    "/lectora/subida", response_model=ViajeVista, status_code=status.HTTP_201_CREATED
)
async def registrar_subida(
    datos: LectoraRequest,
    proveedor: ProveedorRepositorios = Depends(obtener_proveedor),
    gestor: GestorConexiones = Depends(obtener_gestor),
) -> ViajeVista:
    try:
        viaje = ServicioViajes(proveedor).subir_pasajero(datos.dni)
    except ErrorDominio as error:
        await _difundir_rechazo(gestor, "subida_rechazada", datos.dni, error)
        raise
    await gestor.difundir(
        {
            "tipo": "subida_registrada",
            "datos": {
                "dni": viaje.dni,
                "turno_id": viaje.turno_id,
                "paso_subida": viaje.paso_subida,
            },
        }
    )
    return viaje_vista(viaje)


@router.post("/lectora/bajada", response_model=ViajeVista)
async def registrar_bajada(
    datos: LectoraRequest,
    proveedor: ProveedorRepositorios = Depends(obtener_proveedor),
    gestor: GestorConexiones = Depends(obtener_gestor),
) -> ViajeVista:
    try:
        viaje = ServicioViajes(proveedor).bajar_pasajero(datos.dni)
    except ErrorDominio as error:
        await _difundir_rechazo(gestor, "bajada_rechazada", datos.dni, error)
        raise
    saldo = ServicioPasajeros(proveedor).consultar_saldo(datos.dni)
    await gestor.difundir(
        {
            "tipo": "bajada_registrada",
            "datos": {
                "dni": viaje.dni,
                "tramos": viaje.tramos,
                "tarifa": str(viaje.monto),
                "saldo": str(saldo),
            },
        }
    )
    return viaje_vista(viaje)


@router.get("/viajes", response_model=list[ViajeVista])
def listar_viajes(
    turno_id: int | None = None,
    dni: str | None = None,
    estado: EstadoViajeFiltro | None = None,
    proveedor: ProveedorRepositorios = Depends(obtener_proveedor),
) -> list[ViajeVista]:
    filtro_estado = estado_viaje_dominio(estado) if estado else None
    with proveedor.transaccion() as repos:
        viajes = repos.viajes.listar_todos()
    return [
        viaje_vista(viaje)
        for viaje in viajes
        if (turno_id is None or viaje.turno_id == turno_id)
        and (dni is None or viaje.dni == dni)
        and (filtro_estado is None or viaje.estado is filtro_estado)
    ]
