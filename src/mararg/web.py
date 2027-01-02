"""Exporta los datos de MarArg a JSON compactos para la web estática (``web/datos``).

La web no depende de que la API esté despierta: todo lo que muestra sale de estos archivos, que se regeneran cada
mes en GitHub Actions. La API se usa, si responde, para el pronóstico en vivo y como servicio para terceros.

Archivos (todos con ``generado``, ``datos_hasta`` y fuentes en ``meta.json``):

- ``meta.json``: fechas, fuentes, licencias, versión del modelo, indicadores de portada.
- ``series.json``: series mensuales 2010-hoy por dimensión (fechas una sola vez, valores alineados).
- ``anual.json``: toneladas por año 1989-1999 y 2010-hoy.
- ``puertos.json``, ``especies.json``, ``flotas.json``: fichas con indicadores ya calculados.
- ``buques.json``: catálogo de buques (cuotas y actividad AIS); ``buques_esfuerzo.json``: horas por mes.
- ``esfuerzo_<año>.json``: grilla de horas de pesca (0,1°) por arte.
- ``pronostico.json``: el pronóstico del registro de modelos con su evaluación.
"""
from __future__ import annotations

import datetime as dt
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from . import catalogo as C
from . import indicadores as I
from .registro import slug

REPO_MODELOS = "ArielGiamportone/mararg-forecast"
FUENTES = [
    {"id": "magyp", "nombre": "Desembarques 1989-1999 y total 2010-2013, Ministerio de Agricultura, Ganadería y Pesca",
     "url": "https://datos.gob.ar/dataset/agroindustria-pesca---desembarques-capturas-maritimas",
     "licencia": "CC BY 4.0"},
    {"id": "sspya_informe", "nombre": "Desembarques por especie 2000-2013, Subsecretaría de Pesca y Acuicultura: "
     "«Estadísticas de la pesca marina en la Argentina. Evolución de los desembarques 2008-2013» (MAGyP, 2014)",
     "url": "https://github.com/arielgiamportone/MarArg_Navigating_Data_public/blob/main/data/raw/sspya_informes/"
            "evolucion_desembarques_2008_2013.pdf",
     "licencia": "Reproducción no comercial citando la fuente"},
    {"id": "sspya", "nombre": "Desembarques 2014 en adelante, Subsecretaría de Pesca y Acuicultura",
     "url": "https://www.magyp.gob.ar/sitio/areas/pesca_maritima/desembarques/", "licencia": "Datos públicos"},
    {"id": "citc", "nombre": "Cuotas Individuales Transferibles de Captura 2026, Disposición SSPyA 1/2026",
     "url": "https://www.argentina.gob.ar/normativa/nacional/norma-422675/texto", "licencia": "Norma pública"},
    {"id": "gfw", "nombre": "Actividad pesquera aparente (AIS), Global Fishing Watch",
     "url": "https://globalfishingwatch.org", "licencia": "CC BY-NC 4.0"},
    {"id": "indec", "nombre": "Exportaciones por producto (NCM) y país de destino, INDEC, comercio exterior de bienes",
     "url": "https://comex.indec.gob.ar", "licencia": "Datos públicos (citar la fuente)"},
]


def _r(x, n=1):
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return None
    return round(float(x), n)


def _escribir(carpeta: Path, nombre: str, datos) -> int:
    texto = json.dumps(datos, ensure_ascii=False, separators=(",", ":"), default=_por_defecto)
    (carpeta / nombre).write_text(texto, encoding="utf-8")
    return len(texto)


