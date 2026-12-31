"""Actividad pesquera aparente de la flota argentina, según Global Fishing Watch (API v3).

Qué se baja (``data/raw/gfw``, JSON comprimido):

- ``esfuerzo_buques_<año>.json.gz``: horas de pesca aparente por buque y mes en la Zona Económica Exclusiva
  argentina (región ``public-eez-areas`` 8466), solo buques de bandera argentina.
- ``grilla_<año>.json.gz``: las mismas horas en celdas de 0,1° por tipo de arte, sumadas en el año.
- ``identidad.json.gz``: eslora y arqueo de registro de cada buque, cuando GFW los tiene.
- ``busquedas.json.gz``: para los buques con cuota cuyo nombre no aparece en el esfuerzo (nombres AIS con errores
  de tipeo, cambios de nombre), el MMSI que devuelve el buscador de GFW para ese nombre con bandera argentina.
- ``milla201_*``: la actividad de **todas las banderas** en la franja de alta mar al este de la ZEE («Milla 201»,
  ``referencia/milla201.geojson``): horas por bandera y mes (``milla201_banderas_<año>``), por arte y mes
  (``milla201_artes_<año>``), por buque y año (``milla201_buques_<año>``) y en celdas de 0,1° por bandera
  (``milla201_grilla_<año>``) y por arte (``milla201_grilla_artes_<año>``), estas dos de los dos últimos años.

Las horas son una estimación de GFW a partir de las señales AIS: un buque sin AIS, o que lo apaga, no aparece. Los
datos de GFW se publican con licencia CC BY-NC 4.0 (uso no comercial, citando la fuente).

La clave va en la variable ``GFW_API_KEY`` (secreto de GitHub Actions); nunca en el código.
"""
from __future__ import annotations

import datetime as dt
import gzip
import json
import os
import time
from pathlib import Path

import pandas as pd
import requests

API = "https://gateway.api.globalfishingwatch.org/v3"
ESFUERZO = "public-global-fishing-effort:latest"
IDENTIDAD = "public-global-vessel-identity:latest"
ZEE_ARGENTINA = {"dataset": "public-eez-areas", "id": 8466}
PRIMER_ANIO = 2020
LICENCIA = "Global Fishing Watch, CC BY-NC 4.0 (https://globalfishingwatch.org)"
_CAMPOS_BUQUE = ("vesselId", "shipName", "mmsi", "imo", "callsign", "geartype", "vesselType", "flag",
                 "firstTransmissionDate", "lastTransmissionDate")


def _sesion() -> requests.Session:
    clave = os.environ.get("GFW_API_KEY")
    if not clave:
        raise RuntimeError("Falta GFW_API_KEY (clave de la API de Global Fishing Watch)")
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {clave}", "User-Agent": "mararg"})
    return s


def _pedir(s: requests.Session, metodo: str, ruta: str, **kw) -> dict:
    for intento in range(4):
        r = s.request(metodo, f"{API}{ruta}", timeout=300, **kw)
        if r.status_code in (429, 500, 502, 503, 504) and intento < 3:
            time.sleep(10 * (intento + 1))
            continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError("inalcanzable")


def _reporte(s: requests.Session, anio: int, hasta: dt.date, **params) -> list[dict]:
    fin = min(dt.date(anio + 1, 1, 1), hasta)
    q = {"spatial-resolution": "LOW", "datasets[0]": ESFUERZO, "date-range": f"{anio}-01-01,{fin:%Y-%m-%d}",
         "filters[0]": "flag in ('ARG')", "format": "JSON", **params}
    d = _pedir(s, "POST", "/4wings/report", params=q, json={"region": ZEE_ARGENTINA})
    return next(iter(d["entries"][0].values())) if d["entries"] else []


FRANJA_MILLA201 = Path(__file__).with_name("referencia") / "milla201.geojson"


def _reporte_franja(s: requests.Session, anio: int, hasta: dt.date, **params) -> list[dict]:
    """Como ``_reporte``, pero en la franja de alta mar y sin filtrar la bandera."""
    fin = min(dt.date(anio + 1, 1, 1), hasta)
    q = {"spatial-resolution": "LOW", "datasets[0]": ESFUERZO, "date-range": f"{anio}-01-01,{fin:%Y-%m-%d}",
         "format": "JSON", **params}
    geo = json.loads(FRANJA_MILLA201.read_text())
    d = _pedir(s, "POST", "/4wings/report", params=q, json={"geojson": geo})
    return next(iter(d["entries"][0].values())) if d["entries"] else []


