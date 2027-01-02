"""Distribución de cada especie: registros de presencia de GBIF en el Atlántico Sudoccidental, en celdas de 0,25°.

    uv run python scripts/distribucion_gbif.py [--solo CODIGO ...] [--max 3000]

Por cada especie con nombre científico busca su taxón en GBIF (species/match) y baja hasta --max registros con
coordenadas y sin problemas geoespaciales dentro de la caja 30°S-60°S, 70°O-45°O. Los cuenta por celda de 0,25° y guarda
web/datos/distribucion/<codigo>.json (celdas, total de registros en la caja, los usados, años, cuántos conjuntos de datos aportan y qué parte
el principal, y la búsqueda en GBIF para citar). Los registros de GBIF dicen dónde se observó la especie (buceo, museos,
campañas de investigación, capturas), no dónde se la pesca ni cuánto hay, y se concentran donde hubo más muestreo: la
web muestra solo presencia por celda, no la cantidad de registros. Las especies no cambian de lugar de un mes al otro: se corre a mano, no cada mes.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import math
import time
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parents[1]
UA = {"User-Agent": "MarArgBot/2.3 (https://github.com/arielgiamportone/MarArg_Navigating_Data_public; datos abiertos)"}
API = "https://api.gbif.org/v1"
CAJA = {"decimalLatitude": "-60,-30", "decimalLongitude": "-70,-45"}
CELDA = 0.25
EXTRA = {"vieira-tehuelche": "Aequipecten tehuelchus", "calamar-loligo": "Doryteuthis gahi", "navaja": "Ensis macha",
         "panopea": "Panopea abbreviata"}


def _get(url, **params):
    for intento in range(5):
        r = requests.get(url, params=params, headers=UA, timeout=90)
        if r.status_code not in (429, 503):
            r.raise_for_status()
            return r.json()
        time.sleep(5 * (intento + 1))
    r.raise_for_status()


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--solo", nargs="*")
    a.add_argument("--rehacer", action="store_true", help="vuelve a bajar también las especies que ya tienen archivo")
    a.add_argument("--max", type=int, default=20000, help="tope de registros por especie (GBIF permite hasta 100.000)")
    args = a.parse_args()
    dest = RAIZ / "web/datos/distribucion"
    dest.mkdir(parents=True, exist_ok=True)
    indice = {}
    for e in json.loads((RAIZ / "web/datos/especies.json").read_text()):
        cod = e["codigo"]
        nombre = EXTRA.get(cod) or (e.get("cientifico") or "").replace(" spp", "").split("/")[0].strip()
        ya = dest / f"{cod}.json"
        if not nombre or " " not in nombre or (args.solo and cod not in args.solo) or (not args.solo and ya.exists()
                                                                                         and not args.rehacer):
            if (dest / f"{cod}.json").exists():
                indice[cod] = json.loads((dest / f"{cod}.json").read_text())["registros_caja"]
            continue
        m = _get(f"{API}/species/match", name=nombre, kingdom="Animalia")
        if m.get("matchType") not in ("EXACT", "FUZZY") or m.get("rank") not in ("SPECIES", "GENUS"):
            print(f"{cod}: sin taxón en GBIF ({nombre})")
            continue
        clave = m["usageKey"]
        filtro = {"taxonKey": clave, "hasCoordinate": "true", "hasGeospatialIssue": "false", **CAJA}
        total = _get(f"{API}/occurrence/search", limit=0, **filtro)["count"]
        celdas, anios, usados, conjuntos = collections.Counter(), [], 0, collections.Counter()
        for desde in range(0, min(total, args.max), 300):
            res = _get(f"{API}/occurrence/search", limit=300, offset=desde, **filtro).get("results", [])
            for o in res:
                la, lo = o.get("decimalLatitude"), o.get("decimalLongitude")
                if la is None or lo is None:
                    continue
                celdas[(math.floor(la / CELDA) * CELDA, math.floor(lo / CELDA) * CELDA)] += 1
                usados += 1
                if o.get("year"):
                    anios.append(o["year"])
                conjuntos[o.get("datasetKey")] += 1
            time.sleep(0.3)
        out = {"codigo": cod, "taxon": m.get("scientificName"), "taxonKey": clave, "rango": m["rank"].lower(),
               "registros_caja": total, "registros_usados": usados, "celda_grados": CELDA,
               "anios": [min(anios), max(anios)] if anios else None,
               "conjuntos": len(conjuntos),
               "conjunto_principal_pct": round(100 * conjuntos.most_common(1)[0][1] / usados, 1) if usados else None,
               "consultado": dt.date.today().isoformat(),
               "gbif": f"https://www.gbif.org/occurrence/search?taxon_key={clave}&has_coordinate=true"
                       f"&has_geospatial_issue=false&geometry=POLYGON((-70 -60,-45 -60,-45 -30,-70 -30,-70 -60))",
               "celdas": sorted([[round(la, 2), round(lo, 2), n] for (la, lo), n in celdas.items()])}
        (dest / f"{cod}.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
        indice[cod] = total
        print(f"{cod}: {total} registros en la caja, {usados} usados, {len(celdas)} celdas")
    (dest / "indice.json").write_text(json.dumps(dict(sorted(indice.items())), ensure_ascii=False, indent=0))


if __name__ == "__main__":
    main()
