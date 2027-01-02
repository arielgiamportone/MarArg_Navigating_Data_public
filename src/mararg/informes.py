"""Lector de los informes impresos de la Subsecretaría de Pesca y Acuicultura (SSPyA).

«Estadísticas de la pesca marina en la Argentina. Evolución de los desembarques 2008-2013» (Navarro, Rozycki y Monsalvo;
MAGyP, 2014; ISBN 978-987-1873-26-5) trae la tabla «Desembarques totales por especie, en toneladas, años 2000 a 2013»,
la única fuente oficial con especies para 2000-2013 (los datos abiertos del Ministerio no cubren 2000-2009 y solo dan el
total de 2010-2013). Se lee del texto del PDF (``pdftotext -layout``, guardado junto al PDF en
``data/raw/sspya_informes``) asignando cada número a la columna del año por su posición. El informe autoriza la
reproducción con fines no comerciales citando la fuente; 2013 figura en él como provisorio.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from . import normalizar as nz

INFORME_2008_2013 = "sspya_informes/evolucion_desembarques_2008_2013.txt"
FUENTE_2008_2013 = "SSPyA, Evolución de los desembarques 2008-2013"
_NUM = re.compile(r"\d{1,3}(?:\.\d{3})*,\d")
_RUIDO = re.compile(r"Continúa|estadísticas de la pesca|^\s*u\s*$|^\s*\d+(\s+\d+)?\s*$")


def _numero(s: str) -> float:
    return float(s.replace(".", "").replace(",", "."))


def especies_2000_2013(raw: Path) -> tuple[pd.DataFrame, pd.Series]:
    """(tabla larga anio, especie, stock, toneladas; total publicado por año). Falla si las especies no suman el total
    que publica la propia tabla (tolerancia: 0,5 t por año, el redondeo de la fuente)."""
    lineas = (raw / INFORME_2008_2013).read_text(encoding="utf-8").split("\n")
    entradas: list[list] = []
    i = 0
    while i < len(lineas):
        if not re.match(r"\s*Especies\s+2000", lineas[i]):
            i += 1
            continue
        cols = [(m.end(), int(m.group()[:4])) for m in re.finditer(r"20\d\d\*?", lineas[i])]
        parcial, sin_nombre = "", False
        i += 1
        while i < len(lineas) and "Fuente:" not in lineas[i]:
            ln = lineas[i]
            i += 1
            if not ln.strip() or _RUIDO.search(ln):
                continue
            m0 = _NUM.search(ln)
            nombre = (ln[:m0.start()] if m0 else ln).strip()
            if not m0:  # nombre partido en dos renglones, antes o después de los números
                if sin_nombre and not parcial:
                    entradas[-1][0] += " " + nombre
                    sin_nombre = False
                else:
                    parcial = f"{parcial} {nombre}".strip()
                continue
            fila = {}
            for m in _NUM.finditer(ln):
                k = min(range(len(cols)), key=lambda q: abs(cols[q][0] - m.end()))
                if abs(cols[k][0] - m.end()) >= 14 or cols[k][1] in fila:
                    raise ValueError(f"número fuera de columna en el informe: {ln.strip()[:80]}")
                fila[cols[k][1]] = _numero(m.group())
            entradas.append([f"{parcial} {nombre}".strip() if nombre else parcial, fila])
            sin_nombre, parcial = not nombre, ""
    tablas = dict(entradas)
    if len(tablas) != len(entradas):
        raise ValueError("especie repetida en la tabla 2000-2013 del informe")
    total = pd.Series(tablas.pop("TOTAL")).sort_index()
    filas = []
    for nombre, fila in tablas.items():
        esp, stock = nz.especie(nombre)
        filas += [{"anio": a, "especie": esp, "stock": stock, "toneladas": t} for a, t in fila.items()]
    d = pd.DataFrame(filas)
    dif = (d.groupby("anio")["toneladas"].sum() - total).abs()
    if len(total) != 14 or (dif > 0.5).any():
        raise ValueError(f"la tabla 2000-2013 no suma su total: {dif[dif > 0.5].to_dict()}")
    return d, total
