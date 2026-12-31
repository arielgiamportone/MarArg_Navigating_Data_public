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
    {"id": "sspya", "nombre": "Desembarques 2014 en adelante, Subsecretaría de Pesca y Acuicultura",
     "url": "https://www.magyp.gob.ar/sitio/areas/pesca_maritima/desembarques/", "licencia": "Datos públicos"},
    {"id": "citc", "nombre": "Cuotas Individuales Transferibles de Captura 2026, Disposición SSPyA 1/2026",
     "url": "https://www.argentina.gob.ar/normativa/nacional/norma-422675/texto", "licencia": "Norma pública"},
    {"id": "gfw", "nombre": "Actividad pesquera aparente (AIS), Global Fishing Watch",
     "url": "https://globalfishingwatch.org", "licencia": "CC BY-NC 4.0"},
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
            "titular": d.get("titular") if tiene_cuota else None,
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
    pr = pronostico(modelo)
    if pr:
        tamanos["pronostico.json"] = _escribir(salida, "pronostico.json", pr)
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
            "anio_actual": int(an.index.max()), "t_anio_actual": _r(an["toneladas"].iloc[-1]),
            "anio_actual_completo": bool(an["completo"].iloc[-1]),
            "promedio_2010_2019": _r(an.loc[2010:2019, "toneladas"].mean()),
            "pico": {"anio": int(pico), "t": _r(completos.loc[pico, "toneladas"])},
            "buques_citc": int(cuotas["matricula"].nunique()),
            "buques_ais": int(cat_b["vesselId"].notna().sum()),
            "horas_pesca_ultimo_anio": _r(esf.loc[esf["fecha"].dt.year == esf["fecha"].dt.year.max() - 1,
                                                  "horas"].sum(), 0) if esf is not None else None,
        },
        "buques": bproc, "grillas": anios_grilla,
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
