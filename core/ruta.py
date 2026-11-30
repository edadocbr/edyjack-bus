from core.errores import PasoInvalido
from core.modelos import Modalidad, Paradero

PARADEROS: tuple[Paradero, ...] = (
    Paradero(1, "Av. La Paz / Costanera", "San Miguel", -12.0846, -77.0928),
    Paradero(2, "Av. Bertolotto", "San Miguel", -12.0831, -77.0900),
    Paradero(3, "Av. La Marina", "San Miguel - Plaza San Miguel", -12.0813, -77.0866),
    Paradero(4, "Av. Bolívar / PUCP", "San Miguel / Pueblo Libre", -12.0787, -77.0832),
    Paradero(5, "Av. Mariano Cornejo", "Pueblo Libre / Cercado", -12.0762, -77.0798),
    Paradero(6, "Av. Venezuela / UNMSM", "Cercado - Ciudad Universitaria", -12.0734, -77.0769),
    Paradero(7, "Av. Colonial / Óscar R. Benavides", "Cercado de Lima", -12.0709, -77.0741),
    Paradero(8, "Av. Argentina", "Cercado de Lima", -12.0684, -77.0717),
    Paradero(9, "Puente Bella Unión / Morales Duárez", "Cercado / SMP", -12.0658, -77.0691),
    Paradero(10, "Av. Perú", "San Martín de Porres", -12.0633, -77.0667),
    Paradero(11, "Óvalo José Granda", "San Martín de Porres", -12.0606, -77.0641),
    Paradero(12, "Av. Germán Aguirre", "San Martín de Porres", -12.0579, -77.0617),
    Paradero(13, "Av. Tomás Valle", "SMP / Los Olivos", -12.0549, -77.0591),
    Paradero(14, "Av. Angélica Gamarra", "SMP / Los Olivos", -12.0524, -77.0566),
    Paradero(15, "Av. Antúnez de Mayolo", "Los Olivos", -12.0496, -77.0539),
    Paradero(16, "Av. Carlos Izaguirre", "Los Olivos", -12.0469, -77.0511),
    Paradero(17, "Av. Los Alisos", "Los Olivos", -12.0438, -77.0482),
    Paradero(18, "Av. Naranjal", "Los Olivos / SMP", -12.0408, -77.0452),
    Paradero(19, "Av. Marañón", "Los Olivos", -12.0378, -77.0423),
    Paradero(20, "Av. Metropolitana", "Comas / SMP", -12.0347, -77.0392),
    Paradero(21, "Av. México", "Comas", -12.0316, -77.0364),
    Paradero(22, "Av. 22 de Agosto", "Comas - Parque Sinchi Roca", -12.0285, -77.0338),
    Paradero(23, "Av. Los Ángeles", "Comas - Mallplaza", -12.0252, -77.0312),
    Paradero(24, "Av. Víctor Andrés Belaúnde", "Comas", -12.0218, -77.0304),
    Paradero(25, "Av. Micaela Bastidas / Retablo", "Comas", -12.0182, -77.0310),
    Paradero(26, "Av. Jamaica", "Comas", -12.0148, -77.0315),
    Paradero(27, "Av. Sangarará", "Comas", -12.0115, -77.0320),
    Paradero(28, "Av. Los Incas", "Comas", -12.0079, -77.0326),
    Paradero(29, "Av. San Carlos", "Comas", -12.0042, -77.0330),
    Paradero(30, "Av. San Felipe", "Comas", -12.0002, -77.0334),
    Paradero(31, "Av. Chimpu Ocllo", "Carabayllo - Terminal Norte", -11.9550, -77.0340),
    Paradero(32, "Av. Manuel Prado / Km 22", "Carabayllo - Fin Norte", -11.8689, -77.0324),
)

LONGITUD_CICLO = 2 * (len(PARADEROS) - 1)


def catalogo() -> tuple[Paradero, ...]:
    return PARADEROS


def extremos() -> tuple[Paradero, Paradero]:
    return PARADEROS[0], PARADEROS[-1]


def indice_ciclo(paso: int) -> int:
    if paso < 1:
        raise PasoInvalido("El contador de pasos debe ser positivo")
    return (paso - 1) % LONGITUD_CICLO


def numero_de_paradero(paso: int) -> int:
    indice = indice_ciclo(paso)
    if indice < len(PARADEROS):
        return indice + 1
    return 2 * len(PARADEROS) - 1 - indice


def paradero_de_paso(paso: int) -> Paradero:
    return PARADEROS[numero_de_paradero(paso) - 1]


def modalidad_de_paso(paso: int) -> Modalidad:
    if indice_ciclo(paso) < len(PARADEROS):
        return Modalidad.IDA
    return Modalidad.VUELTA
