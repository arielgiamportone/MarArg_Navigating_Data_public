"""El manifiesto portal.yaml debe decir la verdad sobre el código: versión, endpoints y equivalencias."""
import re
import tomllib
from pathlib import Path

import pandas as pd
import pytest

yaml = pytest.importorskip("yaml")
RAIZ = Path(__file__).resolve().parents[1]
M = yaml.safe_load((RAIZ / "portal.yaml").read_text(encoding="utf-8"))


def test_version_igual_en_todas_partes():
    v = tomllib.loads((RAIZ / "pyproject.toml").read_text())["project"]["version"]
    cff = re.search(r"^version:\s*(\S+)", (RAIZ / "CITATION.cff").read_text(), re.M).group(1)
    assert M["version"] == v == cff.strip("\"'")
    assert f"## [{v}]" in (RAIZ / "CHANGELOG.md").read_text(encoding="utf-8")


def test_endpoints_y_version_de_la_api():
    api = (RAIZ / "api" / "main.py").read_text(encoding="utf-8")
    rutas = set(re.findall(r'@app\.get\("([^"]+)"\)', api))
    declarados = {e["ruta"] for e in M["interfaces"]["api"]["endpoints"]}
    assert declarados <= rutas
    assert {r for r in rutas if r != "/"} <= declarados
    assert f'version="{M["interfaces"]["api"]["version_api"]}"' in api


def test_relaciones_cubren_las_equivalencias():
    eq = pd.read_csv(RAIZ / "src" / "mararg" / "referencia" / "equivalencias.csv")
    assert set(eq["proyecto"]) == {r["proyecto"] for r in M["relaciones"]}
