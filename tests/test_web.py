"""Exportación a JSON para la web estática: estructura y coherencia con los datos procesados."""
import json
from pathlib import Path

import pytest

from mararg import web

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def salida(tmp_path_factory):
    d = tmp_path_factory.mktemp("web")
    # sin carpeta de modelo local ni red: el pronóstico puede faltar y la web cae a la API
    tam = web.exportar(RAIZ / "data" / "processed", d, modelo=d / "sin-modelo", monitoreo=None)
    return d, tam


def _leer(d, nombre):
    return json.loads((d / nombre).read_text(encoding="utf-8"))


def test_archivos_y_meta(salida):
    d, tam = salida
    for f in ("meta.json", "series.json", "anual.json", "puertos.json", "especies.json", "flotas.json",
              "buques.json", "buques_esfuerzo.json"):
        assert f in tam and (d / f).exists()
    meta = _leer(d, "meta.json")
    assert {f["id"] for f in meta["fuentes"]} == {"magyp", "sspya_informe", "sspya", "citc", "gfw", "indec"}
    p = meta["portada"]
    assert p["pico"] == {"anio": 1997, "t": pytest.approx(1341896.1, abs=1)}
    assert "promedio_2010_2019" in p and p["buques_citc"] == 161


def test_series_alineadas_y_anual_sin_hueco_en_total(salida):
    d, _ = salida
    s = _leer(d, "series.json")
    n = len(s["fechas"])
    assert all(len(v) == n for dim in s["series"].values() for v in dim.values())
    anual = _leer(d, "anual.json")["series"]
    total = anual["total"]["Total"]
    assert "1997" in total and all(str(a) in total for a in range(2000, 2010))  # 2000-2009: informe de la SSPyA
    assert all(str(a) in anual["especie"]["Merluza hubbsi"] for a in range(2000, 2014))
    assert not any(str(a) in v for dim in ("puerto", "flota") for v in anual[dim].values() for a in range(2000, 2008))
    assert "2008" in anual["puerto"]["Mar del Plata"] and "2008" in anual["flota"]["Poteros"]


def test_buques_con_cuota_y_ais(salida):
    d, _ = salida
    b = _leer(d, "buques.json")
    ids = [x["id"] for x in b]
    assert len(ids) == len(set(ids))
    con_cuota = [x for x in b if x["cuotas"]]
    assert len(con_cuota) == 161
    assert all(x["id"].startswith("m") for x in con_cuota)
    assert sum(1 for x in con_cuota if x["gfw"]) >= 150
    esf = _leer(d, "buques_esfuerzo.json")
    assert all(len(v) == len(esf["fechas"]) for v in esf["por_buque"].values())
