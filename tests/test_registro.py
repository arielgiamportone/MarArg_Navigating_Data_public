import json

import numpy as np
import pandas as pd
import pytest

from mararg import monitoreo as M
from mararg import pronostico as P
from mararg import registro as R


def _mensual(n=96, inicio="2015-01-01"):
    rng = np.random.default_rng(1)
    f = pd.date_range(inicio, periods=n, freq="MS")
    filas = []
    for dim, valor, nivel in [("total", "Total", 1000), ("puerto", "Mar del Plata", 400),
                              ("especie", "Merluza", 300), ("flota", "Altura", 500)]:
        y = nivel * (1 + 0.3 * np.sin(np.arange(n) * 2 * np.pi / 12)) + rng.normal(0, nivel * 0.05, n)
        filas.append(pd.DataFrame({"fecha": f, "dimension": dim, "valor": valor, "toneladas": y, "completo": True}))
    return pd.concat(filas, ignore_index=True)


def test_slug():
    assert R.slug("puerto", "Caleta Olivia / Paula") == "puerto-caleta-olivia-paula"
    assert R.slug("especie", "Langostino") == "especie-langostino"


def test_ajuste_serializado_pronostica_igual(tmp_path):
    y = P.serie(_mensual(), "total", "Total")
    for modelo in P.MODELOS:
        a = P.ajustar(y, modelo)
        R.joblib.dump(a, tmp_path / "m.joblib")
        b = R.joblib.load(tmp_path / "m.joblib")
        pd.testing.assert_frame_equal(a.predecir(12), b.predecir(12))
        assert b.predecir(12).index[0] == y.index[-1] + pd.offsets.MonthBegin(1)


def test_entrenar_y_cargar(tmp_path):
    m = _mensual()
    v = R.entrenar(m, tmp_path, origenes=6, log=lambda *_: None,
                   series=[("total", "Total"), ("puerto", "Mar del Plata"), ("flota", "Altura")])
    assert v["datos_hasta"] == str(m["fecha"].max().date())
    cat = json.loads((tmp_path / "catalogo.json").read_text())
    assert {c["serie"] for c in cat} == {"total-total", "puerto-mar-del-plata", "flota-altura"}
    for c in cat:  # el elegido es el de menor MASE, incluido el ingenuo
        mase = {k: v for k, v in c["mase"].items() if v is not None}
        # sin meses suficientes para evaluar (series cortas) se publica el ingenuo
        assert c["modelo"] == (min(mase, key=mase.get) if mase else "ingenuo_estacional")
    assert (tmp_path / "README.md").read_text().startswith("---\nlicense: mit")
    p = pd.read_csv(tmp_path / "pronosticos.csv")
    assert len(p) == 3 * 12 and (p["inf80"] <= p["pronostico"]).all() and (p["pronostico"] <= p["sup80"]).all()
    version, catalogo, modelos = R.cargar(tmp_path)
    assert set(modelos) == {c["serie"] for c in catalogo}


def test_cargar_rechaza_otras_versiones(tmp_path):
    R.entrenar(_mensual(), tmp_path, origenes=6, log=lambda *_: None, series=[("total", "Total")])
    v = json.loads((tmp_path / "version.json").read_text())
    v["librerias"]["statsmodels"] = "0.0.1"
    (tmp_path / "version.json").write_text(json.dumps(v))
    with pytest.raises(RuntimeError, match="statsmodels"):
        R.cargar(tmp_path)


def test_monitoreo_compara_solo_lo_emitido_antes(tmp_path):
    m = _mensual(n=96)
    pasado = m[m["fecha"] <= "2021-06-01"]  # se emite con datos hasta jun-2021
    R.entrenar(pasado, tmp_path / "modelo", origenes=6, log=lambda *_: None, series=[("total", "Total")])
    p = pd.read_csv(tmp_path / "modelo" / "pronosticos.csv")
    assert M.registrar_emision(p, "2021-06-01", tmp_path / "mon") is not None
    assert M.registrar_emision(p, "2021-06-01", tmp_path / "mon") is None  # no se reescribe
    err, res = M.comparar(tmp_path / "mon", m)
    assert len(err) == 12 and set(res["horizonte"]) == set(range(1, 13))
    assert (err["fecha"] > "2021-06-01").all()
    # el ingenuo de referencia es el mismo mes del año anterior
    y = P.serie(m, "total", "Total")
    r = err.iloc[0]
    assert r["ingenuo"] == pytest.approx(y[pd.Timestamp(r["fecha"]) - pd.DateOffset(years=1)])


def test_monitoreo_sin_datos_nuevos(tmp_path):
    m = _mensual(n=96)
    R.entrenar(m, tmp_path / "modelo", origenes=6, log=lambda *_: None, series=[("total", "Total")])
    M.registrar_emision(pd.read_csv(tmp_path / "modelo" / "pronosticos.csv"), m["fecha"].max(), tmp_path / "mon")
    err, res = M.comparar(tmp_path / "mon", m)
    assert err.empty and res.empty


def test_series_sin_agregados_residuales():
    m = _mensual()
    extra = m[m["valor"] == "Merluza"].assign(valor="Rayas nep", toneladas=lambda d: d["toneladas"] * 5)
    s = R.series_a_entrenar(pd.concat([m, extra]), n=8)
    assert ("especie", "Rayas nep") not in s and ("especie", "Merluza") in s and ("flota", "Altura") in s


def test_las_series_se_usan_enteras_desde_su_primer_mes(tmp_path):
    m = _mensual(n=12 * 12, inicio="2014-01-01")
    R.entrenar(m, tmp_path, origenes=6, log=lambda *_: None, series=[("flota", "Altura")])
    c = json.loads((tmp_path / "catalogo.json").read_text())[0]
    assert c["desde"] == "2014-01-01"
