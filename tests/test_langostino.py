"""Temporada de langostino."""
from pathlib import Path

import pandas as pd
import pytest

from mararg import satelital as S
from mararg import web

P = Path(__file__).resolve().parents[1] / "data" / "processed"


@pytest.fixture(scope="module")
def datos():
    return {n: pd.read_parquet(P / f"{n}.parquet") for n in ("mensual", "desembarques_1989_1999",
            "sspya_especie_puerto", "sspya_especie_flota", "buques", "gfw_esfuerzo", "cuotas_citc")}


def test_temporada(datos):
    d = datos
    r = web.langostino(d["mensual"], d["desembarques_1989_1999"], d["sspya_especie_puerto"], d["sspya_especie_flota"],
                       d["buques"], d["gfw_esfuerzo"], d["cuotas_citc"], "2026-12-15")
    assert sum(x or 0 for x in r["desembarques"]["2018"]) == pytest.approx(254905.8, abs=1)
    assert r["puertos"]["nombres"][:2] == ["Puerto Madryn", "Rawson"] and r["puertos"]["nombres"][-1] == "Otros"
    assert "Tangoneros" in r["flotas"]["nombres"]
    assert r["esfuerzo"]["fechas"][-1] == "2026-11"  # diciembre de 2026 todavía no estaba cerrado


def test_flota_langostinera_sin_vieiristas(datos):
    cat, cuo, e = datos["buques"], datos["cuotas_citc"], datos["gfw_esfuerzo"]
    vieira = set(cat.loc[cat["matricula"].isin(cuo.loc[cuo["especie"] == "Vieira patagónica", "matricula"]),
                         "vesselId"].dropna())
    assert e[e["vesselId"].isin(vieira)]["horas"].sum() > 0
    nueva = S.esfuerzo_flota("arrastre_sin_cuota", cat, e, cuo).sum()
    vieja = S.esfuerzo_flota("arrastre_sin_merluza", cat, e, cuo).sum()
    assert nueva < vieja
    con_cuota = set(cat.loc[cat["matricula"].isin(set(cuo["matricula"])), "vesselId"].dropna())
    ids = set(cat.loc[(cat["arte"] == "Arrastre") & ~cat["vesselId"].isin(con_cuota), "vesselId"].dropna())
    assert not ids & vieira