def descargar_milla201(raw: Path, hasta: dt.date | None = None, refrescar_desde: int | None = None) -> None:
    """Horas de pesca aparente de todas las banderas en la franja «Milla 201», desde 2020. Como en ``descargar``,
    los años anteriores a ``refrescar_desde`` (por defecto, el año pasado) no se vuelven a pedir si ya están."""
    hasta = hasta or dt.date.today()
    refrescar_desde = refrescar_desde or hasta.year - 1
    s = _sesion()
    carpeta = raw / "gfw"
    for anio in range(PRIMER_ANIO, hasta.year + 1):
        if anio < refrescar_desde and all((carpeta / f"milla201_{n}_{anio}.json.gz").exists()
                                          for n in ("banderas", "artes", "buques")):
            continue
        filas = _reporte_franja(s, anio, hasta, **{"temporal-resolution": "MONTHLY", "spatial-aggregation": "true",
                                                   "group-by": "FLAG"})
        _guardar(carpeta / f"milla201_banderas_{anio}.json.gz",
                 [{"mes": f["date"], "bandera": f["flag"], "horas": round(f["hours"], 2), "buques": f.get("vesselIDs")}
                  for f in filas])
        filas = _reporte_franja(s, anio, hasta, **{"temporal-resolution": "MONTHLY", "spatial-aggregation": "true",
                                                   "group-by": "GEARTYPE"})
        _guardar(carpeta / f"milla201_artes_{anio}.json.gz",
                 [{"mes": f["date"], "arte": f["geartype"].upper(), "horas": round(f["hours"], 2),
                   "buques": f.get("vesselIDs")} for f in filas])
        filas = _reporte_franja(s, anio, hasta, **{"temporal-resolution": "YEARLY", "spatial-aggregation": "true",
                                                   "group-by": "VESSEL_ID"})
        _guardar(carpeta / f"milla201_buques_{anio}.json.gz",
                 [{k: f.get(k) for k in ("vesselId", "shipName", "mmsi", "imo", "callsign", "geartype", "flag")}
                  | {"horas": round(f["hours"], 2)} for f in filas])
    for anio in (hasta.year - 1, hasta.year):
        ruta = carpeta / f"milla201_grilla_{anio}.json.gz"
        if ruta.exists() and anio < refrescar_desde:
            continue
        celdas = _reporte_franja(s, anio, hasta, **{"temporal-resolution": "YEARLY", "group-by": "FLAG"})
        _guardar(ruta, [{"lat": c["lat"], "lon": c["lon"], "bandera": c["flag"], "horas": round(c["hours"], 2),
                         "buques": c.get("vesselIDs")} for c in celdas])
        ruta = carpeta / f"milla201_grilla_artes_{anio}.json.gz"
        celdas = _reporte_franja(s, anio, hasta, **{"temporal-resolution": "YEARLY", "group-by": "GEARTYPE"})
        _guardar(ruta, [{"lat": c["lat"], "lon": c["lon"], "arte": c["geartype"].upper(), "horas": round(c["hours"], 2),
                         "buques": c.get("vesselIDs")} for c in celdas])
    (carpeta / "milla201_procedencia.json").write_text(json.dumps(
        {"descargado": dt.date.today().isoformat(), "api": API, "region": "referencia/milla201.geojson",
         "licencia": LICENCIA}, ensure_ascii=False, indent=1))


