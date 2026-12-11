"""Indicadores descriptivos por puerto, especie y flota."""
from __future__ import annotations

import numpy as np
import pandas as pd


def anual(mensual: pd.DataFrame, dimension: str) -> pd.DataFrame:
    """Toneladas por año y valor de la dimensión, solo con años completos (12 meses completos)."""
    m = mensual[(mensual["dimension"] == dimension) & mensual["completo"]].copy()
    m["anio"] = m["fecha"].dt.year
    meses = m.groupby("anio")["fecha"].nunique()
    completos = meses[meses == 12].index
    return (m[m["anio"].isin(completos)].pivot_table(index="anio", columns="valor", values="toneladas",
                                                       aggfunc="sum", fill_value=0.0))


def ultimos_12(mensual: pd.DataFrame, dimension: str) -> pd.DataFrame:
    """Últimos 12 meses completos frente a los 12 anteriores, con participación en el total."""
    m = mensual[(mensual["dimension"] == dimension) & mensual["completo"]]
    fin = m["fecha"].max()
    act = m[m["fecha"] > fin - pd.DateOffset(months=12)].groupby("valor")["toneladas"].sum()
    ant = m[(m["fecha"] <= fin - pd.DateOffset(months=12)) &
            (m["fecha"] > fin - pd.DateOffset(months=24))].groupby("valor")["toneladas"].sum()
    r = pd.DataFrame({"toneladas_12m": act, "anteriores_12m": ant}).fillna(0.0)
    r["variacion_pct"] = np.where(r["anteriores_12m"] > 0, 100 * (r["toneladas_12m"] / r["anteriores_12m"] - 1),
                                  np.nan)
    r["participacion_pct"] = 100 * r["toneladas_12m"] / r["toneladas_12m"].sum()
    r.attrs["hasta"] = fin
    return r.sort_values("toneladas_12m", ascending=False)


def hhi(partes: pd.Series) -> float:
    """Índice de Herfindahl-Hirschman (0-10 000) de una distribución de toneladas."""
    s = partes[partes > 0]
    if s.sum() <= 0:
        return np.nan
    w = s / s.sum()
    return float(10_000 * (w**2).sum())


def concentracion_especies(hist: pd.DataFrame, especie_puerto: pd.DataFrame) -> pd.DataFrame:
    """HHI por especie y especie principal de cada puerto y año. 2010-2019 sale del cruce completo; desde 2020,
    de la tabla especie × puerto de la SSPyA, que solo detalla los puertos principales."""
    h = hist.assign(anio=hist["fecha"].dt.year).groupby(["anio", "puerto", "especie"])["toneladas"].sum()
    r = especie_puerto.groupby(["anio", "puerto", "especie"])["toneladas"].sum()
    x = pd.concat([h, r])
    filas = []
    for (anio, puerto), s in x.groupby(level=[0, 1]):
        s = s.droplevel([0, 1])
        principal = s.idxmax() if s.sum() > 0 else None
        filas.append({"anio": anio, "puerto": puerto, "hhi": hhi(s), "especie_principal": principal,
                      "peso_principal_pct": 100 * s.max() / s.sum() if s.sum() > 0 else np.nan})
    return pd.DataFrame(filas)


def estacionalidad(y: pd.Series) -> dict:
    """Fuerza de la estacionalidad (Wang, Smith y Hyndman, 2006) sobre log(1 + y) con STL, y meses pico."""
    from statsmodels.tsa.seasonal import STL

    ly = np.log1p(y)
    r = STL(ly, period=12, robust=True).fit()
    fuerza = max(0.0, 1 - np.var(r.resid) / np.var(r.resid + r.seasonal))
    perfil = r.seasonal.groupby(r.seasonal.index.month).mean()
    return {"fuerza": float(fuerza), "meses_altos": perfil.nlargest(3).index.tolist(),
            "meses_bajos": perfil.nsmallest(3).index.tolist(), "perfil": perfil}
