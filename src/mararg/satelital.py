"""Estimación satelital del mes: los desembarques de una especie a partir de las horas de pesca aparente (AIS) de la
flota que la pesca, en el mismo mes.

No es un pronóstico a futuro: las horas de un mes solo se conocen cuando ese mes pasó, y con dos o más meses de
desfase no dicen nada de los desembarques. Sirve para estimar el mes recién terminado antes de que la Subsecretaría
lo cierre y, sobre todo, como **control cruzado** independiente del dato oficial.

Modelo: regresión de ``log(1 + toneladas)`` sobre ``log(1 + horas)`` con un efecto por mes, ajustada desde 2020 (hay
AIS desde entonces). Se evalúa con origen móvil desde 2022: cada mes se estima solo con lo anterior y se compara con el
ingenuo estacional (el mismo mes del año anterior) y con un SARIMA a un mes. Solo se publica para las especies en las
que la estimación le gana a los dos (ver ``ESPECIES``).

Intervalo del 80 %: conformal adaptativo. Los errores fuera de muestra de los últimos 24 meses, escalados por
``sqrt(estimación + 1000)``, dan el ancho con el cuantil corregido por el tamaño de la muestra (``ceil((n+1)·0,8)/n``);
y el nivel se ajusta mes a mes (Gibbs y Candès, 2021): si el dato quedó fuera, el siguiente intervalo se ensancha, si
quedó dentro, se angosta un poco, con paso ``GAMMA``. Separar los errores por temporada alta y baja se probó y no mejoró
la cobertura (en langostino la empeoró). Se publica la cobertura medida.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

DESDE = "2020-01-01"
EVALUAR_DESDE = "2022-01-01"
K = 1000.0          # toneladas: que el intervalo no se anule en los meses sin pesca
VENTANA = 24        # meses de errores fuera de muestra para calibrar el intervalo
GAMMA = 0.05        # paso del ajuste adaptativo del nivel del intervalo
OBJETIVO = 0.8
# especie → (flota que la pesca, descripción). Todas pasan por la misma regla cada mes; hoy la merluza hubbsi no le gana
# al SARIMA a un mes y queda como descartada (se informa, no se publica).
ESPECIES = {
    "Merluza hubbsi": ("cuota_merluza", "buques con cuota de merluza hubbsi, en la ZEE"),
    "Calamar Illex": ("potera", "poteros de bandera argentina en la ZEE"),
    # el langostino no tiene cuota individual: su flota son los arrastreros sin ninguna CITC (así quedan fuera los de
    # merluza y también los vieiristas, que son arrastreros con cuota de vieira)
    "Langostino": ("arrastre_sin_cuota", "arrastreros de bandera argentina sin cuota individual, en la ZEE"),
}


def esfuerzo_flota(flota: str, cat: pd.DataFrame, esfuerzo: pd.DataFrame, cuotas: pd.DataFrame) -> pd.Series:
    """Horas de pesca aparente por mes de la flota indicada (buques de bandera argentina, en la ZEE)."""
    if flota == "potera":
        ids = set(cat.loc[cat["arte"] == "Potera", "vesselId"].dropna())
    elif flota == "cuota_merluza":
        mat = set(cuotas.loc[cuotas["especie"] == "Merluza hubbsi", "matricula"])
        ids = set(cat.loc[cat["matricula"].isin(mat), "vesselId"].dropna())
    elif flota == "arrastre_sin_cuota":
        con = set(cat.loc[cat["matricula"].isin(set(cuotas["matricula"])), "vesselId"].dropna())
        ids = set(cat.loc[(cat["arte"] == "Arrastre") & ~cat["vesselId"].isin(con), "vesselId"].dropna())
    elif flota == "arrastre_sin_merluza":
        mat = set(cuotas.loc[cuotas["especie"] == "Merluza hubbsi", "matricula"])
        con = set(cat.loc[cat["matricula"].isin(mat), "vesselId"].dropna())
        ids = set(cat.loc[(cat["arte"] == "Arrastre") & ~cat["vesselId"].isin(con), "vesselId"].dropna())
    else:
        raise ValueError(flota)
    idx = pd.date_range(DESDE, esfuerzo["fecha"].max(), freq="MS")
    return esfuerzo[esfuerzo["vesselId"].isin(ids)].groupby("fecha")["horas"].sum().reindex(idx).fillna(0)


def _ajustar(y: pd.Series, le: pd.Series) -> np.ndarray:
    M = pd.get_dummies(y.index.month).astype(float).reindex(columns=range(1, 13), fill_value=0).values
    A = np.column_stack([np.ones(len(y)), le[y.index].values, M[:, 1:]])
    coef, *_ = np.linalg.lstsq(A, np.log1p(y.values), rcond=None)
    return coef


def _estimar(coef: np.ndarray, le_t: float, mes: int) -> float:
    mt = np.zeros(11)
    if mes > 1:
        mt[mes - 2] = 1.0
    return float(np.expm1(coef @ np.concatenate([[1.0, le_t], mt])))


def meses_completos(e: pd.Series, descargado: str | None, demora_dias: int = 5) -> pd.Series:
    """Deja solo los meses de esfuerzo cerrados: terminados al menos ``demora_dias`` antes de la descarga (GFW procesa
    el AIS con unos días de demora)."""
    if not descargado:
        return e
    limite = pd.Timestamp(descargado) - pd.Timedelta(days=demora_dias)
    return e[[(t + pd.offsets.MonthEnd(0)) <= limite for t in e.index]]


def evaluar(y: pd.Series, e: pd.Series, con_sarima: bool = True) -> dict:
    """Origen móvil: estimación, intervalo y errores mes a mes desde 2022, y la estimación de los meses con esfuerzo
    pero sin desembarque completo todavía. ``y``: toneladas por mes (meses completos); ``e``: horas por mes."""
    from statsmodels.tsa.statespace.sarimax import SARIMAX

    le = np.log1p(e)
    ultimo_e = e.index.max()
    filas, pasados = [], []
    alfa = 1 - OBJETIVO
    for t in pd.date_range(EVALUAR_DESDE, ultimo_e, freq="MS"):
        h = y[(y.index < t) & (y.index >= DESDE)]
        if len(h) < 24:
            continue
        pred = _estimar(_ajustar(h, le), le[t], t.month)
        s = np.sqrt(pred + K)
        u = pasados[-VENTANA:]
        q = None
        if len(u) >= 12:
            nivel = np.ceil((len(u) + 1) * (1 - alfa)) / len(u)
            q = float(np.quantile(u, nivel)) if nivel < 1 else float(max(u)) * 1.2
        obs = float(y[t]) if t in y.index else None
        fila = {"mes": f"{t:%Y-%m}", "observado": obs, "estimado": pred, "horas": float(e[t]),
                "inf80": max(pred - q * s, 0.0) if q is not None else None,
                "sup80": pred + q * s if q is not None else None}
        if obs is not None:
            fila["ingenuo"] = float(y.get(t - pd.DateOffset(years=1), np.nan))
            if con_sarima:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    hist = y[y.index < t]
                    p = SARIMAX(np.log1p(hist), order=(1, 0, 1), seasonal_order=(0, 1, 1, 12)).fit(disp=False)
                    fila["sarima"] = float(np.expm1(p.forecast(1).iloc[0]))
            if q is not None:  # ajuste adaptativo: el nivel sube si el dato quedó fuera
                dentro = fila["inf80"] <= obs <= fila["sup80"]
                alfa = min(max(alfa + GAMMA * ((1 - OBJETIVO) - (0.0 if dentro else 1.0)), 0.01), 0.5)
            pasados.append(abs(obs - pred) / s)
        filas.append(fila)
    d = pd.DataFrame(filas)
    ev = d.dropna(subset=["observado"])
    mae = {k: float((ev[k] - ev["observado"]).abs().mean()) for k in ("estimado", "ingenuo", "sarima") if k in ev}
    con_int = ev.dropna(subset=["inf80"])
    cobertura = float(((con_int["observado"] >= con_int["inf80"]) & (con_int["observado"] <= con_int["sup80"])).mean())
    metodos = [k for k in ("estimado", "ingenuo", "sarima") if k in ev]
    por_anio = {int(a): {k: float((g[k] - g["observado"]).abs().mean()) for k in metodos}
                for a, g in ev.groupby(ev["mes"].str[:4].astype(int))}
    return {"filas": filas, "mae": mae, "cobertura80": cobertura, "n": int(len(ev)), "n_intervalo": int(len(con_int)),
            "por_anio": por_anio}
