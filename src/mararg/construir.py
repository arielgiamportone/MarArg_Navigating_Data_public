"""Construye los conjuntos de datos limpios a partir de las fuentes descargadas.

Salidas en ``data/processed``:

- ``desembarques_1989_1999.parquet``: lo mismo para 1989-1999 (MAGyP; los datos abiertos no cubren 2000-2009).
- ``desembarques_2010_2019.parquet``: el archivo del MAGyP 2010-2019 tal como viene, normalizado. **Su desglose por
  puerto, flota y especie no es confiable**: los totales anuales coinciden con la SSPyA (2014-2018, diferencia menor
  al 0,02 %), pero las toneladas están cruzadas entre filas (p. ej. 45.000 t de langostino en 2017 frente a 243.000
  t en la SSPyA, o 102.000 t en General Lavalle en 2015). Solo se usa para el total 2010-2013 y las coordenadas.
- ``sspya_<cruce>.parquet``: las tablas de la SSPyA en formato largo: 2014 en adelante de su sitio y 2008-2013 de su
  informe impreso (``informes.py``; especie × puerto solo desde 2014: el informe cambia los puertos cada año).
- ``mensual.parquet``: series mensuales por puerto, especie, flota y total desde 2008 (SSPyA).
- ``anual.parquet``: toneladas por año desde 1989 por puerto, especie, flota y total. 2000-2013 por especie y el total
  2000-2009 salen del informe impreso de la SSPyA 2008-2013 (``informes.py``); puertos y flotas no tienen dato de
  2000-2013 y el hueco queda explícito (el año en curso queda marcado como incompleto).
- ``puertos.csv``: puertos con provincia y coordenadas.
- ``procedencia.json``: de dónde sale cada cifra y la fecha de actualización de cada tabla.
"""
from __future__ import annotations

import glob
import json
import re
from pathlib import Path

import pandas as pd

from . import informes
from . import normalizar as nz
from .sspya import MESES, leer

_MES = {m: i + 1 for i, m in enumerate(MESES)}
DESDE_SSPYA = pd.Timestamp("2014-01-01")  # tablas del sitio de la SSPyA; antes, su informe 2008-2013


def historico(raw: Path) -> pd.DataFrame:
    partes = [pd.read_csv(raw / f, encoding="latin-1", dtype={"provincia_id": str, "departamento_id": str})
              for f in ("captura-puerto-flota-2010-2018.csv", "captura-puerto-flota-2019.csv")]
    d = pd.concat(partes, ignore_index=True)
    puertos = d[["puerto", "provincia"]].drop_duplicates().apply(
        lambda r: nz.puerto(r["puerto"], r["provincia"]), axis=1, result_type="expand")
    puertos.columns = ["puerto_n", "provincia_n"]
    mapa_p = pd.concat([d[["puerto", "provincia"]].drop_duplicates().reset_index(drop=True),
                        puertos.reset_index(drop=True)], axis=1)
    d = d.merge(mapa_p, on=["puerto", "provincia"], how="left")
    fl = {f: nz.flota(f) for f in d["flota"].unique()}
    es = {e: nz.especie(e) for e in d["especie"].unique()}
    out = pd.DataFrame({
        "fecha": pd.to_datetime(d["fecha"].astype(str).str[:7] + "-01"),
        "puerto": d["puerto_n"], "provincia": d["provincia_n"],
        "tipo_flota": d["flota"].map(lambda f: fl[f][0]), "flota": d["flota"].map(lambda f: fl[f][1]),
        "categoria": d["categoria"].map(lambda c: nz.clave(c).capitalize()),
        "especie": d["especie"].map(lambda e: es[e][0]), "stock": d["especie"].map(lambda e: es[e][1]),
        "toneladas": d["captura"] / 1000.0,  # la fuente informa kilogramos
        "latitud": d["latitud"], "longitud": d["longitud"],
    })
    return out


SIN_DATO_8999 = "sin pesca / sin declarar"


def historico_8999(raw: Path) -> pd.DataFrame:
    """Desembarques 1989-1999 del MAGyP (toneladas, sin coordenadas). Las filas «Sin Pesca/Sin Declarar» se
    descartan: no son una especie."""
    d = pd.read_csv(raw / "pesca-captura-1989-1999.csv.gz", dtype=str, keep_default_na=False)
    d = d[d["especie"].map(nz.clave) != SIN_DATO_8999]
    pares = d[["puerto", "provincia"]].drop_duplicates()
    mapa = {(p, pr): nz.puerto(p, pr) for p, pr in pares.itertuples(index=False)}
    fl = {f: nz.flota(f) for f in d["flota"].unique()}
    es = {e: nz.especie(e) for e in d["especie"].unique()}
    pp = [mapa[(p, pr)] for p, pr in zip(d["puerto"], d["provincia"], strict=True)]
    return pd.DataFrame({
        "fecha": pd.to_datetime(d["anio"] + "-" + d["mes"].str.zfill(2) + "-01").values,
        "puerto": [x[0] for x in pp], "provincia": [x[1] for x in pp],
        "tipo_flota": d["flota"].map(lambda f: fl[f][0]).values, "flota": d["flota"].map(lambda f: fl[f][1]).values,
        "categoria": d["tipo_especie"].map(_CATEGORIA_8999).values,
        "especie": d["especie"].map(lambda e: es[e][0]).values, "stock": d["especie"].map(lambda e: es[e][1]).values,
        "toneladas": pd.to_numeric(d["toneladas_capturadas"]).values,
    })


