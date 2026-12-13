"""Pronóstico mensual de desembarques con validación temporal honesta.

Cada modelo se evalúa con origen móvil (rolling origin): se entrena con los datos hasta un mes y se pronostican los
12 siguientes, para muchos orígenes. La métrica es el MASE (error absoluto medio escalado por el del pronóstico
ingenuo estacional dentro de la muestra): menos de 1 mejora a «repetir el mismo mes del año anterior», más de 1
empeora. Se publica también cuando el modelo no gana.
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass

import numpy as np
import pandas as pd

MODELOS = ("ingenuo_estacional", "ets", "sarima")
NOMBRES = {"ingenuo_estacional": "Ingenuo estacional (mismo mes del año anterior)",
           "ets": "Suavizado exponencial (ETS, log)", "sarima": "SARIMA(1,0,1)(0,1,1)₁₂ (log)"}


def serie(mensual: pd.DataFrame, dimension: str, valor: str) -> pd.Series:
    """Serie mensual de meses completos. El archivo oficial de 2019 corta a mitad de noviembre y no trae
    diciembre: esos dos meses se estiman como el mismo mes de 2018 escalado por la variación enero-octubre
    2019/2018, y quedan listados en ``y.attrs["imputados"]``."""
    m = mensual[(mensual["dimension"] == dimension) & (mensual["valor"] == valor)]
    y = m[m["completo"]].set_index("fecha")["toneladas"]
    y = y.reindex(pd.date_range(m["fecha"].min(), m[m["completo"]]["fecha"].max(), freq="MS"))
    imputados = []
    for hueco in (pd.Timestamp("2019-11-01"), pd.Timestamp("2019-12-01")):
        if hueco in y.index:
            a19, a18 = y["2019-01":"2019-10"].sum(), y["2018-01":"2018-10"].sum()
            base = y.get(hueco - pd.DateOffset(years=1), np.nan)
            y[hueco] = base * (a19 / a18) if a18 > 0 and not pd.isna(base) else 0.0
            imputados.append(hueco)
    y = y.fillna(0.0)  # un mes sin desembarques en un puerto o especie es 0, no un dato faltante
    y.attrs["imputados"] = imputados
    y.name = valor
    return y


def _escala(y: pd.Series) -> float:
    d = (y - y.shift(12)).abs().dropna()
    return float(d.mean()) if len(d) and d.mean() > 0 else np.nan


@dataclass
class Ajuste:
    """Modelo ya ajustado a una serie. Se puede guardar con joblib (es lo que publica el registro) y
    pronosticar después sin volver a ajustar."""
    modelo: str
    ultimo: pd.Timestamp
    resultado: object = None          # resultado de statsmodels (ets)
    ly: pd.Series | None = None       # log1p de la serie y parámetros estimados (sarima): se vuelve a filtrar al
    params: np.ndarray | None = None  # pronosticar, sin optimizar; guardar el resultado entero ocupa ~11 MB
    base: np.ndarray | None = None    # últimos 12 meses (ingenuo estacional)
    cuantiles: tuple[float, float] = (0.0, 0.0)
    sd: float = 0.0
    # intervalo calibrado (ver ``calibrar_intervalo``): cuantiles 10 y 90 % del error en log1p por horizonte,
    # medidos en la evaluación con origen móvil. None = se usa el intervalo propio del modelo.
    calibracion: np.ndarray | None = None

    def predecir(self, h: int = 12) -> pd.DataFrame:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return self._predecir(h)

    def _predecir(self, h: int) -> pd.DataFrame:
        if self.modelo == "ingenuo_estacional":
            media = np.resize(self.base, h)
            inf, sup = np.maximum(media + self.cuantiles[0], 0), media + self.cuantiles[1]
        elif self.modelo == "ets":
            ml = np.asarray(self.resultado.forecast(h))
            media, inf, sup = np.expm1(ml), np.expm1(ml - 1.2816 * self.sd).clip(0), np.expm1(ml + 1.2816 * self.sd)
        elif self.modelo == "sarima":
            pr = _sarimax(self.ly).filter(self.params).get_forecast(h)
            ci = np.asarray(pr.conf_int(alpha=0.2))
            media, inf, sup = np.expm1(np.asarray(pr.predicted_mean)), np.expm1(ci[:, 0]).clip(0), np.expm1(ci[:, 1])
        else:
            raise ValueError(self.modelo)
        if self.calibracion is not None:
            q = self.calibracion[np.minimum(np.arange(h), len(self.calibracion) - 1)]  # más allá: el último
            z = np.log1p(np.clip(media, 0, None))
            inf, sup = np.expm1(z + q[:, 0]).clip(0), np.expm1(z + q[:, 1])
        idx = pd.date_range(self.ultimo + pd.offsets.MonthBegin(1), periods=h, freq="MS")
        return pd.DataFrame({"pronostico": media, "inf80": inf, "sup80": sup}, index=idx)


def _sarimax(ly: pd.Series):
    from statsmodels.tsa.statespace.sarimax import SARIMAX
    return SARIMAX(ly, order=(1, 0, 1), seasonal_order=(0, 1, 1, 12))


def ajustar(y: pd.Series, modelo: str = "ets") -> Ajuste:
    if modelo == "ingenuo_estacional":
        err = (y - y.shift(12)).dropna().to_numpy()
        q = np.quantile(err, [0.1, 0.9]) if len(err) else np.array([0.0, 0.0])
        return Ajuste(modelo, y.index[-1], base=y.iloc[-12:].to_numpy(), cuantiles=(float(q[0]), float(q[1])))
    # se ajusta sobre un array con su índice de fechas fijo: el resultado no depende de la versión de pandas
    ly = pd.Series(np.log1p(y.to_numpy()), index=pd.DatetimeIndex(y.index, freq="MS"))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if modelo == "ets":
            from statsmodels.tsa.holtwinters import ExponentialSmoothing
            r = ExponentialSmoothing(ly, trend="add", damped_trend=True, seasonal="add",
                                     seasonal_periods=12, initialization_method="estimated").fit()
            return Ajuste(modelo, y.index[-1], resultado=r, sd=float(np.std(r.resid)))
        if modelo == "sarima":
            r = _sarimax(ly).fit(disp=False)
            return Ajuste(modelo, y.index[-1], ly=ly, params=np.asarray(r.params))
    raise ValueError(modelo)


def _ajustar(y: pd.Series, modelo: str, h: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Devuelve (media, inferior 80 %, superior 80 %) para los h meses siguientes."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        f = ajustar(y, modelo).predecir(h)
    return f["pronostico"].to_numpy(), f["inf80"].to_numpy(), f["sup80"].to_numpy()


def pronosticar(y: pd.Series, modelo: str = "ets", h: int = 12) -> pd.DataFrame:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return ajustar(y, modelo).predecir(h)


@dataclass
class Evaluacion:
    serie: str
    resumen: pd.DataFrame   # por modelo: MASE, cobertura del intervalo 80 %, n
    detalle: pd.DataFrame   # por modelo, origen y horizonte


COLUMNAS = ["modelo", "origen", "horizonte", "observado", "pronostico", "inf80", "sup80", "ae", "escala",
            "dentro80"]


def _detalle(y: pd.Series, cortes, modelos, h: int) -> pd.DataFrame:
    filas = []
    for corte in cortes:
        entreno, prueba = y.iloc[:corte], y.iloc[corte:corte + h]
        esc = _escala(entreno)
        for modelo in modelos:
            try:
                media, inf, sup = _ajustar(entreno, modelo, len(prueba))
            except Exception:  # un ajuste que no converge cuenta como fallo del modelo, no del banco
                continue
            for k, (obs, p, lo, hi) in enumerate(zip(prueba.to_numpy(), media, inf, sup, strict=True), start=1):
                filas.append({"modelo": modelo, "origen": entreno.index[-1], "horizonte": k,
                              "observado": obs, "pronostico": p, "inf80": lo, "sup80": hi, "ae": abs(obs - p),
                              "escala": esc, "dentro80": lo <= obs <= hi})
    return pd.DataFrame(filas, columns=COLUMNAS)


def _cortes(y: pd.Series, origenes: int, h: int, minimo: int) -> list[int]:
    """Los últimos ``origenes`` meses con al menos ``h`` meses observados detrás."""
    return [c for c in range(len(y) - h - origenes + 1, len(y) - h + 1) if c >= minimo]


def evaluar(y: pd.Series, origenes: int = 36, h: int = 12, minimo: int = 60) -> Evaluacion:
    """Origen móvil: los últimos ``origenes`` meses con al menos ``h`` meses observados detrás."""
    d = _detalle(y, _cortes(y, origenes, h, minimo), MODELOS, h)
    d["ase"] = d["ae"] / d["escala"]
    r = d.groupby("modelo").agg(MASE=("ase", "mean"), cobertura80=("dentro80", "mean"),
                                n=("ase", "size")).reindex(list(MODELOS))
    return Evaluacion(y.name, r, d)


# --- Intervalo calibrado ------------------------------------------------------------------------------------------
# El intervalo propio de cada modelo supone errores que no siempre se cumplen: en la evaluación su cobertura va del
# 45 al 100 % según la serie. La alternativa son los cuantiles 10 y 90 % del error observado (en log1p) por
# horizonte. Ninguna de las dos gana en todas las series, así que se elige una por serie, como el modelo, con el
# interval score de Winkler (ancho + penalización por quedar fuera) medido de forma secuencial: para pronosticar
# desde un origen solo se usan errores cuyo mes ya estaba observado en ese origen.

ALFA = 0.2


def winkler(lo, hi, y, alfa: float = ALFA):
    lo, hi, y = np.asarray(lo, float), np.asarray(hi, float), np.asarray(y, float)
    return (hi - lo) + (2 / alfa) * (np.clip(lo - y, 0, None) + np.clip(y - hi, 0, None))


def _cuantiles(errores: pd.DataFrame, h: int, minimo: int) -> np.ndarray | None:
    """Cuantiles (10 %, 90 %) del error en log1p para cada horizonte 1..h; None si algún horizonte tiene menos de
    ``minimo`` errores."""
    q = []
    for k in range(1, h + 1):
        e = errores.loc[errores["horizonte"] == k, "e"].to_numpy()
        if len(e) < minimo:
            return None
        q.append(np.quantile(e, [ALFA / 2, 1 - ALFA / 2]))
    return np.array(q)


@dataclass
class Calibracion:
    usar: bool                       # True: el intervalo calibrado gana al del modelo
    cuantiles: np.ndarray | None     # para Ajuste.calibracion, calculados con todos los errores
    resumen: dict                    # cobertura e interval score (relativo a la media observada) de cada intervalo


def calibrar_intervalo(y: pd.Series, modelo: str, detalle: pd.DataFrame, h: int = 12, prueba: int = 36,
                       calentamiento: int = 36, minimo_corte: int = 36, minimo_errores: int = 24,
                       minimo_prueba: int = 120) -> Calibracion:
    """Decide si el modelo elegido publica su intervalo o el calibrado.

    ``detalle`` es el de ``evaluar`` (se usan sus filas de ``modelo``); se le suman ``calentamiento`` orígenes
    anteriores, con al menos ``minimo_corte`` meses de entrenamiento, para tener errores con los que calibrar.
    Con menos de ``minimo_prueba`` pronósticos evaluados (flotas, con datos solo desde 2020) la comparación es
    ruido y se queda el intervalo del modelo."""
    d = detalle[detalle["modelo"] == modelo].drop(columns=["ase"], errors="ignore")
    if len(d):
        primero = y.index.get_loc(d["origen"].min()) + 1
        previos = [c for c in range(primero - calentamiento, primero) if c >= minimo_corte]
        d = pd.concat([_detalle(y, previos, (modelo,), h), d], ignore_index=True)
    d = d.assign(e=np.log1p(d["observado"].clip(lower=0)) - np.log1p(d["pronostico"].clip(lower=0)))
    d["objetivo"] = [o + pd.DateOffset(months=int(k)) for o, k in zip(d["origen"], d["horizonte"], strict=True)]
    origenes = sorted(d["origen"].unique())[-prueba:]
    filas = []
    for o in origenes:
        pasado = d[d["objetivo"] <= o]
        q = _cuantiles(pasado, h, minimo_errores)
        for r in d[d["origen"] == o].itertuples():
            lo, hi = r.inf80, r.sup80
            if q is not None:
                z = np.log1p(max(r.pronostico, 0))
                lo, hi = max(np.expm1(z + q[r.horizonte - 1, 0]), 0), np.expm1(z + q[r.horizonte - 1, 1])
            filas.append((r.observado, r.inf80, r.sup80, lo, hi, q is not None))
    t = pd.DataFrame(filas, columns=["y", "lo_m", "hi_m", "lo_c", "hi_c", "calibrable"])
    t = t[t["calibrable"]]
    if t.empty:
        return Calibracion(False, None, {"n": 0})
    esc = float(t["y"].mean()) or 1.0
    res = {"n": int(len(t)),
           "cobertura80_modelo": float(((t.lo_m <= t.y) & (t.y <= t.hi_m)).mean()),
           "cobertura80_calibrado": float(((t.lo_c <= t.y) & (t.y <= t.hi_c)).mean()),
           "interval_score_modelo": float(winkler(t.lo_m, t.hi_m, t.y).mean() / esc),
           "interval_score_calibrado": float(winkler(t.lo_c, t.hi_c, t.y).mean() / esc)}
    usar = res["n"] >= minimo_prueba and res["interval_score_calibrado"] < res["interval_score_modelo"]
    return Calibracion(usar, _cuantiles(d, h, minimo_errores) if usar else None, res)
