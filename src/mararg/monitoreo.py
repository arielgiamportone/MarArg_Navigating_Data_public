"""Monitoreo en producción: cada mes se guarda lo que el modelo pronosticó y, cuando llegan los datos, se compara.

    data/monitoreo/emitidos/<AAAA-MM>.csv   pronósticos emitidos con datos hasta ese mes (no se sobrescriben)
    data/monitoreo/error_produccion.csv     un registro por pronóstico ya observable
    data/monitoreo/resumen.csv              por horizonte: error del modelo frente al ingenuo y cobertura real

La evaluación con origen móvil dice cuánto *habría* acertado el modelo; esto dice cuánto acierta de verdad, con
pronósticos emitidos antes de conocer el dato.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from . import pronostico as P


def registrar_emision(pronosticos: pd.DataFrame, datos_hasta: str | pd.Timestamp, carpeta: Path) -> Path | None:
    """Guarda la emisión del mes. Si ya existe no la toca: lo emitido no se reescribe."""
    carpeta = Path(carpeta) / "emitidos"
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"{pd.Timestamp(datos_hasta):%Y-%m}.csv"
    if ruta.exists():
        return None
    p = pronosticos.copy()
    p["fecha"] = pd.to_datetime(p["fecha"]).dt.strftime("%Y-%m-%d")
    p[["pronostico", "inf80", "sup80"]] = p[["pronostico", "inf80", "sup80"]].round(1)
    p.to_csv(ruta, index=False)
    return ruta


def comparar(carpeta: Path, mensual: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Cruza cada emisión con lo observado. El ingenuo de referencia usa el mismo mes del año anterior, que ya se
    conocía al emitir (horizonte ≤ 12)."""
    filas = []
    cache: dict[tuple[str, str], pd.Series] = {}
    for ruta in sorted((Path(carpeta) / "emitidos").glob("*.csv")):
        emision = pd.Timestamp(ruta.stem + "-01")
        e = pd.read_csv(ruta, parse_dates=["fecha"])
        for (dim, valor), g in e.groupby(["dimension", "valor"]):
            if (dim, valor) not in cache:
                cache[(dim, valor)] = P.serie(mensual, dim, valor)
            y = cache[(dim, valor)]
            for _, r in g.iterrows():
                if r["fecha"] not in y.index:
                    continue  # todavía no observado
                ingenuo = y.get(r["fecha"] - pd.DateOffset(years=1), np.nan)
                filas.append({
                    "emision": emision.strftime("%Y-%m"), "serie": r["serie"], "dimension": dim, "valor": valor,
                    "modelo": r["modelo"], "fecha": r["fecha"].strftime("%Y-%m-%d"),
                    "horizonte": (r["fecha"].year - emision.year) * 12 + r["fecha"].month - emision.month,
                    "observado": float(y[r["fecha"]]), "pronostico": float(r["pronostico"]),
                    "ingenuo": float(ingenuo), "dentro80": bool(r["inf80"] <= y[r["fecha"]] <= r["sup80"]),
                })
    err = pd.DataFrame(filas, columns=["emision", "serie", "dimension", "valor", "modelo", "fecha", "horizonte",
                                       "observado", "pronostico", "ingenuo", "dentro80"])
    if err.empty:
        return err, pd.DataFrame(columns=["horizonte", "n", "mae_modelo", "mae_ingenuo", "ratio", "cobertura80"])
    err["ae_modelo"] = (err["observado"] - err["pronostico"]).abs()
    err["ae_ingenuo"] = (err["observado"] - err["ingenuo"]).abs()
    res = err.groupby("horizonte").agg(n=("serie", "size"), mae_modelo=("ae_modelo", "mean"),
                                       mae_ingenuo=("ae_ingenuo", "mean"), cobertura80=("dentro80", "mean"))
    res["ratio"] = res["mae_modelo"] / res["mae_ingenuo"]
    return err, res.reset_index()


def actualizar(carpeta: Path, mensual: pd.DataFrame) -> pd.DataFrame:
    err, res = comparar(carpeta, mensual)
    err.to_csv(Path(carpeta) / "error_produccion.csv", index=False)
    res.to_csv(Path(carpeta) / "resumen.csv", index=False)
    return res