_CATEGORIA_8999 = {"PEZ": "Peces", "OTROPEZ": "Peces", "MOLU": "Moluscos", "OTROMOLU": "Moluscos",
                   "CRUS": "Crustaceos", "OTROCRUS": "Crustaceos", "DEMAS": "Otros"}


def anual(h8999: pd.DataFrame, m: pd.DataFrame, inf: tuple[pd.DataFrame, pd.Series] | None = None) -> pd.DataFrame:
    """Toneladas por año y dimensión. 2010-hoy sale de ``mensual`` (el desglose, desde 2014); ``completo`` es falso
    si al año le falta algún mes completo (el año en curso). ``inf`` es la tabla por especie 2000-2013 del informe de
    la SSPyA y su total: suma especies y total de los años anteriores a ``mensual`` (2000-2007)."""
    partes = []
    for dim in ("puerto", "especie", "flota"):
        x = h8999.groupby([h8999["fecha"].dt.year.rename("anio"), dim], as_index=False)["toneladas"].sum()
        partes.append(x.rename(columns={dim: "valor"}).assign(dimension=dim))
    t = h8999.groupby(h8999["fecha"].dt.year.rename("anio"), as_index=False)["toneladas"].sum()
    partes.append(t.assign(dimension="total", valor="Total"))
    viejo = pd.concat(partes, ignore_index=True).assign(fuente="MAGyP 1989-1999", completo=True)
    nuevo = m.assign(anio=m["fecha"].dt.year).groupby(["dimension", "valor", "anio", "fuente"], as_index=False)
    nuevo = nuevo.agg(toneladas=("toneladas", "sum"), meses=("completo", "sum"))
    nuevo["completo"] = nuevo["meses"] == 12  # el año en curso queda en falso
    partes = [viejo, nuevo.drop(columns="meses")]
    if inf is not None:
        esp, total = inf
        primero = int(m["fecha"].dt.year.min())  # desde ahí, especies y total salen de ``mensual``
        esp = esp[esp["anio"] < primero]
        e = esp.groupby(["anio", "especie"], as_index=False)["toneladas"].sum().rename(columns={"especie": "valor"})
        t = total[total.index < primero].rename("toneladas").rename_axis("anio").reset_index().assign(valor="Total")
        partes.append(pd.concat([e.assign(dimension="especie"), t.assign(dimension="total")], ignore_index=True)
                      .assign(fuente=informes.FUENTE_2008_2013, completo=True))
    a = pd.concat(partes, ignore_index=True)
    return a[["anio", "dimension", "valor", "toneladas", "fuente", "completo"]].sort_values(
        ["dimension", "valor", "anio"]).reset_index(drop=True)


def sspya(raw: Path) -> tuple[dict[str, pd.DataFrame], list[dict]]:
    tablas: dict[str, list[pd.DataFrame]] = {}
    meta = []
    for f in sorted(glob.glob(str(raw / "*_20[1-9][0-9].html"))):
        nombre = Path(f).stem
        cruce, anio = nombre.rsplit("_", 1)
        t = leer(Path(f).read_text(encoding="latin-1"), cruce, int(anio))
        meta.append({"tabla": nombre, "periodo": t.periodo, "actualizada": t.actualizada})
        d = t.datos.copy()
        d.insert(0, "anio", int(anio))
        tablas.setdefault(cruce, []).append(d)
    if (raw / informes.INFORME_2008_2013).exists():
        for (cruce, anio), d in sorted(informes.tablas_2008_2013(raw).items()):
            tablas.setdefault(cruce, []).insert(0, d.assign(anio=anio)[["anio", *d.columns]])
    return {c: _normalizar_sspya(c, pd.concat(v, ignore_index=True)) for c, v in tablas.items()}, meta


def _normalizar_sspya(cruce: str, d: pd.DataFrame) -> pd.DataFrame:
    fila, col = cruce.split("_")
    out = pd.DataFrame({"anio": d["anio"], "toneladas": d["toneladas"]})

    def aplicar(eje: str, grupo: pd.Series, valor: pd.Series, prefijo: str):
        if eje == "puerto":
            r = [nz.puerto(v, g) for v, g in zip(valor, grupo, strict=True)]
            out[f"{prefijo}puerto"] = [x[0] for x in r]
            out[f"{prefijo}provincia"] = [x[1] for x in r]
        elif eje == "flota":
            r = [nz.flota(v) for v in valor]
            out[f"{prefijo}tipo_flota"] = [x[0] for x in r]
            out[f"{prefijo}flota"] = [x[1] for x in r]
        elif eje == "especie":
            r = [nz.especie(v) for v in valor]
            out[f"{prefijo}categoria"] = grupo.map(lambda g: nz.clave(g).capitalize()).values
            out[f"{prefijo}especie"] = [x[0] for x in r]
            out[f"{prefijo}stock"] = [x[1] for x in r]
        elif eje == "mes":
            out["fecha"] = pd.to_datetime({"year": d["anio"], "month": valor.map(_MES), "day": 1})

    aplicar(fila, d["grupo_fila"], d["fila"], "")
    aplicar(col, d["grupo_col"], d["col"], "")
    return out


