"""Precio frente a volumen: la variación del valor exportado separada en volumen y precio."""
from pathlib import Path

import pandas as pd
import pytest

from mararg import web

P = Path(__file__).resolve().parents[1] / "data" / "processed"


def test_descomposicion_multiplicativa():
    x = pd.read_parquet(P / "exportaciones.parquet")
    m = pd.read_parquet(P / "mensual.parquet")
    pv = web.precio_volumen(x, m, 2025)
    assert set(pv) == {"Langostino", "Calamar", "Merluza"}
    for g in pv.values():
        assert g["anios"][-1]["anio"] == 2025 and g["n"] == 8
        for a in g["anios"][1:]:
            v, q, p = a["var_valor_pct"] / 100, a["var_volumen_pct"] / 100, a["var_precio_pct"] / 100
            assert 1 + v == pytest.approx((1 + q) * (1 + p), abs=0.002)
    assert pv["Langostino"]["anios"][-1]["var_volumen_pct"] == pytest.approx(-22.5, abs=0.2)
