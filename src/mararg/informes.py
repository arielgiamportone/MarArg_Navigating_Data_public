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


# ---------------------------------------------------------------- tablas por año 2008-2013
MESES_INF = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre",
             "Noviembre", "Diciembre"]
FLOTAS_INF = ["Rada o ría", "Costeros", "Fresqueros", "Congeladores arrastreros", "Palangreros", "Tangoneros",
              "Surimeros", "Poteros nacionales", "Trampas"]
_CLAVES_FLOTA = ["Rada", "Costeros", "Fresqueros", "Congeladores", "Palangreros", "Tangoneros", "Surimeros", "Poteros",
                 "Trampas"]
_TITULO = re.compile(r"Desembarques por (especie|puerto|flota) y por (mes|flota|puerto)\. "
                     r"Año (20\d\d)\*?, en toneladas")
# Cruces con columnas fijas (meses o las nueve flotas). Especie × puerto tiene puertos distintos cada año y no se lee.
_CELDA = re.compile(r"\d+(?:\.\d{3})*(?:,\d+)?")  # a veces sin decimales («25») o sin separador de miles
CRUCES_INF = ("especie_mes", "puerto_mes", "flota_mes", "especie_flota", "puerto_flota")


_ES_GRUPO = re.compile(r"(?i)^(provincia de|puerto de buenos aires|tierra del fuego|otros puertos)")


def _es_grupo(texto: str) -> bool:
    """Renglón de grupo: la categoría (PECES), la provincia («PROVINCIA DE santa cruz») o el tipo de flota."""
    return bool(texto) and (texto.upper() == texto or bool(_ES_GRUPO.match(texto)))


def _grupo(texto: str) -> str:
    """«PROVINCIA DE santa cruz» → «Santa cruz»; «PECES» → «Peces»."""
    t = re.sub(r"(?i)^provincia de\s+", "", texto.strip())
    return t[:1].upper() + t[1:].lower()


def _orden_flotas(cabecera: list[str]) -> list[str]:
    """Columnas de flota de la tabla, comprobando que vengan en el orden esperado (los rótulos ocupan dos o tres
    renglones). Desde 2012 se suma «Otras artes» al final."""
    pos = []
    for k in _CLAVES_FLOTA:
        xs = [ln.find(k) for ln in cabecera if k in ln]
        if not xs:
            raise ValueError(f"falta la columna de flota {k!r} en la cabecera del informe")
        pos.append(min(xs))
    if pos != sorted(pos):
        raise ValueError("las columnas de flota del informe no vienen en el orden esperado")
    otras = [ln.find("Otras") for ln in cabecera if "Otras" in ln]
    if otras and min(otras) < pos[-1]:
        raise ValueError("la columna «Otras artes» del informe no está al final")
    return FLOTAS_INF + (["Otras artes"] if otras else [])


def _celdas(ln: str) -> tuple[str, list[tuple[int, float]]]:
    """(rótulo, [(posición del final, valor)]) de un renglón; error si hay texto entre los números."""
    toks = list(re.finditer(r"\S+", ln))
    k0 = next((k for k, t in enumerate(toks) if _CELDA.fullmatch(t.group())), None)
    nombre = " ".join(t.group() for t in (toks[:k0] if k0 is not None else toks))
    if k0 is None:
        return nombre, []
    if not all(_CELDA.fullmatch(t.group()) for t in toks[k0:]):
        raise ValueError(f"fila con texto entre los números: {ln.strip()[:60]}")
    return nombre, [(t.end(), _numero(t.group())) for t in toks[k0:]]


def _a_columnas(celdas: list[tuple[int, float]], bordes: list[float], donde: str) -> list[float]:
    """Celdas de un renglón con números de más o de menos (maquetación del PDF), por la columna más cercana. Una
    celda de más solo se descarta si es 0,0; si dos valores caen en la misma columna, es un error."""
    out: list[float | None] = [None] * len(bordes)
    for x, v in celdas:
        k = min(range(len(bordes)), key=lambda q: abs(bordes[q] - x))
        if out[k] is not None:
            if v == 0:
                continue
            if out[k] == 0:
                out[k] = v
                continue
            raise ValueError(f"{donde}: dos valores en la misma columna")
        out[k] = v
    return [0.0 if v is None else v for v in out]


