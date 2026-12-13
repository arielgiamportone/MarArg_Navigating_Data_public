"""Convierte el listado oficial de especies de la SSPyA en src/mararg/catalogo/especies_sspya.csv.

Fuente: «Listado de especies de la estadística pesquera nacional», Subsecretaría de Pesca y Acuicultura, en
Evolución de los desembarques 2012-2016 (nombre común, nombre científico y código Alfa-3 de la FAO). Se cruza con la
lista ASFIS de la FAO (código vigente, nombre en inglés) por nombre científico.

Se ejecuta a mano cuando cambia alguna de las dos fuentes; el CSV resultante se versiona. Necesita `pdftotext`
(poppler-utils).

Uso: uv run python scripts/listado_especies.py
"""
import csv
import io
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

import requests

LISTADO = "https://magyp.gob.ar/sitio/areas/pesca_maritima/desembarques/_evolucion/Listado3.pdf"
ASFIS = "https://www.fao.org/fishery/static/ASFIS/ASFIS_sp.zip"
SALIDA = Path(__file__).resolve().parents[1] / "src" / "mararg" / "referencia" / "especies_sspya.csv"
GRUPOS = {"PECES CARTILAGINOSOS": "Peces cartilaginosos", "PECES ÓSEOS": "Peces óseos", "MOLUSCOS": "Moluscos",
          "CRUSTÁCEOS": "Crustáceos"}
# Entradas que el PDF parte en dos líneas (nombre arriba, científico y código abajo): ninguna tiene desembarques.
PARTIDAS = {"Mariposa", "Psammobatis", "Torpedo"}


def _texto(url: str) -> str:
    with tempfile.TemporaryDirectory() as d:
        pdf = Path(d) / "listado.pdf"
        pdf.write_bytes(requests.get(url, timeout=60).content)
        return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True,
                              check=True).stdout


def _entradas(texto: str) -> list[dict]:
    filas, grupo, pendiente = [], None, None
    for linea in texto.splitlines():
        s = linea.strip()
        if s in GRUPOS:
            grupo = GRUPOS[s]
            continue
        if grupo is None or not s:
            continue
        campos = [c for c in re.split(r"\s{2,}", s) if c]
        if pendiente and campos and not re.fullmatch(r"[A-Z]{3}", campos[0]):
            campos = [pendiente] + campos
            pendiente = None
        actual = []
        for c in campos:
            if re.fullmatch(r"[A-Z]{3}", c):
                nombre = re.sub(r"\s+1$", "", actual[0]).strip() if actual else ""
                cientifico = actual[1].strip() if len(actual) > 1 else ""
                if nombre:
                    filas.append({"grupo": grupo, "nombre_comun": nombre, "nombre_cientifico": cientifico,
                                  "alfa3_sspya": c})
                actual = []
            elif c != "1":
                actual.append(c)
        if actual and re.sub(r"\s+1$", "", actual[-1]).strip() in PARTIDAS:
            pendiente = re.sub(r"\s+1$", "", actual[-1]).strip()
    return filas


def _asfis() -> dict[str, dict]:
    z = zipfile.ZipFile(io.BytesIO(requests.get(ASFIS, timeout=120).content))
    nombre = next(n for n in z.namelist() if n.endswith(".csv"))
    filas = csv.DictReader(io.TextIOWrapper(z.open(nombre), encoding="utf-8-sig"))
    return {r["Scientific_Name"].strip(): r for r in filas}


def main():
    filas = _entradas(_texto(LISTADO))
    asfis = _asfis()
    for f in filas:
        a = asfis.get(f["nombre_cientifico"])
        f["alfa3_asfis"] = a["Alpha3_Code"] if a else ""
        f["nombre_ingles"] = a["English_name"] if a else ""
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    with SALIDA.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["grupo", "nombre_comun", "nombre_cientifico", "alfa3_sspya", "alfa3_asfis",
                                           "nombre_ingles"])
        w.writeheader()
        w.writerows(filas)
    print(f"{len(filas)} especies → {SALIDA}")
    distintos = [f for f in filas if f["alfa3_asfis"] and f["alfa3_asfis"] != f["alfa3_sspya"]]
    for f in distintos:
        print(f"  código distinto: {f['nombre_comun']} ({f['nombre_cientifico']}): SSPyA {f['alfa3_sspya']}, "
              f"ASFIS {f['alfa3_asfis']}")


if __name__ == "__main__":
    main()
