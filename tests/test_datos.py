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
    assert "2019-11" in incompletos
    assert len(incompletos) <= 2  # noviembre de 2019 y, como mucho, el mes en curso
    assert not (m["fecha"].dt.strftime("%Y-%m") == "2019-12").any()  # diciembre de 2019 no existe en la fuente


def test_historico_1989_1999_y_serie_anual():
    d = P
    a = pd.read_parquet(d / "anual.parquet")
    t = a[a["dimension"] == "total"].set_index("anio")
    assert t.loc[1997, "toneladas"] == pytest.approx(1341896, rel=1e-4)  # el máximo histórico
    assert not set(range(2000, 2010)) & set(t.index)  # el hueco 2000-2009 queda explícito
    assert not t.loc[2019, "completo"]  # el archivo oficial de 2019 está incompleto
    h = pd.read_parquet(d / "desembarques_1989_1999.parquet")
    assert h["fecha"].dt.year.between(1989, 1999).all() and (h["toneladas"] >= 0).all()
