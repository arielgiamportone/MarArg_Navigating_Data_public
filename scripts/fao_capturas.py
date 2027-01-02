"""Capturas marinas de la Argentina según la FAO (FishStat, producción de captura), por especie y año.

    uv run python scripts/fao_capturas.py [--version 2026.1.0]

Baja el conjunto «Global capture production» de la FAO (un zip de unos 6 MB), se queda con la Argentina (código M49 032),
las áreas de pesca marinas (se excluyen las continentales, 01 a 07) y los animales acuáticos (peces, crustáceos, moluscos
y otros invertebrados; sin algas ni mamíferos), y guarda data/raw/fao/capturas_argentina.csv (alfa3 ASFIS, área, año,
toneladas de peso vivo, estado del dato según la FAO) y data/raw/fao/fao.json (versión, URL y fecha de consulta).

Se usa como control independiente de la tabla por especie 2000-2013 del informe de la SSPyA (tests/test_informes.py). Son
capturas que la Argentina informa a la FAO, no los desembarques que publica la Subsecretaría: en los años que tienen las
dos fuentes, el total de la FAO da entre 1 % y 6 % más (1992-2024) y las especies principales coinciden casi exactas.
La FAO publica una versión por año: se corre a mano. Licencia CC BY 4.0.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import zipfile
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "data" / "raw" / "fao"
URL = "https://www.fao.org/fishery/static/Data/Capture_{version}.zip"
ARGENTINA = "032"
CONTINENTALES = {"01", "02", "03", "04", "05", "06", "07"}
GRUPOS = {"PISCES", "CRUSTACEA", "MOLLUSCA", "INVERTEBRATA AQUATICA"}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--version", default="2026.1.0", help="versión del conjunto de la FAO (Capture_<versión>.zip)")
    args = ap.parse_args()
    url = URL.format(version=args.version)
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    z = zipfile.ZipFile(io.BytesIO(r.content))
    especies = {f["3A_Code"]: f for f in csv.DictReader(io.TextIOWrapper(z.open("CL_FI_SPECIES_GROUPS.csv"), "utf-8-sig"))}
    filas = []
    for f in csv.DictReader(io.TextIOWrapper(z.open("Capture_Quantity.csv"), "utf-8-sig")):
        if f["COUNTRY.UN_CODE"] != ARGENTINA or f["MEASURE"] != "Q_tlw" or f["AREA.CODE"] in CONTINENTALES:
            continue
        sp = especies.get(f["SPECIES.ALPHA_3_CODE"], {})
        if sp.get("Major_Group") not in GRUPOS:
            continue
        filas.append({"alfa3": f["SPECIES.ALPHA_3_CODE"], "area": f["AREA.CODE"], "anio": int(f["PERIOD"]),
                      "toneladas": float(f["VALUE"]), "estado": f["STATUS"], "nombre_fao": sp.get("Name_Es", ""),
                      "cientifico": sp.get("Scientific_Name", "")})
    filas.sort(key=lambda x: (x["alfa3"], x["area"], x["anio"]))
    DESTINO.mkdir(parents=True, exist_ok=True)
    with open(DESTINO / "capturas_argentina.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)
    meta = {"fuente": "FAO. Global capture production (FishStat)", "version": args.version, "url": url,
            "licencia": "CC BY 4.0", "consultado": dt.date.today().isoformat(),
            "filtro": "Argentina (M49 032), áreas marinas, animales acuáticos, toneladas de peso vivo"}
    (DESTINO / "fao.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")
    anios = sorted({x["anio"] for x in filas})
    print(f"{len(filas)} filas, {len({x['alfa3'] for x in filas})} especies, {anios[0]}-{anios[-1]}")


if __name__ == "__main__":
    main()
