"""Exportaciones pesqueras (INDEC): agrupamiento por especie, lectura del secreto estadístico y resumen web."""
from pathlib import Path

import pytest

from mararg import comex, web

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"


@pytest.mark.parametrize("desc,grupo", [
    ("Camarones, langostinos y otros decápodos excluidos de agua fría,enteros,congelados", "Langostino"),
    ("Calamares y potas congelados", "Calamar"),
    ("Filetes de merluzas(Merluccius spp., Urophycis spp.)congelados", "Merluza"),
    ("Merluzas negras congeladas evisceradas,sin cabeza ni cola  excluido en filetes", "Merluza negra"),
    ("Sábalos congelados excluido en filetes", "Agua dulce (excluido)"),
    ("Harina,polvo y 'pellets' de pescado excluidos p/alimentación humana", "Harina y aceite de pescado"),
    ("Rayas congeladas excluido en filetes", "Otros pescados y mariscos"),
])
def test_grupo(desc, grupo):
    assert comex.grupo(desc) == grupo


def test_numeros_y_secreto():
    assert comex._num("1.234.567,50") == pytest.approx(1234567.5)
    assert comex._num("s3") is None and comex._num("s") is None


@pytest.fixture(scope="module")
def x():
    return comex.construir(RAW)


def test_totales_2025(x):
    a = x[x["fecha"].dt.year == 2025]
    usd = a.groupby("grupo")["usd"].sum() / 1e6
    assert usd["Langostino"] == pytest.approx(867.5, abs=1)
    assert usd["Calamar"] == pytest.approx(550.4, abs=1)
    assert a["usd"].sum() / 1e6 == pytest.approx(1951.0, abs=5)  # capítulo 03, 1504, 1604-1605 y 2301.20
    assert a["secreto"].notna().mean() > 0.5  # la mayoría de las celdas producto × país tienen secreto


def test_resumen_web_sin_agua_dulce(x):
    r = web.exportaciones(x)
    nombres = [g["grupo"] for g in r["grupos"]]
    assert "Agua dulce (excluido)" not in nombres and nombres[-1] == "Otros pescados y mariscos"
    assert abs(sum(g["pct"] for g in r["grupos"]) - 100) < 0.5
    assert all(d["pais"] != "Confidencial" for d in r["destinos"])
    assert r["grupos"][0]["ficha"] == "langostino"
