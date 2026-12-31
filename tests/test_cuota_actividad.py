"""Cuota frente a actividad: CITC de merluza hubbsi por buque y titular frente a las horas de pesca aparente."""
from pathlib import Path

import pandas as pd
import pytest

from mararg import web

P = Path(__file__).resolve().parents[1] / "data" / "processed"


@pytest.fixture(scope="module")
def ca():
    return web.cuota_actividad(pd.read_parquet(P / "cuotas_citc.parquet"), pd.read_parquet(P / "buques.parquet"), 2026)


def test_cuenta_todos_los_buques_y_toneladas(ca):
    assert len(ca["buques"]) == 151
    assert sum(v["buques"] for v in ca["resumen"].values()) == 151
    assert sum(v["t"] for v in ca["resumen"].values()) == pytest.approx(ca["total_t"], abs=1)
    assert ca["total_t"] == pytest.approx(301561.2, abs=1)


def test_siniestrados_no_cuentan_como_titulares(ca):
    assert ca["resumen"]["siniestrado"]["buques"] == 2
    assert not any(t["titular"].upper().startswith("SINIESTRADO") for t in ca["titulares"])


def test_indice_promedio_ponderado_es_uno(ca):
    # el índice compara la parte de horas con la parte de cuota: ponderado por cuota, promedia 1
    b = [x for x in ca["buques"] if x["indice"] is not None]
    t = sum(x["t"] for x in b)
    assert sum(x["indice"] * x["t"] for x in b) / t == pytest.approx(1, abs=0.01)
