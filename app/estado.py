from core.modelos import Turno
from core.puertos import ProveedorRepositorios
from core.ruta import modalidad_de_paso, paradero_de_paso

from app.esquemas import estado_turno_api


def _paradero_dict(turno: Turno) -> dict:
    paradero = paradero_de_paso(turno.paso_actual)
    return {
        "numero": paradero.numero,
        "nombre": paradero.nombre,
        "distrito": paradero.distrito,
    }


def _turno_dict(turno: Turno, repos) -> dict:
    return {
        "id": turno.id,
        "estado": estado_turno_api(turno.estado),
        "chofer": turno.chofer,
        "placa_bus": turno.placa_bus,
        "hora_fin_programada": (
            turno.hora_fin_programada.strftime("%H:%M")
            if turno.hora_fin_programada
            else None
        ),
        "paso_actual": turno.paso_actual,
        "paradero": _paradero_dict(turno),
        "modalidad": modalidad_de_paso(turno.paso_actual).value,
        "fecha_inicio": turno.fecha_inicio.isoformat(),
        "fecha_fin": turno.fecha_fin.isoformat() if turno.fecha_fin else None,
        "pasajeros_a_bordo": [
            {"dni": viaje.dni, "paso_subida": viaje.paso_subida}
            for viaje in repos.viajes.listar_en_curso(turno.id)
        ],
    }


def estado_actual(
    proveedor: ProveedorRepositorios, turno: Turno | None = None
) -> dict:
    with proveedor.transaccion() as repos:
        if turno is None:
            turno = repos.turnos.obtener_abierto()
        if turno is None:
            return {"turno": None}
        return {"turno": _turno_dict(turno, repos)}
