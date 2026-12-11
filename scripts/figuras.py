"""Figuras del README (assets/*.webp). Uso: uv run --with matplotlib python scripts/figuras.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from _estilo import C, ejes, guardar, plt  # noqa: E402

plt.rcParams["axes.axisbelow"] = True

from mararg import indicadores as I  # noqa: E402
from mararg import pronostico as P  # noqa: E402

R = Path(__file__).resolve().parents[1]
m = pd.read_parquet(R / "data/processed/mensual.parquet")
A = str(R / "assets")
hasta = m[m["completo"]]["fecha"].max()
fuente = f"Fuente: MAGyP (2010-2019) y SSPyA (2020-{hasta:%m/%Y}). Nov. y dic. de 2019 estimados."

# 1. Serie total
y = P.serie(m, "total", "Total") / 1000
fig, a = plt.subplots(figsize=(11, 4.2))
a.plot(y.index, y, color=C["economia-azul"], lw=1, alpha=.65, label="mensual")
a.plot(y.index, y.rolling(12).mean(), color=C["ia"], lw=2.6, label="media móvil 12 meses")
a.axvline(pd.Timestamp("2020-01-01"), color="#64748b", ls=":", lw=1.2)
a.text(pd.Timestamp("2020-03-01"), y.max() * .97, "desde 2020: tablas de la SSPyA", color="#94a3b8", fontsize=10.5)
a.set_ylabel("miles de t"); a.legend(loc="lower right", ncol=2)
ejes(a, "Desembarques de la pesca marítima argentina, 2010-2026")
guardar(fig, A + "/serie-total", fuente)

# 2. Puertos, últimos 12 meses
u = I.ultimos_12(m, "puerto").head(10).iloc[::-1]
fig, a = plt.subplots(figsize=(11, 4.6))
colores = [C["economia-azul"] if v >= 0 else C["rojo"] for v in u["variacion_pct"].fillna(0)]
a.barh(u.index, u["toneladas_12m"] / 1000, color=colores)
for i, (t, v) in enumerate(zip(u["toneladas_12m"], u["variacion_pct"], strict=True)):
    a.text(t / 1000 + 3, i, f"{t / 1000:,.0f} mil t  ({v:+.0f} %)".replace(",", "."), va="center", fontsize=11,
           color="#cbd5e1")
a.set_xlim(0, u["toneladas_12m"].max() / 1000 * 1.32); a.set_xlabel("miles de toneladas")
ejes(a, f"Diez primeros puertos, 12 meses hasta {hasta:%m/%Y} (variación interanual)")
a.grid(axis="y", visible=False)
guardar(fig, A + "/puertos", fuente)

# 3. Pronóstico: MASE por serie y modelo
ev = pd.read_csv(R / "data/processed/evaluacion.csv")
piv = ev.pivot_table(index="valor", columns="modelo", values="MASE", sort=False)[list(P.MODELOS)]
fig, a = plt.subplots(figsize=(11, 5))
x = np.arange(len(piv)); w = .26
for k, (mod, col) in enumerate(zip(P.MODELOS, ["#64748b", C["economia-azul"], C["ia"]], strict=True)):
    a.bar(x + (k - 1) * w, piv[mod], w, color=col, label=P.NOMBRES[mod])
a.set_xticks(x, piv.index, rotation=28, ha="right", fontsize=11)
a.set_ylabel("MASE (menos es mejor)")
a.legend(fontsize=10.5, loc="upper center", ncol=3, bbox_to_anchor=(.5, 1.0)); a.set_ylim(0, piv.max().max() * 1.22)
ejes(a, "Error de pronóstico a 12 meses, 36 orígenes móviles")
a.grid(axis="x", visible=False)
guardar(fig, A + "/pronostico", "Barras más bajas que la gris = el modelo mejora a repetir el mismo mes del año anterior.")
for f in Path(A).glob("*.png"):
    f.unlink()
print(sorted(p.name for p in Path(A).iterdir()))
