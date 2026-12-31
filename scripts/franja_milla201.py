"""Calcula la franja «Milla 201» y el contorno de la ZEE para los mapas de la web.

    uv run --with shapely python scripts/franja_milla201.py

Entrada: ``data/raw/gfw/zee_8466.geojson.gz``, el contorno de la Zona Económica Exclusiva argentina (MarineRegions,
MRGID 8466) tal como lo entrega la API de Global Fishing Watch (``/v3/datasets/public-eez-areas/context-layers/8466``).

Salidas:
- ``src/mararg/referencia/milla201.geojson``: la franja de alta mar al este de la ZEE entre 38,5°S y 47,5°S, hasta
  50°O. Los límites norte y sur dejan afuera la Zona Común de Pesca con Uruguay y el área de Malvinas, para que la
  franja sea solo alta mar. Es la región que se le pide a GFW en ``mararg.gfw.descargar_milla201``.
- ``web/datos/zee_contorno.json``: el contorno de la ZEE simplificado (~1 km), para dibujarlo en los mapas.

La franja se calcula una vez y queda en el repo: así la descarga mensual no depende de shapely.
"""
import gzip
import json
from pathlib import Path

from shapely.geometry import box, mapping, shape

RAIZ = Path(__file__).resolve().parents[1]
CAJA = (-64.0, -47.5, -50.0, -38.5)  # oeste, sur, este, norte

zee = shape(json.loads(gzip.decompress((RAIZ / "data/raw/gfw/zee_8466.geojson.gz").read_bytes()))["geometry"]).buffer(0)
resto = box(*CAJA).difference(zee)
partes = sorted(getattr(resto, "geoms", [resto]), key=lambda p: -p.area)
alta = partes[0].simplify(0.01)  # la parte grande, al este; las otras son tierra firme
assert alta.bounds[0] > -62 and alta.area > 60, "la franja no quedó al este de la ZEE"
franja = {"type": "Feature", "properties": {
    "nombre": "Milla 201: alta mar al este de la ZEE argentina, 38,5°S-47,5°S, hasta 50°O",
    "fuente_zee": "MarineRegions MRGID 8466, vía Global Fishing Watch"},
    "geometry": json.loads(json.dumps(mapping(alta)))}
(RAIZ / "src/mararg/referencia/milla201.geojson").write_text(json.dumps(franja, separators=(",", ":")) + "\n")


def redondear(c):
    return [redondear(x) for x in c] if isinstance(c[0], list | tuple) else [round(c[0], 3), round(c[1], 3)]


contorno = zee.simplify(0.01)
anillos = [redondear(list(p.exterior.coords)) for p in getattr(contorno, "geoms", [contorno]) if p.area > 0.05]
(RAIZ / "web/datos/zee_contorno.json").write_text(json.dumps({"anillos": anillos, "franja": redondear(
    list(alta.exterior.coords))}, separators=(",", ":")))
print(f"franja: {alta.area:.1f} grados², {len(alta.exterior.coords)} vértices; contorno: {len(anillos)} anillos")