def _leer_bloque(bloque: list[str], cols: list[str], st: dict, donde: str) -> None:
    filas = [(ln, *_celdas(ln)) for ln in bloque]
    n = len(cols) + 1
    buenas = [c for _, _, c in filas if len(c) == n]
    bordes = [sorted(c[k][0] for c in buenas)[len(buenas) // 2] for k in range(n)] if buenas else None
    parcial = ""
    for ln, nombre, celdas in filas:
        if not celdas:
            if _es_grupo(nombre):
                st["grupo"], st["en_grupo"], parcial = _grupo(nombre), 0, ""
            else:
                parcial = f"{parcial} {nombre}".strip()
            continue
        if len(celdas) == n:
            vals = [v for _, v in celdas]
        elif bordes:
            vals = _a_columnas(celdas, bordes, donde)
        else:
            raise ValueError(f"{donde}: fila con {len(celdas)} números en vez de {n}: {ln.strip()[:60]}")
        nombre = f"{parcial} {nombre}".strip()
        parcial = ""
        if not st["grupo"] and donde.startswith("especie_"):
            st["grupo"] = "Peces"  # 2011 no trae el rótulo PECES antes de la primera especie
        *vc, tot = vals
        if abs(sum(vc) - tot) > max(1.5, 0.002 * tot):
            raise ValueError(f"{donde}: la fila {nombre!r} no suma su total")
        clave_n = nombre.upper()
        if clave_n == "TOTAL":
            st["total"] = vc
            continue
        if clave_n == "SUBTOTAL":
            if st["en_grupo"] == 0 and tot > 0:  # grupo sin filas (p. ej. «otros Puertos»): el dato es el grupo
                st["filas"] += [(st["grupo"], st["grupo"], "", c, v) for c, v in zip(cols, vc, strict=True)]
            st["en_grupo"] = 0
            continue
        st["filas"] += [(st["grupo"], nombre, "", c, v) for c, v in zip(cols, vc, strict=True)]
        st["en_grupo"] += 1


def tablas_2008_2013(raw: Path) -> dict[tuple[str, int], pd.DataFrame]:
    """{(cruce, año): datos} con las columnas de ``sspya.Tabla.datos`` (grupo_fila, fila, grupo_col, col, toneladas),
    para los cruces de ``CRUCES_INF``. Cada fila trae todas sus columnas (0,0 si no hubo desembarque) y un total: se
    comprueba que la fila sume su total y que cada columna sume el total de la tabla (tolerancia: el redondeo a 0,1 t
    de cada celda)."""
    lineas = (raw / INFORME_2008_2013).read_text(encoding="utf-8").split("\n")
    acumulado: dict[tuple[str, int], dict] = {}
    i = 0
    while i < len(lineas):
        m = _TITULO.search(lineas[i])
        if not m or f"{m.group(1)}_{m.group(2)}" not in CRUCES_INF:
            i += 1
            continue
        cruce, anio = f"{m.group(1)}_{m.group(2)}", int(m.group(3))
        st = acumulado.setdefault((cruce, anio), {"filas": [], "grupo": "", "total": None, "en_grupo": 0})
        i += 1
        cabecera = []
        while i < len(lineas) and not _NUM.search(lineas[i]) and "Fuente:" not in lineas[i]:
            ln = lineas[i].strip()
            if _es_grupo(ln) and not re.match(r"(?i)(especies?|puerto|flota)$", ln):
                st["grupo"], st["en_grupo"] = _grupo(ln), 0  # grupo antes de la primera fila con datos
            elif ln:
                cabecera.append(lineas[i])
            i += 1
        cols = MESES_INF if m.group(2) == "mes" else _orden_flotas(cabecera)
        if st.setdefault("cols", cols) != cols:
            raise ValueError(f"{cruce}_{anio}: las páginas de la tabla tienen columnas distintas")
        bloque = []
        while i < len(lineas) and "Fuente:" not in lineas[i] and "sujeto a modificaciones" not in lineas[i]:
            if lineas[i].strip() and not _RUIDO.search(lineas[i]):
                bloque.append(lineas[i])
            i += 1
        _leer_bloque(bloque, cols, st, f"{cruce}_{anio}")
    salida = {}
    for (cruce, anio), st in acumulado.items():
        d = pd.DataFrame(st["filas"], columns=["grupo_fila", "fila", "grupo_col", "col", "toneladas"])
        if st["total"] is None:
            raise ValueError(f"{cruce}_{anio}: falta la fila Total")
        cols = st["cols"]
        suma = d.groupby("col")["toneladas"].sum()
        for c, t in zip(cols, st["total"], strict=True):
            if abs(suma.get(c, 0.0) - t) > max(2.0, 0.002 * t):
                raise ValueError(f"{cruce}_{anio}: la columna {c!r} suma {suma.get(c, 0):.1f} t y la tabla {t:.1f} t")
        salida[(cruce, anio)] = d[d["toneladas"] != 0].reset_index(drop=True)
    faltan = {(c, a) for c in CRUCES_INF for a in range(2008, 2014)} - set(salida)
    if faltan:
        raise ValueError(f"faltan tablas del informe: {sorted(faltan)}")
    return salida