def construir_milla201(raw: Path) -> dict[str, pd.DataFrame]:
    """Tablas de la franja: horas por bandera y mes, por buque y año, y grilla por bandera."""
    carpeta = raw / "gfw"
    ban = [pd.DataFrame(leer(p)) for p in sorted(carpeta.glob("milla201_banderas_*.json.gz"))]
    ban = pd.concat(ban, ignore_index=True) if ban else pd.DataFrame(columns=["mes", "bandera", "horas", "buques"])
    if len(ban):
        ban["fecha"] = pd.to_datetime(ban.pop("mes") + "-01")
        ban = ban.groupby(["fecha", "bandera"], as_index=False).agg(horas=("horas", "sum"), buques=("buques", "sum"))
    filas = []
    for p in sorted(carpeta.glob("milla201_buques_*.json.gz")):
        anio = int(p.name.split("_")[-1].split(".")[0])
        filas += [f | {"anio": anio} for f in leer(p)]
    buq = pd.DataFrame(filas)
    if len(buq):
        buq = buq.rename(columns={"shipName": "nombre", "callsign": "indicativo", "flag": "bandera"})
        buq["arte"] = buq["geartype"].map(arte)
        buq = buq.drop(columns="geartype").groupby(
            ["vesselId", "anio", "nombre", "mmsi", "imo", "indicativo", "bandera", "arte"], dropna=False,
            as_index=False)["horas"].sum()
    art = [pd.DataFrame(leer(p)) for p in sorted(carpeta.glob("milla201_artes_*.json.gz"))]
    art = pd.concat(art, ignore_index=True) if art else pd.DataFrame(columns=["mes", "arte", "horas", "buques"])
    if len(art):
        art["fecha"] = pd.to_datetime(art.pop("mes") + "-01")
        art["arte"] = art["arte"].map(arte)
        art = art.groupby(["fecha", "arte"], as_index=False).agg(horas=("horas", "sum"), buques=("buques", "sum"))
    gra = []
    for p in sorted(carpeta.glob("milla201_grilla_artes_*.json.gz")):
        d = pd.DataFrame(leer(p))
        d.insert(0, "anio", int(p.name.split("_")[-1].split(".")[0]))
        d["arte"] = d["arte"].map(arte)
        gra.append(d)
    gra = pd.concat(gra, ignore_index=True) if gra else pd.DataFrame()
    gri = []
    for p in sorted(carpeta.glob("milla201_grilla_2*.json.gz")):
        d = pd.DataFrame(leer(p))
        d.insert(0, "anio", int(p.name.split("_")[-1].split(".")[0]))
        gri.append(d)
    gri = pd.concat(gri, ignore_index=True) if gri else pd.DataFrame()
    return {"banderas": ban, "artes": art, "buques": buq, "grilla": gri, "grilla_artes": gra}


def _guardar(ruta: Path, datos) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(gzip.compress(json.dumps(datos, ensure_ascii=False, separators=(",", ":")).encode(),
                                   compresslevel=9, mtime=0))


def leer(ruta: Path):
    return json.loads(gzip.decompress(ruta.read_bytes()))


def descargar(raw: Path, hasta: dt.date | None = None, refrescar_desde: int | None = None,
              buscar_nombres: list[str] | None = None) -> None:
    """Baja el esfuerzo por buque y mes desde 2020, la grilla de los dos últimos años y la identidad de registro.
    Los años anteriores a ``refrescar_desde`` (por defecto, el año pasado) no se vuelven a pedir si ya están."""
    hasta = hasta or dt.date.today()
    refrescar_desde = refrescar_desde or hasta.year - 1
    s = _sesion()
    carpeta = raw / "gfw"
    for anio in range(PRIMER_ANIO, hasta.year + 1):
        ruta = carpeta / f"esfuerzo_buques_{anio}.json.gz"
        if ruta.exists() and anio < refrescar_desde:
            continue
        filas = _reporte(s, anio, hasta, **{"temporal-resolution": "MONTHLY", "spatial-aggregation": "true",
                                            "group-by": "VESSEL_ID"})
        _guardar(ruta, [{k: f.get(k) for k in (*_CAMPOS_BUQUE, "date", "hours")} for f in filas])
    for anio in (hasta.year - 1, hasta.year):
        ruta = carpeta / f"grilla_{anio}.json.gz"
        if ruta.exists() and anio < refrescar_desde:
            continue
        celdas = _reporte(s, anio, hasta, **{"temporal-resolution": "YEARLY", "group-by": "GEARTYPE"})
        _guardar(ruta, [{"lat": c["lat"], "lon": c["lon"], "arte": c["geartype"], "horas": round(c["hours"], 2),
                         "buques": c.get("vesselIDs")} for c in celdas])
    ids = sorted({f["vesselId"] for p in carpeta.glob("esfuerzo_buques_*.json.gz") for f in leer(p)})
    _guardar(carpeta / "identidad.json.gz", _identidades(s, ids))
    if buscar_nombres:
        _guardar(carpeta / "busquedas.json.gz", [_buscar(s, n) for n in sorted(set(buscar_nombres))])
    (carpeta / "procedencia.json").write_text(json.dumps(
        {"descargado": dt.date.today().isoformat(), "api": API, "region_zee": ZEE_ARGENTINA, "licencia": LICENCIA},
        ensure_ascii=False, indent=1))


def _buscar(s: requests.Session, nombre: str) -> dict:
    """MMSI de los buques de bandera argentina que GFW conoce con ese nombre (propio o de registro)."""
    from .buques import clave_buque

    d = _pedir(s, "GET", "/vessels/search", params={"query": nombre, "datasets[0]": IDENTIDAD, "limit": 10})
    k = clave_buque(nombre)
    mmsi = set()
    for e in d.get("entries", []):
        nombres = [x.get("shipname") for x in e.get("selfReportedInfo", []) + e.get("registryInfo", [])]
        if any(clave_buque(n or "") == k for n in nombres):
            mmsi |= {x.get("ssvid") for x in e.get("selfReportedInfo", []) if x.get("flag") == "ARG"}
    return {"nombre": nombre, "mmsi": sorted(m for m in mmsi if m)}


