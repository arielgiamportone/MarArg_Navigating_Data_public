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


def evaluar(y: pd.Series, origenes: int = 36, h: int = 12, minimo: int = 60) -> Evaluacion:
    """Origen móvil: los últimos ``origenes`` meses con al menos ``h`` meses observados detrás."""
    filas = []
    ultimos = range(len(y) - h - origenes + 1, len(y) - h + 1)
    for corte in ultimos:
        if corte < minimo:
            continue
        entreno, prueba = y.iloc[:corte], y.iloc[corte:corte + h]
        esc = _escala(entreno)
        for modelo in MODELOS:
            try:
                media, inf, sup = _ajustar(entreno, modelo, len(prueba))
            except Exception:  # un ajuste que no converge cuenta como fallo del modelo, no del banco
                continue
            for k, (obs, p, lo, hi) in enumerate(zip(prueba.to_numpy(), media, inf, sup, strict=True), start=1):
                filas.append({"modelo": modelo, "origen": entreno.index[-1], "horizonte": k,
                              "observado": obs, "pronostico": p, "ae": abs(obs - p), "escala": esc,
                              "dentro80": lo <= obs <= hi})
    d = pd.DataFrame(filas, columns=["modelo", "origen", "horizonte", "observado", "pronostico", "ae", "escala",
                                     "dentro80"])
    d["ase"] = d["ae"] / d["escala"]
    r = d.groupby("modelo").agg(MASE=("ase", "mean"), cobertura80=("dentro80", "mean"),
                                n=("ase", "size")).reindex(list(MODELOS))
    return Evaluacion(y.name, r, d)
