import os
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parents[1]
RUTA_DATOS = RUTA_PROYECTO / "data"


def directorio_datos() -> Path:
    return Path(os.getenv("EDYJACK_ML_DIR", str(RUTA_DATOS)))
