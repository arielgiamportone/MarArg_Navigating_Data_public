"""Tabla por especie 2000-2013 del informe impreso de la SSPyA: se lee entera, suma su total y coincide con la FAO."""
from pathlib import Path

import pandas as pd
import pytest

from mararg import informes

RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw"


def test_tabla_2000_2013_suma_su_total():
    d, total = informes.especies_2000_2013(RAW)
    assert list(total.index) == list(range(2000, 2014))
    assert total[2006] == pytest.approx(1073755.0) and total[2010] == pytest.approx(764657.0)
    hk = d[d["especie"] == "Merluza hubbsi"]
    assert set(hk["stock"]) == {"Sur del 41", "Norte del 41", "Golfo San Matías"}
    assert hk[hk["anio"] == 2005]["toneladas"].sum() == pytest.approx(365064.7, abs=0.2)
    assert d["especie"].nunique() >= 100 and (d["toneladas"] > 0).all()


def test_especies_principales_coinciden_con_la_fao():
    """Control independiente: lo que la Argentina informa a la FAO (data/raw/fao, scripts/fao_capturas.py)."""
    d, _ = informes.especies_2000_2013(RAW)
    fao = pd.read_csv(RAW / "fao" / "capturas_argentina.csv").groupby(["alfa3", "anio"])["toneladas"].sum()
    for especie, alfa3 in {"Merluza hubbsi": "HKP", "Calamar Illex": "SQA", "Langostino": "LAA",
                           "Merluza de cola": "GRM", "Polaca": "POS"}.items():
        inf = d[d["especie"] == especie].groupby("anio")["toneladas"].sum()
        dif = (fao.loc[alfa3].reindex(inf.index) / inf - 1).abs()
        assert dif.max() < 0.04, (especie, dif.idxmax(), dif.max())


def test_tablas_por_anio_2008_2013():
    """Los cinco cruces con columnas fijas, los seis años; cada tabla suma el total anual del propio informe."""
    t = informes.tablas_2008_2013(RAW)
    assert set(t) == {(c, a) for c in informes.CRUCES_INF for a in range(2008, 2014)}
    _, total = informes.especies_2000_2013(RAW)
    for (cruce, anio), d in t.items():
        assert d["toneladas"].sum() == pytest.approx(total[anio], abs=5), (cruce, anio)
        assert (d["grupo_fila"] != "").all() and (d["toneladas"] > 0).all()
    fm = t[("flota_mes", 2012)]
    assert "Otras artes" not in set(fm["col"]) and set(t[("especie_flota", 2012)]["col"]) >= {"Otras artes"}
