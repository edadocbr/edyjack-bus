import pandas as pd
import pytest

from ml.caracteristicas import (
    COLUMNAS_EVASION,
    clasificacion_evasion,
    desde_pasos,
    perfil_por_dni,
    sentido_binario,
    vector_demanda,
    vector_evasion,
)


def test_paso_33_corresponde_al_paradero_31_en_vuelta():
    resultado = desde_pasos(33, "2026-11-30T08:15:00")

    assert resultado["paradero_orden"] == 31
    assert resultado["sentido"] == "VUELTA"
    assert resultado["sentido_binario"] == 1
    assert resultado["hora"] == 8
    assert resultado["dia_semana"] == 0


def test_vector_demanda_usa_la_codificacion_compartida():
    assert vector_demanda(6, "IDA", 8, 0) == [6.0, 0.0, 8.0, 0.0]
    assert vector_demanda(6, "VUELTA", 18, 5) == [6.0, 1.0, 18.0, 5.0]


def test_sentido_invalido_se_rechaza():
    with pytest.raises(ValueError, match="IDA o VUELTA"):
        sentido_binario("DIAGONAL")


def test_perfil_agregado_por_dni_expone_las_cuatro_variables():
    registros = pd.DataFrame(
        {
            "dni": ["11111111", "11111111", "22222222"],
            "estado": ["COMPLETADO", "CERRADO_PENALIDAD", "COMPLETADO"],
            "tramos": [4, 8, 6],
        }
    )

    perfil = perfil_por_dni(registros)

    assert list(perfil.columns) == ["dni", *COLUMNAS_EVASION]
    primera = perfil.iloc[0]
    assert primera["total_viajes"] == 2
    assert primera["cantidad_evasiones"] == 1
    assert primera["tasa_evasion"] == pytest.approx(0.5)
    assert primera["tramos_promedio"] == pytest.approx(6.0)
    assert vector_evasion(primera) == [2.0, 1.0, 0.5, 6.0]


def test_clasificacion_de_anomalia():
    assert clasificacion_evasion(-1) == "RIESGO_EVASION"
    assert clasificacion_evasion(1) == "NORMAL"
