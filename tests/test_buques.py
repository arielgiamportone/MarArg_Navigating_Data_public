"""Catálogo de buques: lectura de los anexos oficiales y cruce con Global Fishing Watch."""
from pathlib import Path

import pandas as pd
import pytest

from mararg import buques as B

RAIZ = Path(__file__).resolve().parents[1]
CFP = RAIZ / "data" / "raw" / "cfp"


@pytest.fixture(scope="module")
def cuotas():
    return B.cuotas(CFP)


def test_anexos_cierran_con_sus_totales(cuotas):
    por = cuotas.groupby("especie").agg(n=("buque", "size"), t=("toneladas", "sum"), c=("citc_pct", "sum"))
    assert por.loc["Merluza hubbsi", "t"] == pytest.approx(301561.2, abs=0.5)
    assert por.loc["Merluza negra", "t"] == pytest.approx(2989.3, abs=0.1)
    assert por.loc["Polaca", "t"] == pytest.approx(16373.4, abs=0.1)
    assert por.loc["Vieira patagónica", "n"] == 4 and por.loc["Vieira patagónica", "c"] == pytest.approx(90.0)


def test_la_inconsistencia_de_merluza_de_cola_queda_registrada(cuotas):
    obs = cuotas.attrs["observaciones"]
    assert [o["especie"] for o in obs] == ["Merluza de cola"]
    assert obs[0]["suma_filas_t"] == pytest.approx(12155.0) and obs[0]["total_declarado_t"] == 57545.0


def test_titular_en_dos_lineas_y_estado(cuotas):
    # el texto sigue en la línea siguiente; y como es un estado del buque, no una empresa, va a «estado»
    f = cuotas.loc[cuotas["buque"] == "SAGRADO CORAZON"].iloc[0]
    assert f["estado"].endswith("A INGRESAR") and f["estado"].startswith("SINIESTRADO") and pd.isna(f["titular"])
    assert not cuotas["titular"].dropna().str.upper().str.startswith("SINIESTRADO").any()


@pytest.mark.parametrize("a,b", [("VENTARRON 1º", "VENTARRON I"), ("**COALSA SEGUNDO**", "COALSA SEGUNDO"),
                                 ('"ANDRES JORGE"', "ANDRES JORGE"), ("SANT' ANTONIO", "SANT ANTONIO"),
                                 ("MESSINA I", "MESSINA 1")])
def test_clave_buque(a, b):
    assert B.clave_buque(a) == B.clave_buque(b)


def test_cruce_por_nombre_corte_ais_y_mmsi(cuotas):
    gfw = pd.DataFrame({
        "vesselId": ["a", "b", "c", "d"], "nombre": ["CENTURION DEL ATLANT", "PUE0NTE MAYOR", "API VII", "OTRO"],
        "mmsi": ["1", "2", "3", "4"], "horas_total": [10.0, 20.0, 30.0, 40.0]})
    cat = B.catalogo(cuotas, gfw, [{"nombre": "PUENTE MAYOR", "mmsi": ["2"]}])
    por = cat.set_index("buque")
    assert por.loc["CENTURION DEL ATLANTICO", "vesselId"] == "a"
    assert por.loc["PUENTE MAYOR", "vesselId"] == "b"
    assert por.loc["API VII", "vesselId"] == "c"
    assert (cat["fuente"] == "GFW").sum() == 1  # «OTRO» entra sin cuota
    assert cat.loc[cat["fuente"] == "CITC", "matricula"].is_unique
