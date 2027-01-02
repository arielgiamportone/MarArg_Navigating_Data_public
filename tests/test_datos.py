"""Comprobaciones sobre los datos construidos (data/processed, versionado en el repo)."""
from pathlib import Path

import pandas as pd
import pytest

P = Path(__file__).resolve().parents[1] / "data" / "processed"
pytestmark = pytest.mark.skipif(not (P / "mensual.parquet").exists(), reason="sin data/processed")


def test_los_seis_cruces_suman_lo_mismo_cada_anio():
    tot = {c: pd.read_parquet(P / f"sspya_{c}.parquet").groupby("anio")["toneladas"].sum()
           for c in ("especie_puerto", "especie_mes", "especie_flota", "puerto_mes", "puerto_flota", "flota_mes")}
    d = pd.DataFrame(tot)
    assert (d.max(axis=1) - d.min(axis=1)).max() < 10  # t; cada celda viene redondeada a 0,1 t


def test_series_por_dimension_suman_el_total():
    m = pd.read_parquet(P / "mensual.parquet")
    piv = m.pivot_table(index="fecha", columns="dimension", values="toneladas", aggfunc="sum")
    for dim in ("puerto", "especie", "flota"):
        assert ((piv[dim] - piv["total"]).abs() / piv["total"]).max() < 0.001


def test_meses_incompletos_marcados():
    m = pd.read_parquet(P / "mensual.parquet")
    incompletos = set(m.loc[~m["completo"], "fecha"].dt.strftime("%Y-%m"))
    assert len(incompletos) <= 1  # como mucho, el mes en curso (2019 sale completo de la SSPyA)


def test_desglose_mensual_desde_2008():
    """El desglose del MAGyP 2010-2019 está cruzado entre filas: todo sale de la SSPyA, 2008-2013 de su informe
    impreso y 2014 en adelante de su sitio. El total del MAGyP 2010-2013 coincide con el del informe."""
    m = pd.read_parquet(P / "mensual.parquet")
    primero = m.groupby("dimension")["fecha"].min().dt.strftime("%Y-%m")
    assert (primero == "2008-01").all()
    tot = m[m["dimension"] == "total"].groupby(m["fecha"].dt.year)["toneladas"].sum()
    assert tot[2008] == pytest.approx(933348.6, abs=2) and tot[2013] == pytest.approx(822067.4, abs=2)
    for dim in ("puerto", "especie", "flota"):  # cada dimensión suma el total, mes a mes
        s = m[m["dimension"] == dim].groupby("fecha")["toneladas"].sum()
        t = m[m["dimension"] == "total"].set_index("fecha")["toneladas"]
        assert ((s - t.reindex(s.index)).abs() < 5).all(), dim
    e = m[(m["dimension"] == "especie") & (m["fecha"].dt.year == 2017)].groupby("valor")["toneladas"].sum()
    assert e["Langostino"] > 200_000 and e["Merluza hubbsi"] > 250_000  # en el archivo del MAGyP: ~45.000 y ~57.000
    h = pd.read_parquet(P / "desembarques_2010_2019.parquet")
    magyp = h[h["fecha"].dt.year.between(2014, 2018)].groupby(h["fecha"].dt.year)["toneladas"].sum()
    t = m[m["dimension"] == "total"].groupby(m["fecha"].dt.year)["toneladas"].sum().loc[2014:2018]
    assert ((magyp - t).abs() / t).max() < 0.001


def test_historico_1989_1999_y_serie_anual():
    d = P
    a = pd.read_parquet(d / "anual.parquet")
    t = a[a["dimension"] == "total"].set_index("anio")
    assert t.loc[1997, "toneladas"] == pytest.approx(1341896, rel=1e-4)  # el máximo histórico
    assert set(range(2000, 2010)) <= set(t.index)  # 2000-2009 del informe impreso de la SSPyA
    assert t.loc[2006, "toneladas"] == pytest.approx(1073755, rel=1e-4)
    por = a.groupby("dimension")["anio"].apply(set)
    assert not set(range(2000, 2008)) & (por["puerto"] | por["flota"])  # sin desglose por puerto ni flota
    assert set(range(2008, 2014)) <= por["puerto"] & por["flota"]
    assert t.loc[2019, "completo"] and t.loc[2019, "toneladas"] == pytest.approx(781305, rel=1e-3)
    h = pd.read_parquet(d / "desembarques_1989_1999.parquet")
    assert h["fecha"].dt.year.between(1989, 1999).all() and (h["toneladas"] >= 0).all()
