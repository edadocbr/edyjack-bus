from typing import TYPE_CHECKING

from core.puertos import ProveedorRepositorios
from fastapi import Request

if TYPE_CHECKING:
    from app.ws import GestorConexiones


def obtener_proveedor(request: Request) -> ProveedorRepositorios:
    return request.app.state.proveedor


def obtener_gestor(request: Request) -> "GestorConexiones":
    return request.app.state.gestor
