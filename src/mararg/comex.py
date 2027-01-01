"""Exportaciones pesqueras: la base usuario de comercio exterior del INDEC (exportaciones por mes, NCM a 8 dígitos y
país de destino, en kg netos y USD FOB), reducida a los productos del mar.

Fuente: https://comex.indec.gob.ar (archivos ``exports_AAAA_M.zip``). Se guarda en ``data/raw/indec`` solo la parte
pesquera de cada año (capítulo 03, 1504 aceites de pescado, 1604-1605 preparaciones y conservas, 2301.20 harina de
pescado), comprimida. Los diccionarios de países y de NCM salen de la API pública del mismo sistema.

Secreto estadístico: el INDEC no muestra el valor de una celda NCM × país con pocos operadores («s», y desde 2020 «s1» a
«s10» con el rango). En la base priorizando NCM ese valor va al destino «Confidencial», así que los totales por producto
están completos y el desglose por país deja una parte sin asignar, que se muestra como tal. Cuando ni el producto se
puede mostrar, el valor va a códigos de resguardo por sección (9998xxxx) que no se pueden atribuir a una especie: la
vieira, exportada por muy pocas empresas, queda casi toda ahí.
"""
from __future__ import annotations

import csv
import datetime as dt
import gzip
import io
import json
import re
import time
import zipfile
from pathlib import Path

import pandas as pd
import requests

ZIP = "https://comex.indec.gob.ar/files/zips/exports_{anio}_M.zip"
API = "https://comexbe.indec.gob.ar/public-api"
PRIMER_ANIO = 2018  # desde 2018 (enmiendas VI y VII del SA) los códigos de calamar y vieira son comparables
PREFIJOS = ("03", "1504", "1604", "1605", "230120")
UA = {"User-Agent": "mararg (datos abiertos)"}

# Grupos por palabras de la descripción NCM (se evalúan en orden). Los de agua dulce quedan fuera: MarArg es pesca
# marítima.
AGUA_DULCE = re.compile(r"carpa|sábalo|sabalo|trucha|tilapia|bagre|pac[uú]|surub[ií]|boga|dorado|anguila|esturi|"
                        r"salm[oó]n(?!ete)|pangasius|perca|lucio|ciprín", re.I)
GRUPOS = [
    ("Langostino", re.compile(r"langostino|camar[oó]n", re.I)),
    ("Calamar", re.compile(r"calamar|pota", re.I)),
    ("Merluza negra", re.compile(r"merluza[s]? negra|dissostichus", re.I)),
    ("Merluza", re.compile(r"merluza|merluccius", re.I)),
    ("Centolla y cangrejos", re.compile(r"cangrejo|centoll", re.I)),
    ("Vieira y otros moluscos", re.compile(r"vieira|mejill|almeja|ostra|pulpo|caracol|jibia|molusco", re.I)),
    ("Corvina", re.compile(r"corvina", re.I)),
    ("Anchoíta", re.compile(r"anchoa|anchoíta|anchoita|engraulis", re.I)),
    ("Harina y aceite de pescado", re.compile(r"harina|aceite|grasa", re.I)),
]


# nombres del INDEC reordenados para leerse en una frase
NOMBRES = {"Rusia Federación de": "Rusia", "Corea (Sur), Rep. de": "Corea del Sur", "Corea (Norte), Rep. Pop. Dem. de":
           "Corea del Norte", "Viet Nam": "Vietnam", "Taiwán": "Taiwán", "Irán, Rep. Islámica de": "Irán",
           "Congo, Rep. del": "Congo", "Congo, Rep. Dem. del": "República Democrática del Congo",
           "Estados Unidos": "Estados Unidos", "Países Bajos": "Países Bajos", "Hong Kong": "Hong Kong"}


def grupo(desc: str) -> str:
    if AGUA_DULCE.search(desc):
        return "Agua dulce (excluido)"
    for nombre, rx in GRUPOS:
        if rx.search(desc):
            return nombre
    return "Otros pescados y mariscos"


def _num(x: str) -> float | None:
    x = (x or "").strip()
    if not x or x.lower().startswith("s"):
        return None
    return float(x.replace(".", "").replace(",", "."))


