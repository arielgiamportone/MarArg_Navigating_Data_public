import numpy as np
import pandas as pd

from mararg import pronostico as P


def _mensual(valores, inicio="2010-01-01"):
    f = pd.date_range(inicio, periods=len(valores), freq="MS")
    return pd.DataFrame({"fecha": f, "dimension": "total", "valor": "Total", "toneladas": valores,
                         "completo": True})


def test_estacionalidad_pura_el_ingenuo_es_perfecto():
    base = np.tile([10, 20, 30, 40, 50, 60, 50, 40, 30, 20, 10, 5], 12).astype(float)
    y = P.serie(_mensual(base), "total", "Total")
    e = P.evaluar(y, origenes=6)
    assert e.resumen.loc["ingenuo_estacional", "MASE"] == 0 or np.isnan(e.resumen.loc["ingenuo_estacional",
                                                                                         "MASE"])
    f = P.pronosticar(y, "ingenuo_estacional", h=12)
    assert np.allclose(f["pronostico"].to_numpy(), base[-12:])


def test_no_mira_el_futuro():
    rng = np.random.default_rng(0)
    base = 100 + 10 * np.sin(np.arange(120) * 2 * np.pi / 12) + rng.normal(0, 3, 120)
    y = P.serie(_mensual(base), "total", "Total")
    e = P.evaluar(y, origenes=6)
    d = e.detalle
    # cada pronóstico se hizo con datos hasta su origen: el primer mes pronosticado es el siguiente al origen
    assert (d.groupby(["modelo", "origen"])["horizonte"].min() == 1).all()
    assert set(e.resumen.index) == set(P.MODELOS)
