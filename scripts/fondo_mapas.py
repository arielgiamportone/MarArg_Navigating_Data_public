"""Fondo de los mapas de la web, sin rótulos: tierra firme y límites de países de Natural Earth (dominio público).

    uv run --with shapely python scripts/fondo_mapas.py [ruta a ne_10m_admin_0_countries.geojson]

Sin argumento, baja el archivo de Natural Earth (escala 1:10 millones). Recorta la región del Atlántico sudoccidental,
simplifica a ~500 m y escribe ``web/datos/costa.json`` solo con geometrías: ningún nombre de país ni de lugar. Así los
mapas no dependen de un servidor de teselas ni muestran rótulos, y se colorean con el tema claro u oscuro.
"""
import json
import sys
import urllib.request
from pathlib import Path

from shapely.geometry import box, shape

RAIZ = Path(__file__).resolve().parents[1]
URL = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
       "ne_10m_admin_0_countries.geojson")
REGION = box(-82.0, -60.0, -38.0, -18.0)  # oeste, sur, este, norte

if len(sys.argv) > 1:
    fuente = json.loads(Path(sys.argv[1]).read_text())
else:
    with urllib.request.urlopen(URL, timeout=300) as r:
        fuente = json.loads(r.read())


def anillos(geom):
    out = []
    for p in getattr(geom, "geoms", [geom]):
        if p.geom_type != "Polygon" or p.area < 0.0005:
            continue
        out.append([[round(x, 3), round(y, 3)] for x, y in p.exterior.coords])
    return out


poligonos = []
for f in fuente["features"]:
    g = shape(f["geometry"])
    if not g.intersects(REGION):
        continue
    recorte = g.intersection(REGION).simplify(0.005, preserve_topology=True)
    poligonos += anillos(recorte)
(RAIZ / "web/datos/costa.json").write_text(json.dumps(
    {"fuente": "Natural Earth 1:10m (dominio público)", "poligonos": poligonos}, separators=(",", ":")))
print(f"{len(poligonos)} polígonos, {sum(len(p) for p in poligonos)} vértices")