def descargar(raw: Path, hasta: int | None = None, refrescar_desde: int | None = None) -> list[dict]:
    """Baja los zips anuales y guarda solo las filas pesqueras en ``indec/expo_pesca_AAAA.csv.gz``. Los años desde
    ``refrescar_desde`` se vuelven a bajar (el INDEC corrige los meses recientes). Un año sin publicar (404) se
    saltea."""
    d = raw / "indec"
    d.mkdir(parents=True, exist_ok=True)
    hasta = hasta or dt.date.today().year
    registro = []
    for anio in range(PRIMER_ANIO, hasta + 1):
        destino = d / f"expo_pesca_{anio}.csv.gz"
        if destino.exists() and not (refrescar_desde and anio >= refrescar_desde):
            continue
        r = requests.get(ZIP.format(anio=anio), headers=UA, timeout=300)
        if r.status_code == 404 and anio == hasta:
            continue
        r.raise_for_status()
        z = zipfile.ZipFile(io.BytesIO(r.content))
        aa = f"{anio % 100:02d}"
        nombre = next((n for n in z.namelist() if n.lower().startswith((f"exponm{aa}", f"expom{aa}"))), None)
        if nombre is None:
            raise ValueError(f"exports_{anio}_M.zip sin la base por NCM: {z.namelist()}")
        filas = [p[:6] for p in (linea.split(";") for linea in z.read(nombre).decode("latin-1").splitlines()[1:])
                 if len(p) >= 6 and p[2].strip().startswith(PREFIJOS)]
        with gzip.open(destino, "wt", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["anio", "mes", "ncm", "pdes", "kg", "fob"])
            w.writerows([[a, m, n.strip(), p.strip(), k.strip(), v.strip()] for a, m, n, p, k, v in filas])
        registro.append({"anio": anio, "archivo": destino.name, "filas": len(filas), "url": ZIP.format(anio=anio)})
    _completar_diccionarios(d)
    (d / "procedencia.json").write_text(json.dumps({"descargado": dt.date.today().isoformat(), "fuente": ZIP,
                                                    "archivos": registro}, ensure_ascii=False, indent=1))
    return registro


def _completar_diccionarios(d: Path) -> None:
    """Agrega al diccionario de NCM los códigos nuevos que aparezcan (búsqueda pública del INDEC)."""
    p = d / "ncm.json"
    ncm = json.loads(p.read_text()) if p.exists() else {}
    codigos = set()
    for f in d.glob("expo_pesca_*.csv.gz"):
        codigos |= set(pd.read_csv(f, dtype=str, usecols=["ncm"])["ncm"])
    for c in sorted(codigos - set(ncm)):
        for anio in (dt.date.today().year - 1, 2020, 2016):
            r = requests.get(f"{API}/search/products", params={"i18n": "es", "term": c, "year": anio}, headers=UA,
                             timeout=60)
            h = [x for x in r.json() if x.get("code") == c] if r.ok else []
            if h:
                ncm[c] = h[0]["description"]["es"].strip()
                break
            time.sleep(0.2)
    p.write_text(json.dumps(dict(sorted(ncm.items())), ensure_ascii=False, indent=0))


def construir(raw: Path) -> pd.DataFrame:
    """Una fila por mes × NCM × destino, con grupo de especie, país, kg, USD y el rango del secreto estadístico."""
    d = raw / "indec"
    ncm = json.loads((d / "ncm.json").read_text())
    paises = json.loads((d / "paises.json").read_text())
    partes = [pd.read_csv(f, dtype=str) for f in sorted(d.glob("expo_pesca_*.csv.gz"))]
    x = pd.concat(partes, ignore_index=True)
    x["fecha"] = pd.to_datetime(x["anio"] + "-" + x["mes"].str.zfill(2) + "-01")
    x["kg"] = x["kg"].map(_num)
    x["usd"] = x["fob"].map(_num)
    x["secreto"] = x["fob"].str.strip().str.lower().str.extract(r"^s(\d*)", expand=False)
    x["descripcion"] = x["ncm"].map(lambda c: ncm.get(c, f"NCM {c}"))
    x["grupo"] = x["descripcion"].map(grupo)
    x["pais"] = x["pdes"].map(lambda c: (paises.get(c) or {}).get("nombre", f"País {c}"))
    x["pais"] = x["pais"].map(lambda n: NOMBRES.get(n, n))
    x["iso2"] = x["pdes"].map(lambda c: (paises.get(c) or {}).get("iso2"))
    return x[["fecha", "ncm", "descripcion", "grupo", "pdes", "pais", "iso2", "kg", "usd", "secreto"]].sort_values(
        ["fecha", "ncm", "pdes"]).reset_index(drop=True)
