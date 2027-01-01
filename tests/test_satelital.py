"""Estimación satelital del mes: desembarques estimados con las horas de pesca AIS del mismo mes."""
import numpy as np
import pandas as pd

from mararg import satelital as S


def _sintetico(semilla=0):
    rng = np.random.default_rng(semilla)
    idx = pd.date_range("2014-01-01", "2026-11-01", freq="MS")
    estacion = 1 + np.sin(2 * np.pi * (idx.month - 3) / 12)
    horas = pd.Series(np.maximum(0, 5000 * estacion * rng.lognormal(0, 0.4, len(idx))), index=idx)
    y = pd.Series(0.8 * horas * rng.lognormal(0, 0.15, len(idx)), index=idx)
    return y, horas[horas.index >= S.DESDE]


def test_gana_al_ingenuo_cuando_las_horas_explican_el_desembarque():
    y, e = _sintetico()
    r = S.evaluar(y, e, con_sarima=False)
    assert r["n"] == 59
    assert r["mae"]["estimado"] < 0.6 * r["mae"]["ingenuo"]
    f = [x for x in r["filas"] if x["inf80"] is not None]
    assert all(x["inf80"] <= x["estimado"] <= x["sup80"] for x in f)


def test_estima_los_meses_sin_dato_oficial():
    y, e = _sintetico()
    r = S.evaluar(y[y.index < "2026-10-01"], e, con_sarima=False)
    pend = [x["mes"] for x in r["filas"] if x["observado"] is None]
    assert pend == ["2026-10", "2026-11"]


def test_meses_completos_descarta_el_mes_en_curso():
    e = pd.Series(1.0, index=pd.date_range("2026-10-01", "2026-12-01", freq="MS"))
    assert list(S.meses_completos(e, "2026-12-15").index.strftime("%Y-%m")) == ["2026-10", "2026-11"]
    assert list(S.meses_completos(e, "2026-12-03").index.strftime("%Y-%m")) == ["2026-10"]
    assert len(S.meses_completos(e, "2027-01-09")) == 3


def test_intervalo_adaptativo_cubre_cerca_del_80():
    coberturas = []
    for semilla in range(4):
        y, e = _sintetico(semilla)
        coberturas.append(S.evaluar(y, e, con_sarima=False)["cobertura80"])
    assert 0.7 <= sum(coberturas) / len(coberturas) <= 0.92
