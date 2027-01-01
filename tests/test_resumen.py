"""Resumen del mes: frases generadas a partir de los datos, sin interpretación."""
from pathlib import Path

import pandas as pd

from mararg import web

P = Path(__file__).resolve().parents[1] / "data" / "processed"


def test_resumen_basico():
    m = pd.read_parquet(P / "mensual.parquet")
    r = web.resumen(m)
    ids = [i["id"] for i in r["items"]]
    assert ids[:3] == ["desembarques", "especie", "puerto"] and "calamar" in ids
    f = m.loc[(m["dimension"] == "total") & m["completo"], "fecha"].max()
    assert r["mes"] == f"{f:%Y-%m}"
    d = r["items"][0]
    assert d["texto"].startswith(f"En {web.MESES_ES[f.month - 1]} de {f.year}")
    esp = r["items"][1]
    assert all(x["dif_t"] > 0 for x in esp["sube"]) and all(x["dif_t"] < 0 for x in esp["baja"])


def test_formatos():
    assert web._es(1234567.891, 1) == "1.234.567,9"
    assert web._pct_txt(-3.25) == "−3,2 %" or web._pct_txt(-3.25) == "−3,3 %"
    assert web._pct_txt(None) == "sin comparación"
    assert web._min("Calamar Illex") == "calamar Illex"


def test_rss_valido():
    import xml.etree.ElementTree as ET

    m = pd.read_parquet(P / "mensual.parquet")
    r = web.resumen(m)
    x = ET.fromstring(web.rss([r, {**r, "mes": "2026-10", "etiqueta": "octubre de 2026"}]))
    items = x.findall("./channel/item")
    assert [i.findtext("title") for i in items] == [f"Resumen de {r['etiqueta']}", "Resumen de octubre de 2026"]
    assert items[0].findtext("link").endswith(f"#/resumen/{r['mes']}")
    assert "09 " in items[0].findtext("pubDate")
