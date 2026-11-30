from datetime import datetime, timezone

import pytest

from core.errores import TurnoNoAbierto, TurnoYaAbierto
from core.modelos import EstadoTurno, Modalidad
from core.servicios import ServicioTurno
from data.repositorios import RepositoriosSQLite

AHORA = datetime.now(timezone.utc)


@pytest.fixture
def contexto(tmp_path):
    proveedor = RepositoriosSQLite(tmp_path / "buses.db")
    return ServicioTurno(proveedor, lambda: AHORA), proveedor


def _fijar_paso(proveedor, paso):
    with proveedor.transaccion() as repos:
        turno = repos.turnos.obtener_abierto()
        turno.paso_actual = paso
        repos.turnos.guardar(turno)


def test_apertura_en_paso_uno(contexto):
    servicio, _ = contexto
    turno = servicio.abrir_turno()
    assert turno.estado is EstadoTurno.ABIERTO
    assert turno.paso_actual == 1
    assert turno.fecha_inicio == AHORA


def test_rechazo_de_segundo_turno_abierto(contexto):
    servicio, proveedor = contexto
    servicio.abrir_turno()
    with pytest.raises(TurnoYaAbierto):
        servicio.abrir_turno()
    with proveedor.transaccion() as repos:
        assert repos.turnos.obtener_abierto().paso_actual == 1


def test_avance_simple(contexto):
    servicio, _ = contexto
    servicio.abrir_turno()
    assert servicio.avanzar_paso().paso_actual == 2


def test_avance_en_terminal_norte(contexto):
    servicio, proveedor = contexto
    servicio.abrir_turno()
    _fijar_paso(proveedor, 32)
    turno = servicio.avanzar_paso()
    assert turno.paso_actual == 33
    assert servicio.consultar_turno().modalidad is Modalidad.VUELTA


def test_avances_multiples_sin_reinicio(contexto):
    servicio, proveedor = contexto
    servicio.abrir_turno()
    _fijar_paso(proveedor, 63)
    pasos = [servicio.avanzar_paso().paso_actual for _ in range(3)]
    assert pasos == [64, 65, 66]
    assert servicio.consultar_turno().modalidad is Modalidad.IDA


def test_consulta_del_estado_del_turno(contexto):
    servicio, _ = contexto
    servicio.abrir_turno()
    for _ in range(3):
        servicio.avanzar_paso()
    vista = servicio.consultar_turno()
    assert vista.turno.paso_actual == 4
    assert vista.modalidad is Modalidad.IDA
    assert vista.paradero.numero == 4
    assert vista.turno.fecha_inicio == AHORA


def test_cierre_de_turno(contexto):
    servicio, proveedor = contexto
    servicio.abrir_turno()
    cerrado = servicio.cerrar_turno()
    assert cerrado.estado is EstadoTurno.CERRADO
    assert cerrado.fecha_fin == AHORA
    with pytest.raises(TurnoNoAbierto):
        servicio.avanzar_paso()


def test_cierre_sin_turno_abierto(contexto):
    servicio, _ = contexto
    with pytest.raises(TurnoNoAbierto):
        servicio.cerrar_turno()
