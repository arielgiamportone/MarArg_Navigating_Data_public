"""Milla 201: actividad de todas las banderas en la franja de alta mar al este de la ZEE."""
import json
from pathlib import Path

import pytest

from mararg import gfw, web

RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw"
pytestmark = pytest.mark.skipif(not list((RAW / "gfw").glob("milla201_banderas_*.json.gz")), reason="sin datos")


@pytest.fixture(scope="module")
def m201():
    return gfw.construir_milla201(RAW)


def test_la_franja_es_alta_mar_al_este_de_la_zee():
    geo = json.loads(gfw.FRANJA_MILLA201.read_text())
    xs = [x for x, _ in geo["geometry"]["coordinates"][0]]
    ys = [y for _, y in geo["geometry"]["coordinates"][0]]
    assert min(xs) > -62 and max(xs) == pytest.approx(-50)
    assert min(ys) == pytest.approx(-47.5) and max(ys) == pytest.approx(-38.5)


def test_tablas_coherentes(m201):
    b, buq = m201["banderas"], m201["buques"]
    assert b["horas"].ge(0).all() and b["fecha"].dt.year.min() == 2020
    por_anio = b.groupby(b["fecha"].dt.year)["horas"].sum()
    por_buque = buq.groupby("anio")["horas"].sum()
    # las dos consultas cuentan las mismas horas (por bandera y mes, y por buque y año)
    assert ((por_anio - por_buque).abs() / por_anio).max() < 0.01
    t2025 = b[b["fecha"].dt.year == 2025].groupby("bandera")["horas"].sum()
    assert t2025.idxmax() == "CHN"


def test_exportacion_web(m201):
    m = web.milla201(m201, None, "2026-12-15")
    assert m["ultimo_completo"] == 2025
    assert m["banderas"][-1]["codigo"] == "OTRAS" and all(b["codigo"] for b in m["banderas"])
    total = sum(b["anual"]["2025"] for b in m["banderas"])
    assert total == pytest.approx(m["total"]["anual"]["2025"], rel=1e-6)
    assert len(m["top_buques"]) == 100 and m["grilla"]["anio"] == 2025


def test_temporada_de_calamar(m201):
    import pandas as pd

    P = RAIZ / "data" / "processed"
    c = web.calamar(pd.read_parquet(P / "mensual.parquet"), pd.read_parquet(P / "desembarques_1989_1999.parquet"),
                    pd.read_parquet(P / "buques.parquet"), pd.read_parquet(P / "gfw_esfuerzo.parquet"),
                    pd.read_parquet(P / "gfw_grilla.parquet"), m201)
    d = c["desembarques"]
    assert sum(d["1997"]) == pytest.approx(411698, rel=1e-3)  # récord de la serie
    assert "2005" not in d and all(len(v) == 12 for v in d.values())
    e = c["esfuerzo"]
    assert len(e["fechas"]) == len(e["zee_argentina"]) == len(e["alta_mar"])
    # en la alta mar los poteros trabajan de diciembre a mayo: casi nada en agosto-octubre
    meses = pd.Series(e["alta_mar"], index=pd.to_datetime([f + "-01" for f in e["fechas"]]))
    assert meses[meses.index.month.isin([8, 9, 10])].sum() < 0.02 * meses.sum()
    assert c["poteros_argentinos"] and c["poteros_alta_mar"] and set(c["grillas"]) >= {"2025"}
