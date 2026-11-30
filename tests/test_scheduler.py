from datetime import datetime, timezone
from decimal import Decimal

from app.scheduler import ZONA_LIMA, crear_scheduler, verificar_cierre
from core.modelos import EstadoViaje
from core.servicios import ServicioPasajeros, ServicioTurno, ServicioViajes
from data.repositorios import RepositoriosSQLite

HORA_FIN = datetime(2026, 1, 1, 20, 0, tzinfo=ZONA_LIMA)


def _contexto(tmp_path):
    proveedor = RepositoriosSQLite(tmp_path / "buses.db")
    turnos = ServicioTurno(proveedor)
    turnos.abrir_turno("Carlos", "ABC-123", "20:00")
    ServicioPasajeros(proveedor).registrar_pasajero(
        "12345678", "Ana Peña", Decimal("10.00")
    )
    ServicioViajes(proveedor).subir_pasajero("12345678")
    return proveedor


def _viaje_y_saldo(proveedor):
    with proveedor.transaccion() as repos:
        viaje = repos.viajes.listar_por_dni("12345678")[0]
        saldo = repos.pasajeros.obtener("12345678").saldo
    return viaje, saldo


def test_verificacion_antes_de_la_hora_no_cierra(tmp_path):
    proveedor = _contexto(tmp_path)

    assert verificar_cierre(proveedor, datetime(2026, 1, 1, 19, 59, tzinfo=ZONA_LIMA)) is None
    with proveedor.transaccion() as repos:
        assert repos.turnos.obtener_abierto() is not None


def test_verificacion_a_la_hora_exacta_cierra(tmp_path):
    proveedor = _contexto(tmp_path)

    turno = verificar_cierre(proveedor, HORA_FIN)

    assert turno is not None
    viaje, saldo = _viaje_y_saldo(proveedor)
    assert viaje.estado is EstadoViaje.CERRADO_PENALIDAD
    assert viaje.monto == Decimal("3.00")
    assert saldo == Decimal("7.00")


def test_verificacion_despues_de_la_hora_cierra(tmp_path):
    proveedor = _contexto(tmp_path)

    assert verificar_cierre(
        proveedor, datetime(2026, 1, 1, 20, 5, tzinfo=ZONA_LIMA)
    ) is not None


def test_verificacion_en_servidor_utc_usa_hora_de_lima(tmp_path):
    proveedor = _contexto(tmp_path)

    assert verificar_cierre(
        proveedor, datetime(2026, 1, 2, 1, 1, tzinfo=timezone.utc)
    ) is not None


def test_verificacion_repetida_no_duplica_penalidad(tmp_path):
    proveedor = _contexto(tmp_path)

    verificar_cierre(proveedor, HORA_FIN)
    segunda = verificar_cierre(proveedor, HORA_FIN)
    viaje, saldo = _viaje_y_saldo(proveedor)

    assert segunda is None
    assert viaje.monto == Decimal("3.00")
    assert saldo == Decimal("7.00")


def test_job_del_scheduler_difunde_cierre_automatico(cliente_api):
    proveedor = cliente_api.app.state.proveedor
    ServicioTurno(proveedor).abrir_turno("Carlos", "ABC-123", "20:00")
    ServicioPasajeros(proveedor).registrar_pasajero(
        "12345678", "Ana Peña", Decimal("10.00")
    )
    ServicioViajes(proveedor).subir_pasajero("12345678")
    scheduler = crear_scheduler(
        proveedor,
        cliente_api.app.state.gestor,
        cliente_api.app.state.loop,
        verificar=lambda: verificar_cierre(proveedor, HORA_FIN),
    )

    with cliente_api.websocket_connect("/ws/bus") as websocket:
        websocket.receive_json()
        scheduler.get_job("verificacion_cierre_turno").func()
        mensaje = websocket.receive_json()

    assert mensaje["tipo"] == "turno_finalizado"
    assert mensaje["datos"]["turno"]["estado"] == "CERRADO"
    viaje, saldo = _viaje_y_saldo(proveedor)
    assert viaje.estado is EstadoViaje.CERRADO_PENALIDAD
    assert saldo == Decimal("7.00")


def test_scheduler_usa_intervalo_de_quince_segundos(cliente_api):
    scheduler = crear_scheduler(
        cliente_api.app.state.proveedor,
        cliente_api.app.state.gestor,
        cliente_api.app.state.loop,
        verificar=lambda: None,
    )
    job = scheduler.get_job("verificacion_cierre_turno")

    assert job is not None
    assert job.trigger.interval.total_seconds() == 15
    job.func()
