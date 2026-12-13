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


def test_intervalo_calibrado_se_aplica_por_horizonte():
    y = P.serie(_mensual(np.tile([10.0, 20, 30, 40, 50, 60, 50, 40, 30, 20, 10, 5], 8)), "total", "Total")
    a = P.ajustar(y, "ingenuo_estacional")
    a.calibracion = np.tile([[-0.5, 0.5]], (12, 1))
    f = a.predecir(24)  # más allá del horizonte calibrado se repite el último
    z = np.log1p(f["pronostico"].to_numpy())
    assert np.allclose(f["inf80"], np.expm1(z - 0.5)) and np.allclose(f["sup80"], np.expm1(z + 0.5))


def test_calibrar_elige_el_intervalo_con_menor_interval_score():
    # el ingenuo estacional se fija en el error del último año; con ruido multiplicativo grande su intervalo
    # aditivo queda mal calibrado y el empírico en log debería ganarle o, al menos, quedar evaluado
    rng = np.random.default_rng(3)
    base = np.tile([10.0, 20, 30, 40, 50, 60, 50, 40, 30, 20, 10, 5], 14) * np.exp(rng.normal(0, 0.4, 168))
    y = P.serie(_mensual(base), "total", "Total")
    ev = P.evaluar(y, origenes=24)
    c = P.calibrar_intervalo(y, "ingenuo_estacional", ev.detalle, prueba=24, calentamiento=36)
    r = c.resumen
    assert r["n"] > 0 and 0 <= r["cobertura80_calibrado"] <= 1
    assert c.usar == (r["n"] >= 120 and r["interval_score_calibrado"] < r["interval_score_modelo"])
    assert (c.cuantiles is not None) == c.usar
    if c.usar:
        assert c.cuantiles.shape == (12, 2) and (c.cuantiles[:, 0] < c.cuantiles[:, 1]).all()


def test_winkler_penaliza_quedar_fuera():
    assert P.winkler([0], [10], [5])[0] == 10
    assert P.winkler([0], [10], [12])[0] == 10 + 2 / 0.2 * 2
