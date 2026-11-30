from decimal import Decimal

from core.errores import PasoInvalido
from core.modelos import redondear

TRAMOS_TARIFAS = (
    (1, 6, Decimal("1.00")),
    (7, 12, Decimal("1.50")),
    (13, 18, Decimal("2.00")),
    (19, 24, Decimal("2.50")),
    (25, None, Decimal("3.00")),
)
PENALIDAD = Decimal("3.00")
SALDO_MINIMO_SUBIDA = Decimal("3.00")


def calcular_tramos(paso_subida: int, paso_bajada: int) -> int:
    if paso_subida < 1 or paso_bajada < 1:
        raise PasoInvalido("Los pasos deben ser positivos")
    if paso_bajada < paso_subida:
        raise PasoInvalido("La bajada no puede ocurrir antes de la subida")
    return paso_bajada - paso_subida


def tarifa_por_tramos(tramos: int) -> Decimal:
    if tramos < 0:
        raise PasoInvalido("Los tramos no pueden ser negativos")
    if tramos == 0:
        return Decimal("0.00")
    for minimo, maximo, tarifa in TRAMOS_TARIFAS:
        if tramos >= minimo and (maximo is None or tramos <= maximo):
            return redondear(tarifa)
    return Decimal("3.00")
