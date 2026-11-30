import asyncio
from collections.abc import Callable
from datetime import datetime, time
from zoneinfo import ZoneInfo

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from core.modelos import Turno
from core.puertos import ProveedorRepositorios
from core.servicios import ServicioTurno

from app.estado import estado_actual
from app.ws import GestorConexiones

ZONA_LIMA = ZoneInfo("America/Lima")
INTERVALO_SEGUNDOS = 15

Verificador = Callable[[], Turno | None]


def verificar_cierre(
    proveedor: ProveedorRepositorios, ahora: datetime | None = None
) -> Turno | None:
    if ahora is None:
        ahora = datetime.now(ZONA_LIMA)
    elif ahora.tzinfo is None:
        ahora = ahora.replace(tzinfo=ZONA_LIMA)
    else:
        ahora = ahora.astimezone(ZONA_LIMA)

    with proveedor.transaccion() as repos:
        turno = repos.turnos.obtener_abierto()
        if turno is None or turno.hora_fin_programada is None:
            return None
        hora_actual = ahora.time().replace(second=0, microsecond=0)
        if hora_actual < turno.hora_fin_programada:
            return None

    return ServicioTurno(proveedor).cerrar_turno()


def crear_scheduler(
    proveedor: ProveedorRepositorios,
    gestor: GestorConexiones,
    loop: asyncio.AbstractEventLoop,
    verificar: Verificador | None = None,
) -> BackgroundScheduler:
    verificador = verificar or (lambda: verificar_cierre(proveedor))

    def job() -> None:
        turno = verificador()
        if turno is None:
            return
        gestor.difundir_desde_hilo(
            {"tipo": "turno_finalizado", "datos": estado_actual(proveedor, turno)},
            loop,
        )

    scheduler = BackgroundScheduler(timezone=ZONA_LIMA)
    scheduler.add_job(
        job,
        trigger=IntervalTrigger(seconds=INTERVALO_SEGUNDOS),
        id="verificacion_cierre_turno",
        replace_existing=True,
    )
    return scheduler
