from dataclasses import dataclass
from datetime import datetime, time
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum

from core.errores import DniInvalido, HoraFinInvalida, MontoInvalido, NombresInvalidos

CENTAVOS = Decimal("0.01")


class EstadoTurno(str, Enum):
    ABIERTO = "ABIERTO"
    CERRADO = "CERRADO"


class Modalidad(str, Enum):
    IDA = "IDA"
    VUELTA = "VUELTA"


class EstadoViaje(str, Enum):
    EN_CURSO = "EN_CURSO"
    CERRADO = "CERRADO"
    CERRADO_PENALIDAD = "CERRADO_PENALIDAD"


def redondear(monto: Decimal) -> Decimal:
    return monto.quantize(CENTAVOS, rounding=ROUND_HALF_UP)


def a_centavos(monto: Decimal) -> int:
    return int(redondear(monto) * 100)


def desde_centavos(centavos: int) -> Decimal:
    return redondear(Decimal(centavos) / 100)


def validar_dni(dni: str) -> str:
    if not isinstance(dni, str) or len(dni) != 8 or not dni.isascii() or not dni.isdigit():
        raise DniInvalido("El DNI debe tener exactamente 8 dígitos")
    return dni


def validar_monto(monto: Decimal | int | str) -> Decimal:
    if isinstance(monto, float):
        raise MontoInvalido("Los montos no se expresan como float")
    try:
        valor = redondear(Decimal(str(monto)))
    except Exception as exc:
        raise MontoInvalido("Monto no válido") from exc
    if valor <= 0:
        raise MontoInvalido("El monto debe ser positivo")
    return valor


def validar_saldo_inicial(valor: Decimal | int | str) -> Decimal:
    if isinstance(valor, float):
        raise MontoInvalido("Los montos no se expresan como float")
    try:
        saldo = redondear(Decimal(str(valor)))
    except Exception as exc:
        raise MontoInvalido("Saldo inicial no válido") from exc
    if saldo < 0:
        raise MontoInvalido("El saldo inicial no puede ser negativo")
    return saldo


def validar_nombres(nombres: str) -> str:
    if not isinstance(nombres, str) or not nombres.strip():
        raise NombresInvalidos("Los nombres son obligatorios")
    return nombres.strip()


def validar_hora_fin(valor: str | time | None) -> time | None:
    if valor is None:
        return None
    if isinstance(valor, time):
        return valor.replace(second=0, microsecond=0)
    if (
        isinstance(valor, str)
        and len(valor) == 5
        and valor[2] == ":"
        and valor[:2].isdigit()
        and valor[3:].isdigit()
    ):
        try:
            return time.fromisoformat(valor)
        except ValueError:
            pass
    raise HoraFinInvalida("La hora de fin debe tener formato HH:MM válido")


@dataclass(frozen=True)
class Paradero:
    numero: int
    nombre: str
    distrito: str
    lat: float
    lng: float


@dataclass
class Turno:
    id: int
    estado: EstadoTurno
    paso_actual: int
    fecha_inicio: datetime
    fecha_fin: datetime | None = None
    chofer: str = ""
    placa_bus: str = ""
    hora_fin_programada: time | None = None


@dataclass(frozen=True)
class TurnoVista:
    turno: Turno
    modalidad: Modalidad
    paradero: Paradero


@dataclass
class Pasajero:
    dni: str
    saldo: Decimal = Decimal("0.00")
    nombres: str = ""


@dataclass(frozen=True)
class Recarga:
    id: int
    dni: str
    monto: Decimal
    fecha_hora: datetime


@dataclass
class Viaje:
    id: int
    dni: str
    turno_id: int
    paso_subida: int
    estado: EstadoViaje
    fecha_subida: datetime
    paso_bajada: int | None = None
    tramos: int | None = None
    monto: Decimal = Decimal("0.00")
    fecha_bajada: datetime | None = None
