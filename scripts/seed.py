import os
from decimal import Decimal
from pathlib import Path

from core.errores import PasajeroYaExistente
from core.servicios import ServicioPasajeros
from data.db import RUTA_DB
from data.repositorios import RepositoriosSQLite

PASAJEROS = (
    ("10000001", "Ana Peña", Decimal("12.00")),
    ("10000002", "Bruno Rojas", Decimal("15.50")),
    ("10000003", "Carla Vega", Decimal("10.00")),
    ("10000004", "Diego Soto", Decimal("20.00")),
    ("10000005", "Elena Ruiz", Decimal("18.75")),
    ("10000006", "Fernando Díaz", Decimal("11.25")),
    ("10000007", "Gabriela Cruz", Decimal("25.00")),
    ("10000008", "Hugo Martín", Decimal("2.00")),
    ("10000009", "Irene Castro", Decimal("1.00")),
    ("10000010", "Jorge Ortega", Decimal("0.00")),
)


def main(ruta: Path | None = None) -> None:
    destino = ruta or Path(os.getenv("EDYJACK_DB_PATH", str(RUTA_DB)))
    servicio = ServicioPasajeros(RepositoriosSQLite(destino))
    for dni, nombres, saldo in PASAJEROS:
        try:
            servicio.registrar_pasajero(dni, nombres, saldo)
        except PasajeroYaExistente:
            continue


if __name__ == "__main__":
    main()