def mensual(hist: pd.DataFrame, ss: dict[str, pd.DataFrame], corte: pd.Timestamp) -> pd.DataFrame:
    """Series mensuales largas: (fecha, dimension, valor, toneladas, fuente, completo), dimensión ∈
    total/puerto/especie/flota, todas de la SSPyA (2008-2013 de su informe impreso, 2014 en adelante de su sitio). El
    total del MAGyP 2010-2013 solo se usa si faltara el informe. ``completo`` es falso en el mes en curso (la SSPyA
    publica hasta el día de corte)."""
    partes = []
    for dim, cruce in (("puerto", "puerto_mes"), ("especie", "especie_mes"), ("flota", "flota_mes")):
        x = ss[cruce].groupby(["fecha", dim], as_index=False)["toneladas"].sum().rename(columns={dim: "valor"})
        x.insert(1, "dimension", dim)
        partes.append(x)
    desde = ss["flota_mes"]["fecha"].min()
    viejo = hist[hist["fecha"] < desde].groupby("fecha", as_index=False)["toneladas"].sum()
    tot = pd.concat([viejo, ss["flota_mes"].groupby("fecha", as_index=False)["toneladas"].sum()], ignore_index=True)
    tot.insert(1, "dimension", "total")
    tot.insert(2, "valor", "Total")
    m = pd.concat(partes + [tot], ignore_index=True).sort_values(["dimension", "valor", "fecha"])
    m["fuente"] = "SSPyA"
    m.loc[m["fecha"] < DESDE_SSPYA, "fuente"] = informes.FUENTE_2008_2013
    m.loc[m["fecha"] < desde, "fuente"] = "MAGyP 2010-2013"
    m["completo"] = m["fecha"] + pd.offsets.MonthEnd(0) <= corte
    return m.reset_index(drop=True)


def _corte(meta: list[dict]) -> pd.Timestamp:
    """Último día con datos: el final del periodo de la tabla más reciente («Periodo: 01/01/2026 - 08/12/2026»)."""
    fechas = [re.search(r"(\d{2}/\d{2}/\d{4})\s*$", x["periodo"]) for x in meta]
    return max(pd.to_datetime(f.group(1), dayfirst=True) for f in fechas if f)


def puertos(hist: pd.DataFrame, ss: dict[str, pd.DataFrame]) -> pd.DataFrame:
    coords = hist.dropna(subset=["latitud"]).groupby("puerto")[["latitud", "longitud"]].first()
    nombres = pd.concat([hist[["puerto", "provincia"]], ss["puerto_mes"][["puerto", "provincia"]]]).drop_duplicates()
    p = nombres.merge(coords, left_on="puerto", right_index=True, how="left")
    p.loc[p["puerto"] == "Puerto de Buenos Aires", ["latitud", "longitud"]] = [-34.6, -58.37]
    p.loc[p["puerto"] == "Puerto Santa Cruz", ["latitud", "longitud"]] = [-50.02, -68.52]  # solo en el informe
    return p.sort_values(["provincia", "puerto"]).reset_index(drop=True)


def construir(raw: Path, salida: Path) -> dict[str, pd.DataFrame]:
    salida.mkdir(parents=True, exist_ok=True)
    hist = historico(raw)
    ss, meta = sspya(raw)
    hist.to_parquet(salida / "desembarques_2010_2019.parquet", index=False)
    h8999 = historico_8999(raw)
    h8999.to_parquet(salida / "desembarques_1989_1999.parquet", index=False)
    for cruce, d in ss.items():
        d.to_parquet(salida / f"sspya_{cruce}.parquet", index=False)
    m = mensual(hist, ss, _corte(meta))
    m.to_parquet(salida / "mensual.parquet", index=False)
    inf = informes.especies_2000_2013(raw) if (raw / informes.INFORME_2008_2013).exists() else None
    anual(h8999, m, inf).to_parquet(salida / "anual.parquet", index=False)
    puertos(hist, ss).to_csv(salida / "puertos.csv", index=False)
    proc = json.loads((raw / "procedencia.json").read_text()) if (raw / "procedencia.json").exists() else {}
    proc["tablas_sspya"] = meta
    proc["ultimo_mes"] = m["fecha"].max().strftime("%Y-%m")
    (salida / "procedencia.json").write_text(json.dumps(proc, ensure_ascii=False, indent=1))
    return {"historico": hist, "historico_8999": h8999, "mensual": m, **ss}
