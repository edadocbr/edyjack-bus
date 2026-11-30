from decimal import Decimal

import pytest

from core.errores import PasoInvalido
from core.tarifas import calcular_tramos, tarifa_por_tramos


@pytest.mark.parametrize(
    ("tramos", "tarifa"),
    [
        (0, "0.00"),
        (1, "1.00"),
        (6, "1.00"),
        (7, "1.50"),
        (12, "1.50"),
        (13, "2.00"),
        (18, "2.00"),
        (19, "2.50"),
        (24, "2.50"),
        (25, "3.00"),
        (40, "3.00"),
    ],
)
def test_tarifa_escalonada(tramos, tarifa):
    assert tarifa_por_tramos(tramos) == Decimal(tarifa)


@pytest.mark.parametrize(
    ("subida", "bajada", "tramos"),
    [(5, 11, 6), (30, 35, 5), (63, 64, 1), (5, 5, 0)],
)
def test_calculo_de_tramos_con_contador_acumulativo(subida, bajada, tramos):
    assert calcular_tramos(subida, bajada) == tramos


def test_tramos_negativos_son_rechazados():
    with pytest.raises(PasoInvalido):
        calcular_tramos(35, 30)


def test_pasos_no_positivos_son_rechazados():
    with pytest.raises(PasoInvalido):
        calcular_tramos(0, 5)
