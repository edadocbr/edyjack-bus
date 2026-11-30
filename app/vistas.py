from pathlib import Path

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse, Response
from fastapi.templating import Jinja2Templates

from app.dependencias import obtener_proveedor
from app.estado import estado_actual
from core.puertos import ProveedorRepositorios
from core.ruta import catalogo
from ml.predictor import asegurar_artefactos

router = APIRouter()
_directorio = Path(__file__).resolve().parent
plantillas = Jinja2Templates(directory=str(_directorio / "templates"))
PARADEROS = [
    {
        "numero": paradero.numero,
        "nombre": paradero.nombre,
        "distrito": paradero.distrito,
        "lat": paradero.lat,
        "lng": paradero.lng,
    }
    for paradero in catalogo()
]


def _pagina(
    request: Request,
    proveedor: ProveedorRepositorios,
    nombre: str,
    titulo: str,
) -> Response:
    return plantillas.TemplateResponse(
        request,
        nombre,
        {
            "titulo": titulo,
            "turno": estado_actual(proveedor)["turno"],
            "paraderos": PARADEROS,
        },
    )


@router.get("/", include_in_schema=False)
def indice() -> RedirectResponse:
    return RedirectResponse(url="/control-turno", status_code=307)


@router.get("/puerta-delantera", include_in_schema=False)
def puerta_delantera(
    request: Request,
    proveedor: ProveedorRepositorios = Depends(obtener_proveedor),
) -> Response:
    return _pagina(request, proveedor, "puerta_delantera.html", "Puerta delantera")


@router.get("/puerta-trasera", include_in_schema=False)
def puerta_trasera(
    request: Request,
    proveedor: ProveedorRepositorios = Depends(obtener_proveedor),
) -> Response:
    return _pagina(request, proveedor, "puerta_trasera.html", "Puerta trasera")


@router.get("/control-turno", include_in_schema=False)
def control_turno(
    request: Request,
    proveedor: ProveedorRepositorios = Depends(obtener_proveedor),
) -> Response:
    return _pagina(request, proveedor, "control_turno.html", "Control de turno")


@router.get("/pasajeros", include_in_schema=False)
def pasajeros(
    request: Request,
    proveedor: ProveedorRepositorios = Depends(obtener_proveedor),
) -> Response:
    return _pagina(request, proveedor, "pasajeros.html", "Pasajeros")


@router.get("/dashboard", include_in_schema=False)
def dashboard(
    request: Request,
    proveedor: ProveedorRepositorios = Depends(obtener_proveedor),
) -> Response:
    asegurar_artefactos()
    return _pagina(request, proveedor, "dashboard.html", "Dashboard IA")
