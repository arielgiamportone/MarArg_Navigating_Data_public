"""Evalúa los modelos con origen móvil en las series principales y guarda data/processed/evaluacion.csv.

Uso: uv run python scripts/evaluar.py
"""
from pathlib import Path

import pandas as pd

from mararg import indicadores as I
from mararg import pronostico as P

D = Path(__file__).resolve().parents[1] / "data" / "processed"
m = pd.read_parquet(D / "mensual.parquet")
series = [("total", "Total")]
series += [("puerto", p) for p in I.ultimos_12(m, "puerto").index[:5]]
series += [("especie", e) for e in I.ultimos_12(m, "especie").index[:5]]
filas = []
for dim, valor in series:
    r = P.evaluar(P.serie(m, dim, valor)).resumen
    for modelo, f in r.iterrows():
        filas.append({"dimension": dim, "valor": valor, "modelo": modelo, **f.to_dict()})
    print(dim, valor, r["MASE"].round(2).to_dict())
pd.DataFrame(filas).to_csv(D / "evaluacion.csv", index=False)
