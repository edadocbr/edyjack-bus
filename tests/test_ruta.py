import pytest

from core.modelos import Modalidad
from core.ruta import catalogo, extremos, modalidad_de_paso, paradero_de_paso

NOMBRES = [
    "Av. La Paz / Costanera (San Miguel)",
    "Av. Bertolotto (San Miguel)",
    "Av. La Marina (San Miguel - Plaza San Miguel)",
    "Av. Bolívar / PUCP (San Miguel / Pueblo Libre)",
    "Av. Mariano Cornejo (Pueblo Libre / Cercado)",
    "Av. Venezuela / UNMSM (Cercado - Ciudad Universitaria)",
    "Av. Colonial / Óscar R. Benavides (Cercado de Lima)",
    "Av. Argentina (Cercado de Lima)",
    "Puente Bella Unión / Morales Duárez (Cercado / SMP)",
    "Av. Perú (San Martín de Porres)",
    "Óvalo José Granda (San Martín de Porres)",
    "Av. Germán Aguirre (San Martín de Porres)",
    "Av. Tomás Valle (SMP / Los Olivos)",
    "Av. Angélica Gamarra (SMP / Los Olivos)",
    "Av. Antúnez de Mayolo (Los Olivos)",
    "Av. Carlos Izaguirre (Los Olivos)",
    "Av. Los Alisos (Los Olivos)",
    "Av. Naranjal (Los Olivos / SMP)",
    "Av. Marañón (Los Olivos)",
    "Av. Metropolitana (Comas / SMP)",
    "Av. México (Comas)",
    "Av. 22 de Agosto (Comas - Parque Sinchi Roca)",
    "Av. Los Ángeles (Comas - Mallplaza)",
    "Av. Víctor Andrés Belaúnde (Comas)",
    "Av. Micaela Bastidas / Retablo (Comas)",
    "Av. Jamaica (Comas)",
    "Av. Sangarará (Comas)",
    "Av. Los Incas (Comas)",
    "Av. San Carlos (Comas)",
    "Av. San Felipe (Comas)",
    "Av. Chimpu Ocllo (Carabayllo - Terminal Norte)",
    "Av. Manuel Prado / Km 22 (Carabayllo - Fin Norte)",
]


def test_catalogo_tiene_32_paraderos_ordenados_y_unicos():
    paraderos = catalogo()
    assert len(paraderos) == 32
    assert [p.numero for p in paraderos] == list(range(1, 33))
    assert len({p.nombre for p in paraderos}) == 32


def test_nomenclatura_de_los_32_paraderos():
    assert [f"{p.nombre} ({p.distrito})" for p in catalogo()] == NOMBRES


def test_extremos_de_la_ruta():
    sur, norte = extremos()
    assert sur.numero == 1
    assert sur.nombre == "Av. La Paz / Costanera"
    assert norte.numero == 32
    assert norte.nombre == "Av. Manuel Prado / Km 22"


@pytest.mark.parametrize(
    ("paso", "numero", "modalidad"),
    [
        (1, 1, Modalidad.IDA),
        (32, 32, Modalidad.IDA),
        (33, 31, Modalidad.VUELTA),
        (62, 2, Modalidad.VUELTA),
        (63, 1, Modalidad.IDA),
        (64, 2, Modalidad.IDA),
    ],
)
def test_correspondencia_de_paso(paso, numero, modalidad):
    assert paradero_de_paso(paso).numero == numero
    assert modalidad_de_paso(paso) is modalidad


def test_secuencia_ping_pong_completa():
    esperados = list(range(1, 33)) + list(range(31, 1, -1)) + [1, 2]
    assert [paradero_de_paso(paso).numero for paso in range(1, 65)] == esperados


def test_catalogo_tiene_32_pares_de_coordenadas():
    paraderos = catalogo()
    assert all(isinstance(p.lat, float) and isinstance(p.lng, float) for p in paraderos)
    assert all(-13.0 < p.lat < -11.0 and -78.0 < p.lng < -76.0 for p in paraderos)
    assert all(paraderos[i].lat < paraderos[i + 1].lat for i in range(31))


def test_coordenadas_de_los_extremos():
    sur, norte = extremos()
    assert (sur.lat, sur.lng) == (-12.0846, -77.0928)
    assert (norte.lat, norte.lng) == (-11.8689, -77.0324)
