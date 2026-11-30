import asyncio
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app import vistas
from app.api import ml, pasajeros, turnos, viajes
from app.errores import registrar_manejadores
from app.scheduler import crear_scheduler
from app.ws import GestorConexiones, bus
from data.db import RUTA_DB
from data.repositorios import RepositoriosSQLite
from ml.predictor import asegurar_artefactos


@asynccontextmanager
async def lifespan(app: FastAPI):
    ruta = Path(os.getenv("EDYJACK_DB_PATH", str(RUTA_DB)))
    proveedor = RepositoriosSQLite(ruta)
    gestor = GestorConexiones()
    app.state.proveedor = proveedor
    app.state.gestor = gestor
    app.state.loop = asyncio.get_running_loop()
    asegurar_artefactos()
    scheduler = crear_scheduler(proveedor, gestor, asyncio.get_running_loop())
    scheduler.start()
    try:
        yield
    finally:
        scheduler.shutdown(wait=False)


app = FastAPI(title="Edyjack Bus API", version="1.0.0", lifespan=lifespan)
app.mount(
    "/static",
    StaticFiles(directory=str(Path(__file__).resolve().parent / "static")),
    name="static",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
registrar_manejadores(app)
app.include_router(pasajeros.router)
app.include_router(turnos.router)
app.include_router(viajes.router)
app.include_router(ml.router)
app.include_router(vistas.router)
app.websocket("/ws/bus")(bus)
