from fastapi import APIRouter, Depends, status

from app.dependencias import obtener_gestor, obtener_proveedor
from app.estado import estado_actual
from app.esquemas import (
    EstadoTurnoResponse,
    TurnoFinalizadoResponse,
    TurnoIniciarRequest,
)
from app.ws import GestorConexiones
from core.errores import TurnoNoAbierto
from core.puertos import ProveedorRepositorios
from core.servicios import ServicioTurno

router = APIRouter(prefix="/api/turnos", tags=["turnos"])


def _validar_id_activo(proveedor: ProveedorRepositorios, id_turno: int) -> None:
    turno = ServicioTurno(proveedor).consultar_turno().turno
    if turno.id != id_turno:
        raise TurnoNoAbierto(f"El turno {id_turno} no está activo")


@router.post(
    "/iniciar",
    response_model=EstadoTurnoResponse,
    status_code=status.HTTP_201_CREATED,
)
async def iniciar_turno(
    datos: TurnoIniciarRequest,
    proveedor: ProveedorRepositorios = Depends(obtener_proveedor),
    gestor: GestorConexiones = Depends(obtener_gestor),
) -> dict:
    ServicioTurno(proveedor).abrir_turno(
        datos.chofer, datos.placa_bus, datos.hora_fin_programada
    )
    estado = estado_actual(proveedor)
    await gestor.difundir({"tipo": "turno_iniciado", "datos": estado})
    return estado


@router.get("/activo", response_model=EstadoTurnoResponse)
def turno_activo(
    proveedor: ProveedorRepositorios = Depends(obtener_proveedor),
) -> dict:
    estado = estado_actual(proveedor)
    if estado["turno"] is None:
        raise TurnoNoAbierto("No existe un turno ABIERTO")
    return estado


@router.post("/{id_turno}/avanzar-paradero", response_model=EstadoTurnoResponse)
async def avanzar_paradero(
    id_turno: int,
    proveedor: ProveedorRepositorios = Depends(obtener_proveedor),
    gestor: GestorConexiones = Depends(obtener_gestor),
) -> dict:
    _validar_id_activo(proveedor, id_turno)
    ServicioTurno(proveedor).avanzar_paso()
    estado = estado_actual(proveedor)
    await gestor.difundir({"tipo": "paradero_actualizado", "datos": estado})
    return estado


@router.post("/{id_turno}/finalizar", response_model=TurnoFinalizadoResponse)
async def finalizar_turno(
    id_turno: int,
    proveedor: ProveedorRepositorios = Depends(obtener_proveedor),
    gestor: GestorConexiones = Depends(obtener_gestor),
) -> dict:
    _validar_id_activo(proveedor, id_turno)
    with proveedor.transaccion() as repos:
        penalizados = len(repos.viajes.listar_en_curso(id_turno))
    turno = ServicioTurno(proveedor).cerrar_turno()
    estado = estado_actual(proveedor, turno)
    respuesta = {"turno": estado["turno"], "viajes_penalizados": penalizados}
    await gestor.difundir({"tipo": "turno_finalizado", "datos": estado})
    return respuesta