def _por_defecto(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return _r(o, 3)
    if isinstance(o, (pd.Timestamp, dt.date)):
        return o.strftime("%Y-%m-%d")
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def _limpiar(o):
    """NaN → None en estructuras anidadas (JSON no admite NaN)."""
    if isinstance(o, dict):
        return {k: _limpiar(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_limpiar(v) for v in o]
    if isinstance(o, float) and (math.isnan(o) or math.isinf(o)):
        return None
    return o


def series(m: pd.DataFrame) -> dict:
    fechas = pd.date_range(m["fecha"].min(), m["fecha"].max(), freq="MS")
    salida = {"fechas": [f"{f:%Y-%m}" for f in fechas],
              "incompletos": sorted(f"{f:%Y-%m}" for f in m.loc[~m["completo"], "fecha"].unique()), "series": {}}
    for (dim, val), g in m.groupby(["dimension", "valor"]):
        s = g.set_index("fecha")["toneladas"].reindex(fechas)
        salida["series"].setdefault(dim, {})[val] = [_r(v) for v in s]
    return salida


def anual(a: pd.DataFrame) -> dict:
    tot = a[a["dimension"] == "total"]
    out: dict = {"incompletos": sorted({int(x) for x in tot.loc[~tot["completo"], "anio"]}), "series": {}}
    for (dim, val), g in a.groupby(["dimension", "valor"]):
        out["series"].setdefault(dim, {})[val] = {str(int(r.anio)): _r(r.toneladas) for r in g.itertuples()}
    return out


def _estacionalidad(y: pd.Series) -> dict | None:
    y = y.dropna()
    if len(y) < 36 or (y > 0).sum() < 24:
        return None
    try:
        e = I.estacionalidad(y)
    except Exception:  # series cortas o con huecos: sin perfil antes que un perfil engañoso
        return None
    return {"fuerza": _r(e["fuerza"], 2), "altos": e["meses_altos"], "bajos": e["meses_bajos"],
            "perfil": [_r(v, 3) for v in e["perfil"].reindex(range(1, 13)).fillna(0)]}


def _serie(m: pd.DataFrame, dim: str, val: str) -> pd.Series:
    s = m[(m["dimension"] == dim) & (m["valor"] == val) & m["completo"]].set_index("fecha")["toneladas"]
    return s.asfreq("MS")


def _u12(m: pd.DataFrame, dim: str) -> pd.DataFrame:
    return I.ultimos_12(m, dim)


def puertos(m, tabla, esp_puerto, puerto_flota) -> list[dict]:
    u = _u12(m, "puerto")
    conc = I.concentracion_especies(esp_puerto)
    ultimo = int(esp_puerto["anio"].max())
    salida = []
    for r in tabla.itertuples():
        nombre = r.puerto
        fila = u.loc[nombre] if nombre in u.index else None
        ep = esp_puerto[(esp_puerto["puerto"] == nombre) & (esp_puerto["anio"] == ultimo)]
        ep = ep.groupby("especie")["toneladas"].sum().sort_values(ascending=False)
        pfa = puerto_flota[puerto_flota["puerto"] == nombre].groupby(["anio", "flota"])["toneladas"].sum()
        pf = pfa.loc[ultimo].sort_values(ascending=False) if ultimo in pfa.index.get_level_values(0) else pfa.iloc[:0]
        c = conc[conc["puerto"] == nombre].sort_values("anio")
        salida.append({
            "codigo": C.codigo("puerto", nombre), "nombre": nombre, "provincia": r.provincia,
            "lat": _r(r.latitud, 4), "lon": _r(r.longitud, 4),
            "t12": _r(fila["toneladas_12m"]) if fila is not None else None,
            "var12": _r(fila["variacion_pct"]) if fila is not None else None,
            "part": _r(fila["participacion_pct"], 2) if fila is not None else None,
            "estacionalidad": _estacionalidad(_serie(m, "puerto", nombre)),
            "especies": {"anio": ultimo, "top": [[k, _r(v)] for k, v in ep.head(10).items()]},
            "flotas": {"anio": ultimo, "top": [[k, _r(v)] for k, v in pf.items()]},
            "flotas_anual": {str(int(a)): {f: _r(v) for f, v in g.droplevel(0).items() if v > 0}
                             for a, g in pfa.groupby(level=0)},
            "hhi": [[int(x.anio), _r(x.hhi, 0), x.especie_principal, _r(x.peso_principal_pct)] for x in c.itertuples()],
        })
    return salida


def especies(m, cat_esp, esp_puerto, esp_flota, cuotas, equiv) -> list[dict]:
    u = _u12(m, "especie")
    ultimo = int(esp_puerto["anio"].max())
    cit = cuotas.groupby("especie").agg(buques=("matricula", "nunique"), toneladas=("toneladas", "sum"),
                                        pct=("citc_pct", "sum"))
    eq = equiv[equiv["tipo"] == "especie"]
    salida = []
    for r in cat_esp.itertuples():
        nombre = r.nombre
        fila = u.loc[nombre] if nombre in u.index else None
        ep = esp_puerto[(esp_puerto["especie"] == nombre) & (esp_puerto["anio"] == ultimo)]
        ep = ep.groupby("puerto")["toneladas"].sum().sort_values(ascending=False)
        ef = esp_flota[(esp_flota["especie"] == nombre) & (esp_flota["anio"] == ultimo)]
        ef = ef.groupby("flota")["toneladas"].sum().sort_values(ascending=False)
        stocks = esp_puerto[(esp_puerto["especie"] == nombre) & (esp_puerto["stock"] != "")]
        stocks = stocks.groupby("stock")["toneladas"].sum().sort_values(ascending=False)
        citc = None
        clave_citc = {"Merluza hubbsi": "Merluza hubbsi", "Merluza de cola": "Merluza de cola",
                      "Merluza negra": "Merluza negra", "Polaca": "Polaca", "Vieira (callos)": "Vieira patagónica"}
        if nombre in clave_citc and clave_citc[nombre] in cit.index:
            x = cit.loc[clave_citc[nombre]]
            citc = {"especie": clave_citc[nombre], "buques": int(x["buques"]), "toneladas": _r(x["toneladas"]),
                    "pct": _r(x["pct"], 3)}
        salida.append({
            "codigo": r.codigo, "nombre": nombre, "grupo": r.grupo, "cientifico": r.nombre_cientifico,
            "alfa3": r.alfa3_asfis or r.alfa3_sspya, "ingles": r.nombre_ingles, "agregado": bool(r.agregado),
            "t12": _r(fila["toneladas_12m"]) if fila is not None else None,
            "var12": _r(fila["variacion_pct"]) if fila is not None else None,
            "part": _r(fila["participacion_pct"], 2) if fila is not None else None,
            "estacionalidad": _estacionalidad(_serie(m, "especie", nombre)),
            "puertos": {"anio": ultimo, "top": [[k, _r(v)] for k, v in ep.head(10).items()]},
            "flotas": {"anio": ultimo, "top": [[k, _r(v)] for k, v in ef.items()]},
            "stocks": [[k, _r(v)] for k, v in stocks.items()],
            "citc": citc,
            "otros_proyectos": [{"proyecto": e.proyecto, "id": e.id_externo} for e in eq.itertuples()
                                if e.codigo == r.codigo],
        })
    return salida


def flotas(m, esp_flota, puerto_flota) -> list[dict]:
    u = _u12(m, "flota")
    ultimo = int(esp_flota["anio"].max())
    tipo = dict(zip(esp_flota["flota"], esp_flota["tipo_flota"], strict=False))
    salida = []
    for nombre in u.index:
        fila = u.loc[nombre]
        ef = esp_flota[(esp_flota["flota"] == nombre) & (esp_flota["anio"] == ultimo)]
        ef = ef.groupby("especie")["toneladas"].sum().sort_values(ascending=False)
        pf = puerto_flota[(puerto_flota["flota"] == nombre) & (puerto_flota["anio"] == ultimo)]
        pf = pf.groupby("puerto")["toneladas"].sum().sort_values(ascending=False)
        salida.append({
            "codigo": C.codigo("flota", nombre), "nombre": nombre, "tipo": tipo.get(nombre, ""),
            "t12": _r(fila["toneladas_12m"]), "var12": _r(fila["variacion_pct"]),
            "part": _r(fila["participacion_pct"], 2),
            "estacionalidad": _estacionalidad(_serie(m, "flota", nombre)[lambda s: s.index >= "2020-01-01"]),
            "especies": {"anio": ultimo, "top": [[k, _r(v)] for k, v in ef.head(10).items()]},
            "puertos": {"anio": ultimo, "top": [[k, _r(v)] for k, v in pf.head(10).items()]},
        })
    return salida


def buques(cat: pd.DataFrame, cuotas: pd.DataFrame, esfuerzo: pd.DataFrame | None) -> tuple[list, dict]:
    por_mat = {mat: g for mat, g in cuotas.groupby("matricula")}
    horas_cols = sorted(c for c in cat.columns if c.startswith("horas_") and c[6:].isdigit())
    anios = [int(c[6:]) for c in horas_cols]
    lista = []
    for r in cat.itertuples(index=False):
        d = r._asdict()
        mat = d.get("matricula")
        tiene_cuota = isinstance(mat, str) and mat in por_mat
        nombre = d["buque"] if tiene_cuota else d.get("nombre")
        cuotas_b = []
        if tiene_cuota:
            for c in por_mat[mat].itertuples():
                cuotas_b.append({"especie": c.especie, "pct": _r(c.citc_pct, 5), "t": _r(c.toneladas)})
        vid = d.get("vesselId")
        lista.append(_limpiar({
            "id": f"m{mat}" if tiene_cuota else f"g{vid}",
            "nombre": nombre, "matricula": mat if tiene_cuota else None,
            "titular": d.get("titular") if tiene_cuota and isinstance(d.get("titular"), str) else None,
            "estado": d.get("estado") or None if tiene_cuota else None,
            "cuotas": cuotas_b, "t_citc": _r(d.get("toneladas_citc")) if tiene_cuota else None,
            "gfw": vid if isinstance(vid, str) else None,
            "nombre_ais": d.get("nombre") if isinstance(vid, str) else None,
            "mmsi": d.get("mmsi") if isinstance(vid, str) else None,
            "imo": d.get("imo") if isinstance(d.get("imo"), str) else None,
            "indicativo": d.get("indicativo") if isinstance(d.get("indicativo"), str) else None,
            "arte": d.get("arte") if isinstance(d.get("arte"), str) else None,
            "eslora": _r(d.get("eslora_m")), "gt": _r(d.get("arqueo_gt"), 0),
            "horas": [_r(d.get(c), 0) or 0 for c in horas_cols] if isinstance(vid, str) else None,
            "ultima_ais": d.get("ultima_transmision") if isinstance(vid, str) else None,
        }))
    esf = {"anios": anios, "fechas": [], "por_buque": {}}
    if esfuerzo is not None and len(esfuerzo):
        fechas = pd.date_range(esfuerzo["fecha"].min(), esfuerzo["fecha"].max(), freq="MS")
        esf["fechas"] = [f"{f:%Y-%m}" for f in fechas]
        for vid, g in esfuerzo.groupby("vesselId"):
            s = g.set_index("fecha")["horas"].reindex(fechas).fillna(0)
            esf["por_buque"][vid] = [_r(v, 0) for v in s]
    return lista, esf


def grilla(g: pd.DataFrame) -> dict[int, dict]:
    out = {}
    for anio, x in g.groupby("anio"):
        artes = sorted(x["arte"].unique())
        idx = {a: i for i, a in enumerate(artes)}
        out[int(anio)] = {"anio": int(anio), "artes": artes, "resolucion": 0.1,
                          "celdas": [[_r(r.lat, 2), _r(r.lon, 2), idx[r.arte], _r(r.horas, 1), int(r.buques or 0)]
                                     for r in x.itertuples()]}
    return out


BANDERAS = {"ARG": "Argentina", "CHN": "China", "ESP": "España", "VUT": "Vanuatu", "KOR": "Corea del Sur",
            "TWN": "Taiwán", "FLK": "Islas Malvinas (registro FLK)", "PRT": "Portugal", "RUS": "Rusia",
            "CMR": "Camerún", "URY": "Uruguay", "EST": "Estonia", "JPN": "Japón", "PAN": "Panamá", "BLZ": "Belice",
            "LBR": "Liberia", "MHL": "Islas Marshall", "GBR": "Reino Unido", "NOR": "Noruega", "CHL": "Chile",
            "BRA": "Brasil", "SHN": "Santa Elena (registro SHN)", "MLT": "Malta", "POL": "Polonia", "LTU": "Lituania",
            "UKR": "Ucrania", "NAM": "Namibia", "ZAF": "Sudáfrica", "TGO": "Togo", "BOL": "Bolivia", "KNA":
            "San Cristóbal y Nieves", "SLE": "Sierra Leona", "COM": "Comoras", "CYP": "Chipre", "IDN": "Indonesia",
            "TZA": "Tanzania", "SEN": "Senegal", "GHA": "Ghana", "VCT": "San Vicente y las Granadinas", "PER": "Perú",
            "ECU": "Ecuador", "MEX": "México", "USA": "Estados Unidos", "FRA": "Francia", "NLD": "Países Bajos",
            "": "Sin bandera conocida"}


def milla201(m: dict[str, pd.DataFrame], esfuerzo_arg: pd.DataFrame | None, descargado: str | None = None,
             n_banderas: int = 5) -> dict | None:
    """Franja de alta mar al este de la ZEE: horas por bandera y mes, por año, buques y grilla del último año."""
    ban, buq, gri = m.get("banderas"), m.get("buques"), m.get("grilla")
    if ban is None or not len(ban):
        return None
    fechas = pd.date_range(ban["fecha"].min(), ban["fecha"].max(), freq="MS")
    tot = ban.groupby("bandera")["horas"].sum().sort_values(ascending=False)
    principales = [b for b in tot.index if b][:n_banderas]  # la bandera vacía (sin dato) va a «Otras»
    anios = sorted(ban["fecha"].dt.year.unique().tolist())

    def serie(d):
        return [_r(v, 0) for v in d.groupby("fecha")["horas"].sum().reindex(fechas).fillna(0)]

    banderas = []
    for b in principales + ["OTRAS"]:
        d = ban[ban["bandera"] == b] if b != "OTRAS" else ban[~ban["bandera"].isin(principales)]
        por_anio = d.groupby(d["fecha"].dt.year)["horas"].sum()
        n_buq = buq[buq["bandera"] == b].groupby("anio")["vesselId"].nunique() if b != "OTRAS" else \
            buq[~buq["bandera"].isin(principales)].groupby("anio")["vesselId"].nunique()
        banderas.append({"codigo": b, "nombre": BANDERAS.get(b, b) if b != "OTRAS" else "Otras banderas",
                         "mensual": serie(d), "anual": {str(a): _r(por_anio.get(a, 0), 0) for a in anios},
                         "buques": {str(a): int(n_buq.get(a, 0)) for a in anios}})
    # un año está completo si terminó antes de la descarga (GFW publica con unos días de demora)
    hoy = pd.Timestamp(descargado) if descargado else pd.Timestamp.today()
    ultimo_completo = max(a for a in anios if a < hoy.year)
    u = buq[buq["anio"] == ultimo_completo].sort_values("horas", ascending=False)
    por_buque = buq.pivot_table(index="vesselId", columns="anio", values="horas", aggfunc="sum").fillna(0)
    top = [{"nombre": r.nombre, "bandera": r.bandera, "pais": BANDERAS.get(r.bandera, r.bandera), "arte": r.arte,
            "mmsi": r.mmsi, "imo": r.imo, "gfw": r.vesselId, "horas": _r(r.horas, 0),
            "por_anio": {str(a): _r(por_buque.loc[r.vesselId].get(a, 0), 0) for a in anios}}
           for r in u.head(100).itertuples()]
    artes = u.groupby("arte")["horas"].sum().sort_values(ascending=False)
    grilla = None
    if gri is not None and len(gri):
        anio_g = ultimo_completo if ultimo_completo in set(gri["anio"]) else gri["anio"].max()
        g = gri[gri["anio"] == anio_g]
        codigos = principales + ["OTRAS"]
        idx = {c: i for i, c in enumerate(codigos)}
        g = g.assign(b=g["bandera"].where(g["bandera"].isin(principales), "OTRAS"))
        g = g.groupby(["lat", "lon", "b"], as_index=False).agg(horas=("horas", "sum"), buques=("buques", "sum"))
        grilla = {"anio": int(anio_g),
                  "banderas": codigos, "celdas": [[_r(r.lat, 2), _r(r.lon, 2), idx[r.b], _r(r.horas, 1),
                                                   int(r.buques or 0)] for r in g.itertuples()]}
    arg_zee = None
    if esfuerzo_arg is not None and len(esfuerzo_arg):
        e = esfuerzo_arg.groupby(esfuerzo_arg["fecha"].dt.year)["horas"].sum()
        arg_zee = {str(a): _r(e.get(a, 0), 0) for a in anios}
    return _limpiar({
        "fechas": [f"{f:%Y-%m}" for f in fechas], "anios": anios, "ultimo_completo": int(ultimo_completo),
        "total": {"mensual": serie(ban), "anual": {str(a): _r(ban[ban["fecha"].dt.year == a]["horas"].sum(), 0)
                                                     for a in anios},
                  "buques": {str(a): int(buq[buq["anio"] == a]["vesselId"].nunique()) for a in anios},
                  "banderas": {str(a): int(ban[ban["fecha"].dt.year == a]["bandera"].nunique()) for a in anios}},
        "banderas": banderas, "artes": [[k, _r(v, 0)] for k, v in artes.items()], "top_buques": top,
        "grilla": grilla, "argentina_en_zee": arg_zee,
    })


def calamar(m: pd.DataFrame, h8999: pd.DataFrame, cat: pd.DataFrame, esfuerzo: pd.DataFrame | None,
            grilla_arg: pd.DataFrame | None, m201: dict[str, pd.DataFrame], especie: str = "Calamar Illex") -> dict:
    """Temporada de calamar: desembarques mensuales por año, horas de los poteros dentro de la ZEE (flota argentina)
    y en la Milla 201 (todas las banderas), grilla de poteros y buques con más horas."""
    d = m[(m["dimension"] == "especie") & (m["valor"] == especie)]
    viejos = h8999[h8999["especie"] == especie].groupby("fecha")["toneladas"].sum()
    por_anio = {}
    for serie, completos in ((viejos, None), (d.set_index("fecha")["toneladas"], d.set_index("fecha")["completo"])):
        for f, t in serie.items():
            ok = True if completos is None else bool(completos.get(f, True))
            por_anio.setdefault(int(f.year), [None] * 12)[f.month - 1] = _r(t) if ok else None
    hasta = d.loc[d["completo"], "fecha"].max()
    potera_arg = None
    if esfuerzo is not None and len(esfuerzo):
        ids = set(cat.loc[cat["arte"] == "Potera", "vesselId"].dropna())
        e = esfuerzo[esfuerzo["vesselId"].isin(ids)].groupby("fecha")["horas"].sum()
        potera_arg = e
    art = m201.get("artes")
    potera_alta = art[art["arte"] == "Potera"].groupby("fecha")["horas"].sum() if art is not None and len(art) else None
    fechas = pd.date_range("2020-01-01", max(x.index.max() for x in (potera_arg, potera_alta) if x is not None),
                           freq="MS") if (potera_arg is not None or potera_alta is not None) else []
    esf = {"fechas": [f"{f:%Y-%m}" for f in fechas],
           "zee_argentina": [_r(potera_arg.get(f, 0), 0) for f in fechas] if potera_arg is not None else None,
           "alta_mar": [_r(potera_alta.get(f, 0), 0) for f in fechas] if potera_alta is not None else None}
    grillas = {}
    gra = m201.get("grilla_artes")
    for anio in sorted(set(grilla_arg["anio"]) if grilla_arg is not None and len(grilla_arg) else []):
        celdas = [[_r(r.lat, 2), _r(r.lon, 2), 0, _r(r.horas, 1), int(r.buques or 0)]
                  for r in grilla_arg[(grilla_arg["anio"] == anio) & (grilla_arg["arte"] == "Potera")].itertuples()]
        if gra is not None and len(gra):
            celdas += [[_r(r.lat, 2), _r(r.lon, 2), 1, _r(r.horas, 1), int(r.buques or 0)]
                       for r in gra[(gra["anio"] == anio) & (gra["arte"] == "Potera")].itertuples()]
        grillas[str(int(anio))] = celdas
    anios_horas = sorted(c[6:] for c in cat.columns if c.startswith("horas_") and c[6:].isdigit())
    pot = cat[cat["arte"] == "Potera"].copy()
    ref = str(hasta.year - 1) if hasta.month < 12 else str(hasta.year)
    col = f"horas_{ref}" if f"horas_{ref}" in pot else f"horas_{anios_horas[-1]}"
    pot = pot.sort_values(col, ascending=False).head(25)
    flota_arg = [{"id": f"m{r.matricula}" if isinstance(r.matricula, str) and r.fuente == "CITC" else f"g{r.vesselId}",
                  "nombre": r.buque if isinstance(r.buque, str) else r.nombre, "horas": _r(getattr(r, col), 0),
                  "eslora": _r(r.eslora_m)} for r in pot.itertuples()]
    buq = m201.get("buques")
    alta = []
    if buq is not None and len(buq):
        u = buq[(buq["arte"] == "Potera") & (buq["anio"] == int(ref))].sort_values("horas", ascending=False).head(25)
        alta = [{"nombre": r.nombre, "bandera": r.bandera, "pais": BANDERAS.get(r.bandera, r.bandera),
                 "horas": _r(r.horas, 0), "gfw": r.vesselId} for r in u.itertuples()]
    return _limpiar({"especie": especie, "datos_hasta": f"{hasta:%Y-%m}", "anio_referencia": int(ref),
                     "desembarques": {str(a): v for a, v in sorted(por_anio.items())},
                     "esfuerzo": esf, "grillas": grillas, "poteros_argentinos": flota_arg, "poteros_alta_mar": alta})


def _desembarques_por_anio(m: pd.DataFrame, h8999: pd.DataFrame, especie: str) -> tuple[dict, pd.Timestamp]:
    """{año: [12 meses]} con 1989-1999 y 2014 en adelante; los meses incompletos van en None."""
    d = m[(m["dimension"] == "especie") & (m["valor"] == especie)]
    viejos = h8999[h8999["especie"] == especie].groupby("fecha")["toneladas"].sum()
    por_anio: dict = {}
    for serie, completos in ((viejos, None), (d.set_index("fecha")["toneladas"], d.set_index("fecha")["completo"])):
        for f, t in serie.items():
            ok = True if completos is None else bool(completos.get(f, True))
            por_anio.setdefault(int(f.year), [None] * 12)[f.month - 1] = _r(t) if ok else None
    return {str(a): v for a, v in sorted(por_anio.items())}, d.loc[d["completo"], "fecha"].max()


def langostino(m: pd.DataFrame, h8999: pd.DataFrame, ep: pd.DataFrame, ef: pd.DataFrame, cat: pd.DataFrame,
               esfuerzo: pd.DataFrame | None, cuotas: pd.DataFrame, descargado: str | None = None,
               especie: str = "Langostino", n: int = 6) -> dict:
    """Temporada de langostino: desembarques mensuales por año, puertos y tipos de flota por año, horas de pesca
    mensuales de la flota langostinera (arrastreros de bandera argentina sin cuota individual, la misma flota de la
    estimación satelital) y sus buques con más horas."""
    from . import satelital as S

    por_anio, hasta = _desembarques_por_anio(m, h8999, especie)
    anios_p = sorted(int(a) for a in ep.loc[ep["especie"] == especie, "anio"].unique())

    def por_dim(df, col):
        x = df[df["especie"] == especie].groupby(["anio", col])["toneladas"].sum().unstack(fill_value=0)
        ult = x.loc[x.index.max()] if len(x) else pd.Series(dtype=float)
        top = [k for k in ult.sort_values(ascending=False).index if not str(k).startswith("Otr")][:n]
        filas = {str(int(a)): {**{k: _r(r.get(k, 0)) for k in top}, "Otros": _r(r.drop(labels=top).sum())}
                 for a, r in x.iterrows()}
        return {"nombres": top + ["Otros"], "anios": filas}

    esf = None
    flota = []
    if esfuerzo is not None and len(esfuerzo):
        e = S.meses_completos(S.esfuerzo_flota("arrastre_sin_cuota", cat, esfuerzo, cuotas), descargado)
        esf = {"fechas": [f"{f:%Y-%m}" for f in e.index], "horas": [_r(v, 0) for v in e.values]}
        con = set(cat.loc[cat["matricula"].isin(set(cuotas["matricula"])), "vesselId"].dropna())
        fl = cat[(cat["arte"] == "Arrastre") & cat["vesselId"].notna() & ~cat["vesselId"].isin(con)].copy()
        ref = hasta.year - 1 if hasta.month < 12 else hasta.year
        col = f"horas_{ref}" if f"horas_{ref}" in fl else sorted(c for c in fl if c.startswith("horas_2"))[-1]
        fl = fl.sort_values(col, ascending=False).head(25)
        flota = [{"id": f"m{r.matricula}" if isinstance(r.matricula, str) and r.fuente == "CITC" else f"g{r.vesselId}",
                  "nombre": r.buque if isinstance(r.buque, str) else r.nombre, "horas": _r(getattr(r, col), 0),
                  "eslora": _r(r.eslora_m)} for r in fl.itertuples()]
        n_buques = int((cat[(cat["arte"] == "Arrastre") & cat["vesselId"].notna() & ~cat["vesselId"].isin(con)]
                        [col].fillna(0) >= 50).sum())
    return _limpiar({"especie": especie, "datos_hasta": f"{hasta:%Y-%m}", "desembarques": por_anio,
                     "puertos": por_dim(ep, "puerto"), "flotas": por_dim(ef, "flota"), "anios_desglose": anios_p,
                     "esfuerzo": esf, "flota_buques": flota,
                     "anio_referencia": (hasta.year - 1 if hasta.month < 12 else hasta.year) if flota else None,
                     "buques_con_pesca": n_buques if flota else None})


def merluza(m: pd.DataFrame, h8999: pd.DataFrame, ep: pd.DataFrame, ef: pd.DataFrame, em: pd.DataFrame,
            cat: pd.DataFrame, esfuerzo: pd.DataFrame | None, cuotas: pd.DataFrame, descargado: str | None = None,
            especie: str = "Merluza hubbsi", anio_cuota: int | None = None, n: int = 6) -> dict:
    """Temporada de merluza hubbsi: lo mismo que la de langostino (desembarques por año y mes, puertos, flotas, horas de
    la flota en el mar) más el desembarque por stock y el acumulado del stock Sur del 41° frente a la suma de las CITC
    del año, que es solo una parte de lo permitido (la CMP incluye reservas que no son CITC)."""
    from . import satelital as S

    base = langostino(m, h8999, ep, ef, cat, esfuerzo, cuotas, descargado, especie=especie, n=n)
    # la flota en el mar de la merluza: los buques con CITC de merluza (no la langostinera)
    if esfuerzo is not None and len(esfuerzo):
        e = S.meses_completos(S.esfuerzo_flota("cuota_merluza", cat, esfuerzo, cuotas), descargado)
        base["esfuerzo"] = {"fechas": [f"{f:%Y-%m}" for f in e.index], "horas": [_r(v, 0) for v in e.values]}
        mat = set(cuotas.loc[cuotas["especie"] == especie, "matricula"])
        fl = cat[cat["matricula"].isin(mat) & cat["vesselId"].notna()].copy()
        ref = base["anio_referencia"] or int(base["datos_hasta"][:4])
        col = f"horas_{ref}"
        fl = fl.sort_values(col, ascending=False).head(25)
        base["flota_buques"] = [{"id": f"m{r.matricula}", "nombre": r.buque if isinstance(r.buque, str) else r.nombre,
                                 "titular": r.titular if isinstance(r.titular, str) else None,
                                 "horas": _r(getattr(r, col), 0), "eslora": _r(r.eslora_m)} for r in fl.itertuples()]
        base["buques_con_pesca"] = int((cat[cat["matricula"].isin(mat)][col].fillna(0) >= 50).sum())
    x = em[em["especie"] == especie].copy()
    x["anio"] = x["fecha"].dt.year
    completos = set(m.loc[m["completo"], "fecha"])
    x = x[x["fecha"].isin(completos)]
    por_stock = x.groupby(["anio", "stock"])["toneladas"].sum().unstack(fill_value=0)
    por_stock = por_stock[por_stock.sum().sort_values(ascending=False).index]  # el stock principal primero
    base["stocks"] = {"nombres": list(por_stock.columns),
                      "anios": {str(int(a)): {k: _r(v) for k, v in r.items()} for a, r in por_stock.iterrows()}}
    anio_cuota = anio_cuota or int(base["datos_hasta"][:4])
    sur = x[(x["stock"] == "Sur del 41") & (x["anio"] == anio_cuota)].groupby(x["fecha"].dt.month)["toneladas"].sum()
    citc = float(cuotas.loc[cuotas["especie"] == especie, "toneladas"].sum())
    base["cuota"] = {"anio": anio_cuota, "citc_t": _r(citc), "buques": int(cuotas.loc[cuotas["especie"] == especie,
                                                                                         "matricula"].nunique()),
                     "sur_acumulado": [_r(v) for v in sur.reindex(range(1, 13)).cumsum().where(
                         sur.reindex(range(1, 13)).notna()).tolist()]}
    return _limpiar(base)


def cuota_actividad(cuotas: pd.DataFrame, cat: pd.DataFrame, anio: int, especie: str = "Merluza hubbsi",
                    umbral_inactivo: float = 50.0) -> dict:
    """La cuota de cada buque (CITC del año) frente a sus horas de pesca aparente (AIS) en ese mismo año, y lo mismo
    sumado por titular, porque la cuota es transferible entre los buques de una empresa."""
    q = cuotas[cuotas["especie"] == especie][["matricula", "buque", "titular", "estado", "citc_pct", "toneladas"]]
    col, prev = f"horas_{anio}", f"horas_{anio - 1}"
    cols_h = sorted(c for c in cat.columns if c.startswith("horas_") and c[6:].isdigit())
    x = q.merge(cat[["matricula", "vesselId", "arte", "eslora_m", *cols_h, "ultima_transmision"]], on="matricula",
                how="left")
    x["ultimo_anio_pesca"] = [max((int(c[6:]) for c in cols_h if (getattr(r, c) or 0) >= umbral_inactivo), default=None)
                              for r in x.itertuples()]

    def situacion(r):
        if isinstance(r.estado, str) and r.estado:
            return "siniestrado"
        if not isinstance(r.vesselId, str):
            return "sin_ais"
        return "inactivo" if (getattr(r, col) or 0) < umbral_inactivo else "activo"

    x["situacion"] = [situacion(r) for r in x.itertuples()]
    con_ais = x[x["situacion"].isin(["activo", "inactivo"])]
    tot_t, tot_h = con_ais["toneladas"].sum(), con_ais[col].sum()
    act = x[x["situacion"] == "activo"]
    hpt = (act[col] / act["toneladas"]).median()
    buques = [{"id": f"m{r.matricula}", "buque": r.buque, "titular": r.titular if isinstance(r.titular, str) else None,
               "estado": r.estado or None, "t": _r(r.toneladas), "pct": _r(r.citc_pct, 4), "eslora": _r(r.eslora_m),
               "horas": _r(getattr(r, col), 0), "horas_prev": _r(getattr(r, prev), 0), "situacion": r.situacion,
               "indice": _r((getattr(r, col) / tot_h) / (r.toneladas / tot_t), 2)
               if r.situacion in ("activo", "inactivo") and tot_h else None,
               "ultima_ais": r.ultima_transmision if isinstance(r.ultima_transmision, str) else None,
               "ultimo_anio_pesca": int(r.ultimo_anio_pesca) if pd.notna(r.ultimo_anio_pesca) else None}
              for r in x.sort_values("toneladas", ascending=False).itertuples()]
    t = x[x["titular"].notna()].groupby("titular").agg(
        buques=("matricula", "nunique"), t=("toneladas", "sum"),
        con_ais=("situacion", lambda s: int(s.isin(["activo", "inactivo"]).sum())),
        inactivos=("situacion", lambda s: int((s == "inactivo").sum())),
        sin_ais=("situacion", lambda s: int((s == "sin_ais").sum())), horas=(col, "sum"))
    t_ais = con_ais[con_ais["titular"].notna()].groupby("titular")["toneladas"].sum()
    total_q = q["toneladas"].sum()
    titulares = [{"titular": k, "buques": int(r.buques), "t": _r(r.t), "pct_cuota": _r(r.t / total_q * 100, 2),
                  "horas": _r(r.horas, 0), "pct_horas": _r(r.horas / tot_h * 100, 2) if tot_h else None,
                  "indice": _r((r.horas / tot_h) / (t_ais.get(k, 0) / tot_t), 2) if t_ais.get(k, 0) and tot_h else None,
                  "con_ais": int(r.con_ais), "inactivos": int(r.inactivos), "sin_ais": int(r.sin_ais)}
                 for k, r in t.sort_values("t", ascending=False).iterrows()]
    from scipy.stats import spearmanr

    rho = spearmanr(act["toneladas"], act[col]).statistic if len(act) > 5 else None
    resumen = {s: {"buques": int((x["situacion"] == s).sum()), "t": _r(x.loc[x["situacion"] == s, "toneladas"].sum())}
               for s in ("activo", "inactivo", "sin_ais", "siniestrado")}
    return _limpiar({"especie": especie, "anio": anio, "umbral_inactivo_h": umbral_inactivo, "total_t": _r(total_q),
                     "resumen": resumen, "horas_por_tonelada_mediana": _r(hpt, 2), "spearman": _r(rho, 2),
                     "horas_por_tonelada_total": _r(tot_h / tot_t, 3) if tot_t else None,
                     "buques": buques, "titulares": titulares})


def pronostico(modelo: Path | None) -> dict | None:
    """El pronóstico vigente del registro: de ``modelo`` (carpeta de ``mararg entrenar``) o del Hub."""
    try:
        if modelo is not None and (modelo / "pronosticos.csv").exists():
            pr, cat, ver = (modelo / "pronosticos.csv", modelo / "catalogo.json", modelo / "version.json")
        else:
            from huggingface_hub import hf_hub_download
            pr, cat, ver = (Path(hf_hub_download(REPO_MODELOS, f)) for f in
                            ("pronosticos.csv", "catalogo.json", "version.json"))
    except Exception:
        return None
    p = pd.read_csv(pr)
    catalogo = {c["serie"]: c for c in json.loads(Path(cat).read_text(encoding="utf-8"))}
    v = json.loads(Path(ver).read_text(encoding="utf-8"))
    out = {"version": v.get("version"), "datos_hasta": v.get("datos_hasta"), "series": {}}
    for serie, g in p.groupby("serie"):
        c = catalogo.get(serie, {})
        out["series"][serie] = _limpiar({
            "dimension": c.get("dimension"), "valor": c.get("valor"), "modelo": c.get("modelo"),
            "nombre_modelo": c.get("nombre_modelo"), "mase": c.get("mase"), "cobertura80": c.get("cobertura80"),
            "mejora": c.get("mejora_al_ingenuo"), "intervalo": c.get("intervalo"),
            "evaluacion_intervalo": c.get("evaluacion_intervalo"),
            "f": [[str(r.fecha)[:7], _r(r.pronostico), _r(r.inf80), _r(r.sup80)] for r in g.itertuples()]})
    return out


FICHA_EXPO = {"Langostino": "langostino", "Calamar": "calamar-illex", "Merluza": "merluza-hubbsi",
              "Merluza negra": "merluza-negra", "Corvina": "corvina-blanca", "Anchoíta": "anchoita",
              "Centolla y cangrejos": "centolla"}


PRECIO_VOLUMEN = {"Langostino": "Langostino", "Calamar": "Calamar Illex", "Merluza": "Merluza hubbsi"}


def precio_volumen(x: pd.DataFrame, m: pd.DataFrame, hasta_anio: int) -> dict:
    """Por especie y año completo: toneladas desembarcadas, kilos y dólares exportados y precio medio; la variación
    anual del valor exportado separada en volumen y precio ((1 + valor) = (1 + volumen)·(1 + precio)); y la correlación
    de rangos entre desembarque y precio. Describe; con pocos años, no prueba causalidad."""
    from scipy.stats import spearmanr

    out = {}
    for g, esp in PRECIO_VOLUMEN.items():
        e = x[x["grupo"] == g].groupby(x["fecha"].dt.year).agg(usd=("usd", "sum"), kg=("kg", "sum"))
        y = m[(m["dimension"] == "especie") & (m["valor"] == esp) & m["completo"]]
        y = y.groupby(y["fecha"].dt.year)["toneladas"].sum()
        d = e.join(y.rename("t"), how="inner")
        d = d[(d.index <= hasta_anio) & (d["kg"] > 0)]
        if len(d) < 3:
            continue
        d["p"] = d["usd"] / d["kg"]
        anios = []
        for a, r in d.iterrows():
            fila = {"anio": int(a), "t_desembarcadas": _r(r.t), "t_exportadas": _r(r.kg / 1000), "usd": _r(r.usd),
                    "usd_kg": _r(r.p, 2)}
            if a - 1 in d.index:
                b = d.loc[a - 1]
                fila |= {"var_valor_pct": _r((r.usd / b.usd - 1) * 100, 1),
                         "var_volumen_pct": _r((r.kg / b.kg - 1) * 100, 1),
                         "var_precio_pct": _r((r.p / b.p - 1) * 100, 1),
                         "var_desembarque_pct": _r((r.t / b.t - 1) * 100, 1)}
            anios.append(fila)
        rho = spearmanr(d["t"], d["p"])
        dv = d.pct_change().dropna()
        out[g] = {"especie_desembarque": esp, "anios": anios, "n": int(len(d)),
                  "rho_desembarque_precio": _r(float(rho.statistic), 2), "p_valor": _r(float(rho.pvalue), 3),
                  "rho_variaciones": _r(float(spearmanr(dv["t"], dv["p"]).statistic), 2)}
    return out


def exportaciones(x: pd.DataFrame, n_destinos: int = 8, m: pd.DataFrame | None = None) -> dict:
    """Exportaciones pesqueras (INDEC): por grupo de especie y año, los últimos 12 meses, la serie mensual, el precio
    medio (USD por kg) y los destinos. Sin los productos de agua dulce."""
    x = x[x["grupo"] != "Agua dulce (excluido)"].copy()
    ultimo = x["fecha"].max()
    u12 = x[x["fecha"] > ultimo - pd.DateOffset(months=12)]
    p12 = x[(x["fecha"] <= ultimo - pd.DateOffset(months=12)) & (x["fecha"] > ultimo - pd.DateOffset(months=24))]
    confid = x["pais"].str.lower().str.startswith("confidencial")

    def agg(d):
        usd, kg = d["usd"].sum(), d["kg"].sum()
        return {"usd": _r(usd), "t": _r(kg / 1000), "usd_kg": _r(usd / kg, 2) if kg else None}

    orden = u12.groupby("grupo")["usd"].sum().sort_values(ascending=False).index.tolist()
    orden = [g for g in orden if g != "Otros pescados y mariscos" and u12.loc[u12["grupo"] == g, "usd"].sum() > 0]
    orden.append("Otros pescados y mariscos")
    total12 = u12["usd"].sum()
    grupos = []
    for g in orden:
        a, b = u12[u12["grupo"] == g], p12[p12["grupo"] == g]
        d = a[~a["pais"].str.lower().str.startswith("confidencial")].groupby("pais")["usd"].sum().sort_values(
            ascending=False)
        d = d[d > 0]
        conf = a.loc[a["pais"].str.lower().str.startswith("confidencial"), "usd"].sum()
        tot = a["usd"].sum()
        destinos = [{"pais": k, "usd": _r(v), "pct": _r(v / tot * 100, 1)} for k, v in d.head(n_destinos).items()]
        resto = d.iloc[n_destinos:].sum()
        grupos.append({"grupo": g, "ficha": FICHA_EXPO.get(g), **agg(a), "pct": _r(a["usd"].sum() / total12 * 100, 1),
                       "var_pct": _r((a["usd"].sum() / b["usd"].sum() - 1) * 100, 1) if b["usd"].sum() else None,
                       "destinos": destinos, "otros_destinos_usd": _r(resto), "confidencial_usd": _r(conf),
                       "productos": [{"ncm": k[0], "descripcion": k[1], "usd": _r(v)} for k, v in
                                     a.groupby(["ncm", "descripcion"])["usd"].sum().sort_values(ascending=False)
                                     .head(5).items()]})
    anual = []
    for (anio, g), d in x.groupby([x["fecha"].dt.year, "grupo"]):
        anual.append({"anio": int(anio), "grupo": g, **agg(d)})
    meses = sorted(x["fecha"].dt.strftime("%Y-%m").unique())
    mensual = {g: [_r(v / 1e6, 2) for v in x[x["grupo"] == g].groupby(x["fecha"].dt.strftime("%Y-%m"))["usd"].sum()
                   .reindex(meses).fillna(0)] for g in orden}
    dest = u12[~confid.loc[u12.index]].groupby(["pais", "iso2"], dropna=False)["usd"].sum().sort_values(ascending=False)
    destinos = [{"pais": k[0], "iso2": k[1] if isinstance(k[1], str) else None, "usd": _r(v),
                 "pct": _r(v / total12 * 100, 1),
                 "grupos": {g: _r(w) for g, w in u12[u12["pais"] == k[0]].groupby("grupo")["usd"].sum()
                            .sort_values(ascending=False).head(3).items()}} for k, v in dest.head(15).items()]
    return _limpiar({
        "hasta": f"{ultimo:%Y-%m}", "desde": f"{x['fecha'].min():%Y-%m}",
        "ultimos12": {"desde": f"{ultimo - pd.DateOffset(months=11):%Y-%m}", "hasta": f"{ultimo:%Y-%m}", **agg(u12),
                      "var_pct": _r((total12 / p12["usd"].sum() - 1) * 100, 1) if p12["usd"].sum() else None,
                      "confidencial_pct": _r(u12.loc[confid.loc[u12.index], "usd"].sum() / total12 * 100, 1),
                      "paises": int(u12.loc[~confid.loc[u12.index], "pais"].nunique())},
        "grupos": grupos, "anual": anual, "meses": meses, "mensual_musd": mensual, "destinos": destinos,
        "anio_completo": int(ultimo.year - (0 if ultimo.month == 12 else 1)),
        "precio_volumen": precio_volumen(x, m, int(ultimo.year - (0 if ultimo.month == 12 else 1)))
        if m is not None else None,
    })


def satelital(m: pd.DataFrame, cat: pd.DataFrame, esfuerzo: pd.DataFrame, cuotas: pd.DataFrame,
              descargado: str | None) -> dict:
    """Estimación satelital del mes (ver ``mararg.satelital``). Solo publica las especies en las que, evaluada con
    origen móvil, le gana al ingenuo estacional y al SARIMA a un mes: la regla se vuelve a aplicar cada mes."""
    from . import satelital as S

    especies, descartadas = {}, {}
    for esp, (flota, desc) in S.ESPECIES.items():
        y = m[(m["dimension"] == "especie") & (m["valor"] == esp) & m["completo"]].set_index("fecha")["toneladas"]
        y = y.reindex(pd.date_range("2014-01-01", y.index.max(), freq="MS")).fillna(0)
        e = S.meses_completos(S.esfuerzo_flota(flota, cat, esfuerzo, cuotas), descargado)
        r = S.evaluar(y, e)
        mae = r["mae"]
        resumen = {"mae": {k: _r(v) for k, v in mae.items()}, "cobertura80": _r(r["cobertura80"] * 100, 1),
                   "n": r["n"], "n_intervalo": r["n_intervalo"],
                   "mejora_ingenuo_pct": _r((mae["estimado"] / mae["ingenuo"] - 1) * 100, 1),
                   "mejora_sarima_pct": _r((mae["estimado"] / mae["sarima"] - 1) * 100, 1),
                   "por_anio": {str(a): {k: _r(v) for k, v in g.items()} for a, g in r["por_anio"].items()}}
        if not (mae["estimado"] < mae["ingenuo"] and mae["estimado"] < mae["sarima"]):
            descartadas[esp] = resumen
            continue
        filas = [{k: (_r(v) if isinstance(v, float) else v) for k, v in f.items()} for f in r["filas"]]
        especies[esp] = {"flota": desc, **resumen, "meses": filas,
                         "pendientes": [f for f in filas if f["observado"] is None],
                         "fuera80": [f["mes"] for f in filas if f["observado"] is not None and f["inf80"] is not None
                                     and not f["inf80"] <= f["observado"] <= f["sup80"]]}
    return _limpiar({"descargado_gfw": descargado, "especies": especies, "descartadas": descartadas,
                     "metodo": "log(1 + t) ~ log(1 + horas) + mes, ajustada desde 2020; origen móvil desde 2022; "
                               "intervalo del 80 % con los errores fuera de muestra de los últimos 24 meses."})


MESES_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
            "noviembre", "diciembre"]


def _es(v: float, dec: int = 0) -> str:
    """Número con formato argentino: 1.234,5."""
    s = f"{v:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def _var(a: float, b: float) -> float | None:
    return (a / b - 1) * 100 if b else None


def _pct_txt(v: float | None) -> str:
    if v is None:
        return "sin comparación"
    return f"{'+' if v > 0 else ''}{_es(v, 1)} %".replace("-", "−")


def _min(s: str) -> str:
    """«Calamar Illex» → «calamar Illex»: minúscula solo la primera letra."""
    return s[:1].lower() + s[1:]


def resumen(m: pd.DataFrame, cal: dict | None = None, sat: dict | None = None, cuo: dict | None = None,
            m201: dict | None = None, expo: dict | None = None, pr: dict | None = None, n: int = 3) -> dict:
    """Lo que cambió en el último mes completo, en frases cortas y con enlace a cada sección. Se arma solo con cada
    actualización; describe, no interpreta."""
    tot = m[(m["dimension"] == "total") & m["completo"]].set_index("fecha")["toneladas"]
    f = tot.index.max()
    f_ant = f - pd.DateOffset(years=1)
    etiqueta = f"{MESES_ES[f.month - 1]} de {f.year}"
    items = []

    # 1. desembarques del mes y acumulado del año
    t, t_ant = tot.get(f, 0.0), tot.get(f_ant, 0.0)
    acum = tot[(tot.index.year == f.year) & (tot.index <= f)].sum()
    acum_ant = tot[(tot.index.year == f.year - 1) & (tot.index.month <= f.month)].sum()
    v, va = _var(t, t_ant), _var(acum, acum_ant)
    items.append({"id": "desembarques", "titulo": "Desembarques del mes", "valor": f"{_es(t / 1000, 1)} mil t",
                  "tono": "sube" if (v or 0) > 0 else "baja", "enlace": "#/historia",
                  "texto": f"En {etiqueta} se desembarcaron {_es(t)} t, {_pct_txt(v)} frente a {MESES_ES[f.month - 1]} "
                           f"de {f.year - 1}. En lo que va del año suman {_es(acum / 1000, 1)} mil t, {_pct_txt(va)} "
                           f"frente al mismo período de {f.year - 1}."})

    # 2 y 3. especies y puertos que más cambiaron frente al mismo mes del año anterior
    for dim, titulo, enlace in (("especie", "Especies que más cambiaron", "#/especies"),
                                ("puerto", "Puertos que más cambiaron", "#/puertos")):
        d = m[(m["dimension"] == dim) & m["fecha"].isin([f, f_ant])].pivot_table(
            index="valor", columns="fecha", values="toneladas", aggfunc="sum").reindex(columns=[f_ant, f]).fillna(0)
        d = d[(d.max(axis=1) >= 500) & ~d.index.str.startswith("Otr")]
        dif = (d[f] - d[f_ant]).sort_values()
        sub = [(k, x, _var(d.loc[k, f], d.loc[k, f_ant])) for k, x in dif[dif > 0].iloc[::-1].head(n).items()]
        baj = [(k, x, _var(d.loc[k, f], d.loc[k, f_ant])) for k, x in dif[dif < 0].head(n).items()]

        def fr(lst):
            return "; ".join(f"{k} ({'+' if x > 0 else '−'}{_es(abs(x))} t" + (f", {_pct_txt(p)})" if p is not None
                                                                              and abs(p) < 1000 else ")")
                             for k, x, p in lst)
        items.append({"id": dim, "titulo": titulo, "enlace": enlace, "tono": "neutro",
                      "valor": sub[0][0] if sub else (baj[0][0] if baj else "—"),
                      "texto": (f"Frente a {MESES_ES[f.month - 1]} de {f.year - 1}, subieron: {fr(sub)}. "
                                if sub else "") + (f"Bajaron: {fr(baj)}." if baj else ""),
                      "sube": [{"nombre": k, "dif_t": _r(x), "var_pct": _r(p, 1)} for k, x, p in sub],
                      "baja": [{"nombre": k, "dif_t": _r(x), "var_pct": _r(p, 1)} for k, x, p in baj]})

    # 4. temporada de calamar: acumulado del año frente al promedio de los años anteriores
    il = m[(m["dimension"] == "especie") & (m["valor"] == "Calamar Illex") & m["completo"]].set_index("fecha")[
        "toneladas"]
    if len(il):
        ac = il[(il.index.year == f.year) & (il.index <= f)].sum()
        prev = [il[(il.index.year == a) & (il.index.month <= f.month)].sum() for a in range(f.year - 5, f.year)]
        prom = sum(prev) / len(prev)
        items.append({"id": "calamar", "titulo": "Temporada de calamar", "valor": f"{_es(ac / 1000, 1)} mil t",
                      "tono": "sube" if ac >= prom else "baja", "enlace": "#/calamar",
                      "texto": f"De enero a {MESES_ES[f.month - 1]} se desembarcaron {_es(ac)} t de calamar Illex, "
                               f"{_pct_txt(_var(ac, prom))} frente al promedio de {f.year - 5}-{f.year - 1} para el "
                               f"mismo período."})

    # 5. estimación satelital frente al dato declarado
    if sat and sat.get("especies"):
        partes, fuera, pend = [], [], []
        for esp, s in sat["especies"].items():
            obs = [x for x in s["meses"] if x.get("observado") is not None and x.get("inf80") is not None]
            if obs:
                u = obs[-1]
                partes.append(f"{_min(esp)}: estimado {_es(u['estimado'])} t, declarado {_es(u['observado'])} t "
                              f"({MESES_ES[int(u['mes'][5:]) - 1]})")
                if not u["inf80"] <= u["observado"] <= u["sup80"]:
                    fuera.append(_min(esp))
            for p in s.get("pendientes", []):
                if p.get("inf80") is not None:
                    pend.append(f"{_min(esp)} de {MESES_ES[int(p['mes'][5:]) - 1]}: {_es(p['estimado'])} t "
                                f"(80 %: {_es(p['inf80'])} a {_es(p['sup80'])} t)")
        texto = "Con las horas de pesca medidas por satélite: " + "; ".join(partes) + "."
        texto += (f" Quedó fuera del intervalo del 80 %: {', '.join(fuera)} (pasa 1 de cada 5 meses; no indica una "
                  "irregularidad)." if fuera else
                  f" {'Los dos' if len(partes) == 2 else 'Todos'} quedaron dentro del intervalo del 80 %.")
        if pend:
            texto += " Estimación del mes sin dato oficial todavía: " + "; ".join(pend) + "."
        items.append({"id": "satelital", "titulo": "Estimación satelital", "tono": "neutro",
                      "valor": "dentro del intervalo" if not fuera else "fuera del intervalo",
                      "enlace": "#/especies/langostino", "texto": texto})

    # 6. Milla 201: horas de otras banderas en la alta mar junto a la ZEE
    if m201 and m201.get("fechas"):
        fe = m201["fechas"]
        k, ka = f"{f:%Y-%m}", f"{f_ant:%Y-%m}"
        if k in fe:
            h = m201["total"]["mensual"][fe.index(k)]
            ha = m201["total"]["mensual"][fe.index(ka)] if ka in fe else None
            top = max(m201["banderas"], key=lambda b: b["mensual"][fe.index(k)])
            parte = top["mensual"][fe.index(k)] / h * 100 if h else 0
            items.append({"id": "milla201", "titulo": "Milla 201", "valor": f"{_es(h / 1000, 1)} mil h",
                          "tono": "neutro", "enlace": "#/milla201",
                          "texto": f"En {etiqueta}, los buques de otras banderas pescaron {_es(h)} horas en la alta "
                                   "mar "
                                   f"junto a la ZEE, {_pct_txt(_var(h, ha) if ha else None)} frente a "
                                   f"{MESES_ES[f.month - 1]} de {f.year - 1}. {top['nombre']}: {_es(parte, 0)} % de "
                                   "las horas."})

    # 7. cuota y actividad
    if cuo and cuo.get("resumen", {}).get("inactivo"):
        ri, tot_q = cuo["resumen"]["inactivo"], cuo["total_t"]
        items.append({"id": "cuotas", "titulo": "Cuota de merluza sin pesca", "valor": f"{ri['buques']} buques",
                      "tono": "neutro", "enlace": "#/cuotas",
                      "texto": f"{ri['buques']} buques con cuota de merluza hubbsi no registran pesca en {cuo['anio']} "
                               f"según su AIS; tienen {_es(ri['t'])} t, el {_es(ri['t'] / tot_q * 100, 1)} % de la "
                               "cuota. La cuota es transferible: puede pescarse con otros buques de la misma empresa."})

    # 8. exportaciones
    if expo and expo.get("meses"):
        u12 = expo["ultimos12"]
        me = expo["meses"]
        ult = me[-1]
        usd_mes = sum(v[-1] for v in expo["mensual_musd"].values())
        ia = me.index(f"{int(ult[:4]) - 1}{ult[4:]}") if f"{int(ult[:4]) - 1}{ult[4:]}" in me else None
        usd_ant = sum(v[ia] for v in expo["mensual_musd"].values()) if ia is not None else None
        g0 = expo["grupos"][0]
        items.append({"id": "exportaciones", "titulo": "Exportaciones", "valor": f"USD {_es(usd_mes, 0)} M",
                      "tono": "sube" if usd_ant and usd_mes > usd_ant else "baja", "enlace": "#/exportaciones",
                      "texto": f"En {MESES_ES[int(ult[5:]) - 1]} de {ult[:4]} se exportaron USD {_es(usd_mes, 0)} "
                               "millones en pescados y mariscos, "
                               f"{_pct_txt(_var(usd_mes, usd_ant) if usd_ant else None)}"
                               f" frente al mismo mes del año anterior. En 12 meses, USD {_es(u12['usd'] / 1e6, 0)} "
                               f"millones ({_pct_txt(u12.get('var_pct'))}); {g0['grupo'].lower()} es el "
                               f"{_es(g0['pct'], 0)} %."})

    # 9. pronóstico del mes siguiente
    if pr and (s := pr.get("series", {}).get("total-total")) and s.get("f"):
        sig = next((x for x in s["f"] if x[0] > f"{f:%Y-%m}"), None)
        if sig:
            mm = int(sig[0][5:])
            items.append({"id": "pronostico", "titulo": "Pronóstico", "valor": f"{_es(sig[1] / 1000, 1)} mil t",
                          "tono": "neutro", "enlace": "#/pronostico",
                          "texto": f"Para {MESES_ES[mm - 1]} de {sig[0][:4]} el modelo espera {_es(sig[1])} t de "
                                   f"desembarque total (80 %: {_es(sig[2])} a {_es(sig[3])} t)."})
    return _limpiar({"mes": f"{f:%Y-%m}", "etiqueta": etiqueta, "items": items})


WEB = "https://arielgiamportone.github.io/MarArg_Navigating_Data_public/"
DESCRIPCION_RSS = ("Lo que cambió cada mes en desembarques, especies, puertos, flotas, exportaciones y pronóstico, "
                   "generado con cada actualización. Fuentes: MAGyP, SSPyA, INDEC y Global Fishing Watch.")


def rss(resumenes: list[dict], n: int = 24) -> str:
    """Canal RSS 2.0 con un ítem por resumen mensual (el más reciente primero). La fecha de cada ítem es el día 9 del
    mes siguiente a las 06:17 UTC, cuando corre la actualización mensual que lo genera: así no cambia al reconstruir."""
    from email.utils import format_datetime
    from xml.sax.saxutils import escape

    def fecha(mes: str) -> str:
        a, m = int(mes[:4]), int(mes[5:7])
        a, m = (a + 1, 1) if m == 12 else (a, m + 1)
        return format_datetime(dt.datetime(a, m, 9, 6, 17, tzinfo=dt.UTC))

    items = []
    for r in sorted(resumenes, key=lambda x: x["mes"], reverse=True)[:n]:
        cuerpo = "".join(f"<h3>{escape(i['titulo'])}: {escape(i['valor'])}</h3><p>{escape(i['texto'])}</p>"
                         f"<p><a href=\"{WEB}{i['enlace']}\">Ver el detalle</a></p>" for i in r["items"])
        enlace = f"{WEB}#/resumen/{r['mes']}"
        items.append(f"""  <item>
    <title>{escape(f"Resumen de {r['etiqueta']}")}</title>
    <link>{enlace}</link>
    <guid isPermaLink="true">{enlace}</guid>
    <pubDate>{fecha(r['mes'])}</pubDate>
    <description><![CDATA[{cuerpo}]]></description>
  </item>""")
    ultima = fecha(max(r["mes"] for r in resumenes)) if resumenes else ""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
  <title>MarArg · resumen del mes de la pesca marítima argentina</title>
  <link>{WEB}#/resumen</link>
  <atom:link href="{WEB}datos/resumen.xml" rel="self" type="application/rss+xml"/>
  <description>{DESCRIPCION_RSS}</description>
  <language>es-AR</language>
  <lastBuildDate>{ultima}</lastBuildDate>
{chr(10).join(items)}
</channel>
</rss>
"""


def exportar(datos: Path, salida: Path, modelo: Path | None = None, monitoreo: Path | None = None) -> dict:
    salida.mkdir(parents=True, exist_ok=True)
    m = pd.read_parquet(datos / "mensual.parquet")
    a = pd.read_parquet(datos / "anual.parquet")
    ep = pd.read_parquet(datos / "sspya_especie_puerto.parquet")
    pf = pd.read_parquet(datos / "sspya_puerto_flota.parquet")
    ef = pd.read_parquet(datos / "sspya_especie_flota.parquet")
    tp = pd.read_csv(datos / "puertos.csv")
    proc = json.loads((datos / "procedencia.json").read_text(encoding="utf-8"))
    cuotas = pd.read_parquet(datos / "cuotas_citc.parquet")
    cat_b = pd.read_parquet(datos / "buques.parquet")
    esf = pd.read_parquet(datos / "gfw_esfuerzo.parquet") if (datos / "gfw_esfuerzo.parquet").exists() else None
    gri = pd.read_parquet(datos / "gfw_grilla.parquet") if (datos / "gfw_grilla.parquet").exists() else None
    bproc = json.loads((datos / "buques_procedencia.json").read_text(encoding="utf-8"))
    comun = C.construir(m, tp)

    tamanos = {}
    hasta = m.loc[m["completo"], "fecha"].max()
    tot = I.ultimos_12(m, "total").iloc[0]
    an = a[(a["dimension"] == "total")].set_index("anio")
    completos = an[an["completo"]]
    pico = completos["toneladas"].idxmax()
    tamanos["series.json"] = _escribir(salida, "series.json", series(m))
    tamanos["anual.json"] = _escribir(salida, "anual.json", anual(a))
    tamanos["puertos.json"] = _escribir(salida, "puertos.json", _limpiar(puertos(m, tp, ep, pf)))
    tamanos["especies.json"] = _escribir(salida, "especies.json", _limpiar(
        especies(m, comun["especies"], ep, ef, cuotas, comun["equivalencias"])))
    tamanos["flotas.json"] = _escribir(salida, "flotas.json", _limpiar(flotas(m, ef, pf)))
    lista_b, esf_b = buques(cat_b, cuotas, esf)
    tamanos["buques.json"] = _escribir(salida, "buques.json", lista_b)
    tamanos["buques_esfuerzo.json"] = _escribir(salida, "buques_esfuerzo.json", esf_b)
    anios_grilla = []
    if gri is not None and len(gri):
        for anio, g in grilla(gri).items():
            tamanos[f"esfuerzo_{anio}.json"] = _escribir(salida, f"esfuerzo_{anio}.json", g)
            anios_grilla.append(anio)
    m201 = {n: pd.read_parquet(datos / f"milla201_{n}.parquet") for n in ("banderas", "buques", "grilla")
            if (datos / f"milla201_{n}.parquet").exists()}
    mm = milla201(m201, esf, (bproc.get("gfw") or {}).get("descargado")) if m201 else None
    if mm:
        tamanos["milla201.json"] = _escribir(salida, "milla201.json", mm)
    m201c = {n: pd.read_parquet(datos / f"milla201_{n}.parquet") for n in ("artes", "buques", "grilla_artes")
             if (datos / f"milla201_{n}.parquet").exists()}
    h8999 = pd.read_parquet(datos / "desembarques_1989_1999.parquet")
    cal = calamar(m, h8999, cat_b, esf, gri, m201c)
    tamanos["langostino.json"] = _escribir(salida, "langostino.json", langostino(
        m, h8999, ep, ef, cat_b, esf, cuotas, (bproc.get("gfw") or {}).get("descargado")))
    em = pd.read_parquet(datos / "sspya_especie_mes.parquet")
    tamanos["merluza.json"] = _escribir(salida, "merluza.json", merluza(
        m, h8999, ep, ef, em, cat_b, esf, cuotas, (bproc.get("gfw") or {}).get("descargado"),
        anio_cuota=int(bproc["cuotas"]["anio"])))
    tamanos["calamar.json"] = _escribir(salida, "calamar.json", cal)
    anio_cuota = int(bproc["cuotas"]["anio"])
    cuo = cuota_actividad(cuotas, cat_b, anio_cuota) if f"horas_{anio_cuota}" in cat_b else None
    if cuo:
        tamanos["cuotas.json"] = _escribir(salida, "cuotas.json", cuo)
    expo = exportaciones(pd.read_parquet(datos / "exportaciones.parquet"), m=m) if (
        datos / "exportaciones.parquet").exists() else None
    if expo:
        tamanos["exportaciones.json"] = _escribir(salida, "exportaciones.json", expo)
    sat = satelital(m, cat_b, esf, cuotas, (bproc.get("gfw") or {}).get("descargado"))
    tamanos["satelital.json"] = _escribir(salida, "satelital.json", sat)
    pr = pronostico(modelo)
    if pr:
        tamanos["pronostico.json"] = _escribir(salida, "pronostico.json", pr)
    res = resumen(m, cal, sat, cuo, mm, expo, pr)
    tamanos["resumen.json"] = _escribir(salida, "resumen.json", res)
    # archivo: un resumen por mes, el primero que se generó (no se reescribe)
    arch = salida / "resumenes"
    arch.mkdir(exist_ok=True)
    if not (arch / f"{res['mes']}.json").exists():
        _escribir(arch, f"{res['mes']}.json", res)
    indice = sorted((p.stem for p in arch.glob("*.json") if p.stem != "indice"), reverse=True)
    _escribir(arch, "indice.json", indice)
    canal = rss([json.loads((arch / f"{k}.json").read_text(encoding="utf-8")) for k in indice])
    (salida / "resumen.xml").write_text(canal, encoding="utf-8")
    tamanos["resumen.xml"] = len(canal.encode())
    evaluacion = pd.read_csv(datos / "evaluacion.csv") if (datos / "evaluacion.csv").exists() else None
    mon = None
    if monitoreo is not None and (monitoreo / "resumen.csv").exists():
        r = pd.read_csv(monitoreo / "resumen.csv")
        mon = r.to_dict(orient="records") if len(r) else []
    meta = _limpiar({
        "generado": dt.date.today().isoformat(), "datos_hasta": f"{hasta:%Y-%m}",
        "corte_sspya": proc.get("ultimo_mes"), "fuentes": FUENTES,
        "portada": {
            "t12": _r(tot["toneladas_12m"]), "var12": _r(tot["variacion_pct"]),
            # solo los meses completos, para que coincida con «enero a <último mes completo>»
            "anio_actual": int(an.index.max()), "t_anio_actual": _r(m.loc[
                (m["dimension"] == "total") & m["completo"] & (m["fecha"].dt.year == int(an.index.max())),
                "toneladas"].sum()),
            "anio_actual_completo": bool(an["completo"].iloc[-1]),
            "promedio_2010_2019": _r(an.loc[2010:2019, "toneladas"].mean()),
            "pico": {"anio": int(pico), "t": _r(completos.loc[pico, "toneladas"])},
            "buques_citc": int(cuotas["matricula"].nunique()),
            "buques_ais": int(cat_b["vesselId"].notna().sum()),
            "horas_pesca_ultimo_anio": _r(esf.loc[esf["fecha"].dt.year == esf["fecha"].dt.year.max() - 1,
                                                  "horas"].sum(), 0) if esf is not None else None,
        },
        "buques": bproc, "grillas": anios_grilla,
        "milla201": {"region": "src/mararg/referencia/milla201.geojson",
                     "descripcion": "Alta mar al este de la ZEE argentina, entre 38,5°S y 47,5°S, hasta 50°O",
                     "ultimo_completo": mm["ultimo_completo"] if mm else None} if mm else None,
        "modelo": {"version": pr.get("version"), "datos_hasta": pr.get("datos_hasta")} if pr else None,
        "evaluacion": evaluacion.round(4).to_dict(orient="records") if evaluacion is not None else None,
        "monitoreo": mon,
        "api": "https://mararg-api-dogx.onrender.com",
        "repositorio": "https://github.com/arielgiamportone/MarArg_Navigating_Data_public",
        "registro_modelos": f"https://huggingface.co/{REPO_MODELOS}",
        "codigos": {"puerto": {n: C.codigo("puerto", n) for n in tp["puerto"]},
                    "serie": {f"{d}|{v}": slug(d, v) for d, v in m[["dimension", "valor"]].drop_duplicates()
                              .itertuples(index=False)}},
    })
    tamanos["meta.json"] = _escribir(salida, "meta.json", meta)
    return tamanos
