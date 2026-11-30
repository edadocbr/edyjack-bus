from fastapi import APIRouter, Depends, status

from app.dependencias import obtener_proveedor
from app.esquemas import (
    PasajeroCrearRequest,
    PasajeroDetalleVista,
    PasajeroVista,
    RecargaRequest,
    RecargaVista,
    pasajero_vista,
    recarga_vista,
    viaje_vista,
)
from core.errores import PasajeroNoEncontrado
from core.modelos import EstadoViaje
from core.puertos import ProveedorRepositorios
from core.servicios import ServicioPasajeros, ServicioViajes

router = APIRouter(prefix="/api/pasajeros", tags=["pasajeros"])


@router.post(
    "", response_model=PasajeroVista, status_code=status.HTTP_201_CREATED
)
def crear_pasajero(
    datos: PasajeroCrearRequest,
    proveedor: ProveedorRepositorios = Depends(obtener_proveedor),
) -> PasajeroVista:
    pasajero = ServicioPasajeros(proveedor).registrar_pasajero(
        datos.dni, datos.nombres, datos.saldo_inicial
    )
    return pasajero_vista(pasajero, False)


@router.get("", response_model=list[PasajeroVista])
def listar_pasajeros(
    proveedor: ProveedorRepositorios = Depends(obtener_proveedor),
) -> list[PasajeroVista]:
    with proveedor.transaccion() as repos:
        pasajeros = repos.pasajeros.listar_todos()
        en_curso = {
            viaje.dni
            for viaje in repos.viajes.listar_todos()
            if viaje.estado is EstadoViaje.EN_CURSO
        }
    return [pasajero_vista(pasajero, pasajero.dni in en_curso) for pasajero in pasajeros]


@router.get("/{dni}", response_model=PasajeroDetalleVista)
def detalle_pasajero(
    dni: str,
    proveedor: ProveedorRepositorios = Depends(obtener_proveedor),
) -> PasajeroDetalleVista:
    with proveedor.transaccion() as repos:
        pasajero = repos.pasajeros.obtener(dni)
        if pasajero is None:
            raise PasajeroNoEncontrado(f"El DNI {dni} no está registrado")
        en_curso = repos.viajes.obtener_en_curso(dni) is not None
    viajes = ServicioViajes(proveedor).historial(dni)
    recientes = list(reversed(viajes))[:10]
    return PasajeroDetalleVista(
        **pasajero_vista(pasajero, en_curso).model_dump(),
        viajes_recientes=[viaje_vista(viaje) for viaje in recientes],
    )


@router.post(
    "/{dni}/recargar",
    response_model=RecargaVista,
    status_code=status.HTTP_201_CREATED,
)
def recargar_pasajero(
    dni: str,
    datos: RecargaRequest,
    proveedor: ProveedorRepositorios = Depends(obtener_proveedor),
) -> RecargaVista:
    recarga = ServicioPasajeros(proveedor).recargar_saldo(dni, datos.monto)
    return recarga_vista(recarga)
