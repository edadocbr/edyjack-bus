import ast
from pathlib import Path

RAIZ_CORE = Path(__file__).resolve().parents[1] / "core"
MODULOS_PROHIBIDOS = {
    "data",
    "fastapi",
    "uvicorn",
    "sqlalchemy",
    "apscheduler",
    "jinja2",
    "pandas",
    "sklearn",
    "torch",
    "sqlite3",
}


def _modulos_importados(arbol: ast.AST) -> list[str]:
    nombres = []
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            nombres.extend(alias.name for alias in nodo.names)
        elif isinstance(nodo, ast.ImportFrom) and nodo.module:
            nombres.append(nodo.module)
    return nombres


def test_core_no_depende_de_datos_ni_librerias_de_terceros():
    for archivo in RAIZ_CORE.glob("*.py"):
        arbol = ast.parse(archivo.read_text(encoding="utf-8"))
        for modulo in _modulos_importados(arbol):
            raiz = modulo.split(".")[0]
            assert raiz not in MODULOS_PROHIBIDOS, f"{archivo.name} importa {modulo}"