def _identidades(s: requests.Session, ids: list[str], lote: int = 50) -> list[dict]:
    salida = []
    for i in range(0, len(ids), lote):
        q = {"datasets[0]": IDENTIDAD, **{f"ids[{j}]": v for j, v in enumerate(ids[i:i + lote])}}
        for e in _pedir(s, "GET", "/vessels", params=q)["entries"]:
            propios = {x.get("id") for x in e.get("selfReportedInfo", [])}
            reg = (e.get("registryInfo") or [{}])[0]
            for vid in propios & set(ids):
                salida.append({"vesselId": vid, "eslora_m": reg.get("lengthM"), "arqueo_gt": reg.get("tonnageGt"),
                               "nombre_registro": reg.get("shipname")})
    return salida


_ARTES = {"TRAWLERS": "Arrastre", "SQUID_JIGGER": "Potera", "SET_LONGLINES": "Palangre", "DRIFTING_LONGLINES":
          "Palangre", "POTS_AND_TRAPS": "Trampas", "FIXED_GEAR": "Artes fijas", "PURSE_SEINES": "Cerco",
          "DREDGE_FISHING": "Rastra", "TROLLERS": "Curricán", "FISHING": "Pesca (sin clasificar)",
          "SET_GILLNETS": "Enmalle", "POLE_AND_LINE": "Caña", "OTHER_PURSE_SEINES": "Cerco",
          "TUNA_PURSE_SEINES": "Cerco"}


def arte(codigo: str | None) -> str:
    return _ARTES.get(str(codigo or "").upper(), str(codigo or "Sin dato").replace("_", " ").capitalize())


def construir(raw: Path) -> dict[str, pd.DataFrame]:
    """Tablas limpias: ``esfuerzo`` (buque × mes), ``buques`` (uno por identificador AIS) y ``grilla``."""
    carpeta = raw / "gfw"
    filas = [f for p in sorted(carpeta.glob("esfuerzo_buques_*.json.gz")) for f in leer(p)]
    if not filas:
        return {}
    e = pd.DataFrame(filas)
    e["fecha"] = pd.to_datetime(e["date"] + "-01")
    esfuerzo = e.groupby(["vesselId", "fecha"], as_index=False)["hours"].sum().rename(columns={"hours": "horas"})
    ultimo = e.sort_values("fecha").groupby("vesselId").last()
    b = pd.DataFrame({
        "vesselId": ultimo.index, "nombre": ultimo["shipName"].fillna("").str.strip().values,
        "mmsi": ultimo["mmsi"].values, "imo": ultimo["imo"].replace("", None).values,
        "indicativo": ultimo["callsign"].replace("", None).values, "arte_codigo": ultimo["geartype"].values,
        "arte": ultimo["geartype"].map(arte).values,
        "primera_transmision": ultimo["firstTransmissionDate"].str[:10].values,
        "ultima_transmision": ultimo["lastTransmissionDate"].str[:10].values})
    anual = esfuerzo.assign(anio=esfuerzo["fecha"].dt.year).pivot_table(
        index="vesselId", columns="anio", values="horas", aggfunc="sum", fill_value=0.0)
    anual.columns = [f"horas_{c}" for c in anual.columns]
    b = b.merge(anual, left_on="vesselId", right_index=True, how="left")
    b["horas_total"] = b[[c for c in b.columns if c.startswith("horas_")]].sum(axis=1)
    ident = carpeta / "identidad.json.gz"
    if ident.exists():
        b = b.merge(pd.DataFrame(leer(ident)).drop_duplicates("vesselId"), on="vesselId", how="left")
        b["nombre"] = b["nombre"].where(b["nombre"] != "", b["nombre_registro"].fillna(""))
    b = b[b["nombre"] != ""].reset_index(drop=True)  # sin nombre no se puede citar ni cruzar
    grillas = []
    for p in sorted(carpeta.glob("grilla_*.json.gz")):
        g = pd.DataFrame(leer(p))
        g.insert(0, "anio", int(p.name.split("_")[1].split(".")[0]))
        grillas.append(g)
    grilla = pd.concat(grillas, ignore_index=True) if grillas else pd.DataFrame()
    if len(grilla):
        grilla["arte"] = grilla["arte"].map(arte)
    return {"esfuerzo": esfuerzo[esfuerzo["vesselId"].isin(b["vesselId"])], "buques": b, "grilla": grilla}
