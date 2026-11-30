from pathlib import Path

import pandas as pd
import pytest

from ml.generar_dataset import COLUMNAS, generar, generar_dataframe


@pytest.fixture(scope="module")
def historico() -> pd.DataFrame:
    return generar_dataframe()


def test_generacion_tiene_5000_viajes_y_columnas(historico):
    assert len(historico) == 5000
    assert list(historico.columns) == list(COLUMNAS)
    assert historico["fecha"].nunique() == 30
    assert historico["paradero_orden"].between(1, 32).all()
    assert set(historico["sentido"]) == {"IDA", "VUELTA"}


def test_generacion_es_byte_a_byte_reproducible(tmp_path):
    primera = generar(tmp_path / "primero.csv")
    segunda = generar(tmp_path / "segundo.csv")

    assert Path(primera).read_bytes() == Path(segunda).read_bytes()


def test_extremos_tienen_sus_nombres_oficiales(historico):
    sur = historico[historico["paradero_orden"] == 1].iloc[0]
    norte = historico[historico["paradero_orden"] == 32].iloc[0]

    assert sur["paradero_nombre"] == "Av. La Paz / Costanera"
    assert norte["paradero_nombre"] == "Av. Manuel Prado / Km 22"


def test_hora_punta_de_manana_concentra_demanda_en_3_4_y_6(historico):
    manana = historico[historico["hora"].between(7, 8)]
    mediodia = historico[historico["hora"].between(12, 13)]

    for paradero in (3, 4, 6):
        assert (manana["paradero_orden"] == paradero).sum() > (
            mediodia["paradero_orden"] == paradero
        ).sum()


def test_hora_punta_de_tarde_es_inversa(historico):
    tarde = historico[historico["hora"].between(18, 19)]
    mediodia = historico[historico["hora"].between(12, 13)]

    assert (tarde["sentido"] == "VUELTA").sum() > (tarde["sentido"] == "IDA").sum()
    assert (tarde["paradero_orden"] >= 20).sum() > (
        mediodia["paradero_orden"] >= 20
    ).sum()


def test_fin_de_semana_tiene_menos_flujo(historico):
    viajes_fin_de_semana = (historico["dia_semana"] >= 5).sum() / 8
    viajes_laborables = (historico["dia_semana"] < 5).sum() / 22

    assert viajes_fin_de_semana < viajes_laborables


def test_penalidades_estan_entre_5_y_7_por_ciento(historico):
    proporcion = (historico["estado"] == "CERRADO_PENALIDAD").mean()

    assert 0.05 <= proporcion <= 0.07


def test_penalidades_se_concentran_en_pocos_dnis(historico):
    por_dni = (
        historico.assign(
            _evasion=(historico["estado"] == "CERRADO_PENALIDAD").astype(int)
        )
        .groupby("dni")["_evasion"]
        .sum()
        .sort_values(ascending=False)
    )
    cantidad_top = max(1, round(len(por_dni) * 0.2))

    assert por_dni.head(cantidad_top).sum() / por_dni.sum() >= 0.6


def test_viajes_no_penalizados_tienen_estado_y_monto_validos(historico):
    completados = historico[historico["estado"] == "COMPLETADO"]

    assert set(completados["estado"]) == {"COMPLETADO"}
    assert (completados["monto"] > 0).all()
