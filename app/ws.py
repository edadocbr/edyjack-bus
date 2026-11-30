import asyncio
from concurrent.futures import Future

from fastapi import Depends, WebSocket, WebSocketDisconnect

from app.estado import estado_actual
from core.puertos import ProveedorRepositorios


class GestorConexiones:
    def __init__(self) -> None:
        self._conexiones: dict[WebSocket, asyncio.Lock] = {}

    async def conectar(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._conexiones[websocket] = asyncio.Lock()

    async def desconectar(self, websocket: WebSocket) -> None:
        self._conexiones.pop(websocket, None)

    async def enviar(self, websocket: WebSocket, mensaje: dict) -> None:
        candado = self._conexiones.get(websocket)
        if candado is None:
            return
        async with candado:
            await websocket.send_json(mensaje)

    async def difundir(self, mensaje: dict) -> None:
        for websocket in list(self._conexiones):
            try:
                await self.enviar(websocket, mensaje)
            except Exception:
                await self.desconectar(websocket)

    def difundir_desde_hilo(
        self, mensaje: dict, loop: asyncio.AbstractEventLoop
    ) -> Future:
        return asyncio.run_coroutine_threadsafe(self.difundir(mensaje), loop)

    def cantidad(self) -> int:
        return len(self._conexiones)


def _proveedor_ws(websocket: WebSocket) -> ProveedorRepositorios:
    return websocket.app.state.proveedor


def _gestor_ws(websocket: WebSocket) -> GestorConexiones:
    return websocket.app.state.gestor


async def bus(
    websocket: WebSocket,
    proveedor: ProveedorRepositorios = Depends(_proveedor_ws),
    gestor: GestorConexiones = Depends(_gestor_ws),
) -> None:
    await gestor.conectar(websocket)
    try:
        await gestor.enviar(
            websocket,
            {"tipo": "estado_actual", "datos": estado_actual(proveedor)},
        )
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await gestor.desconectar(websocket)
