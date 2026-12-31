"""Catálogo de buques: cuotas individuales (CITC) del régimen federal y actividad AIS de Global Fishing Watch.

Cuotas
------
La Disposición 1/2026 de la Subsecretaría de Pesca y Acuicultura fija, para cada buque, el volumen en toneladas de
su Cuota Individual Transferible de Captura (CITC) de 2026 en merluza común, merluza de cola, merluza negra y
polaca, y el porcentaje de vieira patagónica por unidad de manejo. Los anexos están en ``data/raw/cfp`` (PDF
oficial y su texto, extraído con ``pdftotext -layout``). Cada anexo trae una fila de total que se usa para
comprobar la lectura: si la suma de lo leído no coincide con el total oficial, se lanza un error.

Actividad (Global Fishing Watch)
--------------------------------
Horas de pesca aparente por buque y mes en la Zona Económica Exclusiva argentina, de los buques de bandera
argentina con AIS. Ver :mod:`mararg.gfw`. El cruce con las cuotas se hace por nombre normalizado del buque; los
nombres que no se encuentran quedan sin actividad (no se inventa un emparejamiento).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from . import normalizar as nz

DISPOSICION = {
    "norma": "Disposición SSPyA 1/2026",
    "url": "https://www.argentina.gob.ar/normativa/nacional/norma-422675/texto",
    "anio": 2026,
}
# anexo -> (especie canónica de MarArg, nombre científico, unidad del valor del anexo)
ANEXOS = {
    1: ("Merluza hubbsi", "Merluccius hubbsi", "toneladas"),
    2: ("Merluza de cola", "Macruronus magellanicus", "toneladas"),
    3: ("Merluza negra", "Dissostichus eleginoides", "toneladas"),
    4: ("Polaca", "Micromesistius australis", "toneladas"),
    5: ("Vieira patagónica", "Zygochlamys patagonica", "porcentaje"),
}

_NUM = r"\d{1,3}(?:\.\d{3})*,\d+"
_FILA = re.compile(rf"^\s*(\d{{2,5}})\s+(.+?)\s+({_NUM})\s+({_NUM})\s*(.*)$")
_TOTAL = re.compile(rf"^\s+({_NUM})\s+({_NUM})\s*$")
_RUIDO = re.compile(r"IF-\d{4}|Página \d|República Argentina|Hoja Adicional|Referencia:|Digitally|GESTION|"
                    r"Date:|importado|ELECTRONICA|Director|Dirección|Ministerio|Matr[ií]cula|^\s*Especie|ANEXO|"
                    r"Firmas|Arturo")


def _num(s: str) -> float:
    return float(s.replace(".", "").replace(",", "."))


@dataclass
class Anexo:
    especie: str
    filas: pd.DataFrame
    total_citc: float | None
    total_toneladas: float | None


def leer_anexo_toneladas(texto: str, especie: str) -> Anexo:
    """Anexos I-IV: matrícula, buque, CITC (%), toneladas y titular (que puede seguir en la línea siguiente)."""
    filas: list[dict] = []
    total = (None, None)
    for linea in texto.splitlines():
        if not linea.strip() or _RUIDO.search(linea):
            continue
        m = _FILA.match(linea)
        if m:
            filas.append({"matricula": m.group(1), "buque": _limpio(m.group(2)), "citc_pct": _num(m.group(3)),
                          "toneladas": _num(m.group(4)), "titular": m.group(5).strip()})
            continue
        t = _TOTAL.match(linea)
        if t:
            total = (_num(t.group(1)), _num(t.group(2)))
            continue
        if filas and linea.startswith(" " * 30):  # el titular sigue en la línea siguiente
            filas[-1]["titular"] = (filas[-1]["titular"] + " " + linea.strip()).strip()
    d = pd.DataFrame(filas).assign(especie=especie)
    return Anexo(especie, d, *total)


_VIEIRA_BUQUE = re.compile(r"^\s*(\d{4,5})\s+([A-ZÑ][A-ZÑ0-9 .'-]+?)\s{2,}(?:([A-J])\s+(" + _NUM + r")\s+)?(\S.*)$")
_VIEIRA_UM = re.compile(r"^\s*([A-J])\s+(" + _NUM + r")\s*$")


def leer_anexo_vieira(texto: str) -> Anexo:
    """Anexo V: la CITC de vieira es un porcentaje por unidad de manejo (A-J), igual en todas para cada buque. Las
    unidades van en orden A…J por buque: cada «A» abre el bloque del buque siguiente. Se comprueba que cada bloque
    tenga las diez unidades con el mismo valor."""
    lineas = [x for x in texto.splitlines() if x.strip() and not _RUIDO.search(x)]
    buques, bloques = [], []
    for x in lineas:
        b = _VIEIRA_BUQUE.match(x)
        um = (b.group(3), b.group(4)) if b and b.group(3) else None
        if b:
            buques.append((b.group(1), _limpio(b.group(2)), b.group(5).strip()))
        else:
            u = _VIEIRA_UM.match(x)
            um = (u.group(1), u.group(2)) if u else None
        if um:
            if um[0] == "A":
                bloques.append([])
            bloques[-1].append(_num(um[1]))
    if len(bloques) != len(buques):
        raise ValueError(f"Vieira: {len(buques)} buques y {len(bloques)} bloques de unidades de manejo")
    filas = []
    for (mat, nombre, titular), valores in zip(buques, bloques, strict=True):
        if len(valores) != 10 or len(set(valores)) != 1:
            raise ValueError(f"Vieira: {nombre} tiene {len(valores)} unidades de manejo con {set(valores)}")
        filas.append({"matricula": mat, "buque": nombre, "citc_pct": valores[0], "toneladas": float("nan"),
                      "titular": titular})
    return Anexo("Vieira patagónica", pd.DataFrame(filas).assign(especie="Vieira patagónica"), None, None)


def _limpio(nombre: str) -> str:
    return re.sub(r"\s+", " ", nombre).strip()


def cuotas(carpeta: Path) -> pd.DataFrame:
    """Tabla larga buque × especie con la CITC de 2026, comprobada contra los totales oficiales."""
    partes, observaciones = [], []
    for n, (especie, cientifico, unidad) in ANEXOS.items():
        texto = (carpeta / f"disp-sspya-1-2026-anexo-{n}.txt").read_text(encoding="utf-8")
        a = leer_anexo_vieira(texto) if unidad == "porcentaje" else leer_anexo_toneladas(texto, especie)
        if a.total_toneladas is not None:
            suma_t, suma_c = a.filas["toneladas"].sum(), a.filas["citc_pct"].sum()
            if abs(suma_c - a.total_citc) > 1e-3:  # la lectura de los porcentajes falló: no seguir
                raise ValueError(f"Anexo {n} ({especie}): los porcentajes leídos suman {suma_c:.5f} %, el total "
                                 f"oficial es {a.total_citc} %")
            if abs(suma_t - a.total_toneladas) > 0.5:  # el documento oficial no cierra: se informa, no se corrige
                observaciones.append({
                    "anexo": n, "especie": especie, "suma_filas_t": round(suma_t, 1),
                    "total_declarado_t": a.total_toneladas, "citc_total_pct": a.total_citc,
                    "t_por_punto_filas": round(suma_t / suma_c, 1),
                    "t_por_punto_total": round(a.total_toneladas / a.total_citc, 1),
                    "nota": "Las toneladas por buque no suman el total del propio anexo; los porcentajes sí. Se "
                            "publican las cifras por buque tal como figuran."})
        partes.append(a.filas.assign(nombre_cientifico=cientifico, unidad=unidad, anexo=n))
    d = pd.concat(partes, ignore_index=True)
    d.attrs["observaciones"] = observaciones
    d["clave_buque"] = d["buque"].map(clave_buque)
    d["anio"] = DISPOSICION["anio"]
    # En la columna del titular, algunos anexos ponen el estado del buque («SINIESTRADO-TRANSFERENCIA EN TRAMITE»):
    # no es una empresa. Pasa a ``estado`` y el titular queda vacío.
    estado = d["titular"].str.upper().str.startswith("SINIESTRADO")
    d["estado"] = d["titular"].where(estado, "")
    d["titular"] = d["titular"].where(~estado, None)
    return d[["anio", "especie", "nombre_cientifico", "matricula", "buque", "clave_buque", "titular", "estado",
              "citc_pct", "toneladas", "unidad", "anexo"]]


def clave_buque(nombre: str) -> str:
    """Nombre comparable entre fuentes: sin tildes ni signos, números romanos y arábigos unificados."""
    k = re.sub(r"(\d)\s*[º°]", r"\1", str(nombre))
    k = nz.clave(k).replace("'", "")
    k = re.sub(r"[^a-z0-9 ]+", " ", k)  # el AIS trae «"ANDRES JORGE"» o «**COALSA SEGUNDO**»
    k = re.sub(r"\bn[ºo°]?\s*(?=\d)", "", k)
    romanos = {"i": "1", "ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6", "vii": "7", "viii": "8", "ix": "9",
               "x": "10", "xi": "11", "xii": "12", "xiii": "13", "xiv": "14", "xv": "15", "xvi": "16", "xvii": "17",
               "xviii": "18", "xix": "19", "xx": "20", "xxi": "21", "xxii": "22", "xxiii": "23", "xxiv": "24",
               "xxv": "25", "xxvi": "26", "xxvii": "27", "xxviii": "28", "xxix": "29", "xxx": "30"}
    partes = k.split()
    if partes and partes[-1] in romanos and len(partes) > 1:
        partes[-1] = romanos[partes[-1]]
    return " ".join(partes)


def catalogo(cuotas_: pd.DataFrame, gfw: pd.DataFrame | None = None,
             busquedas: list[dict] | None = None) -> pd.DataFrame:
    """Un buque por fila: matrícula, nombre, titular, cuotas por especie (toneladas o %) y, si hay datos de Global
    Fishing Watch, su identidad AIS y sus horas de pesca."""
    # La matrícula identifica al buque; el nombre puede venir escrito distinto en cada anexo («VENTARRON 1°» y
    # «VENTARRON 1º», «STELLA MARIS I» y «STELLA MARIS I.»): se toma el del anexo de merluza común si está.
    orden = cuotas_.sort_values("anexo")
    base = orden.groupby("matricula", as_index=False).agg(
        buque=("buque", "first"), clave_buque=("clave_buque", "first"), titular=("titular", "first"),
        estado=("estado", "first"),
        especies_citc=("especie", lambda s: sorted(set(s))),
        toneladas_citc=("toneladas", lambda s: float(s.sum(skipna=True))))
    anchas = cuotas_.pivot_table(index="matricula", columns="especie", values="citc_pct", aggfunc="sum")
    anchas.columns = [f"citc_pct_{nz.clave(c).replace(' ', '_')}" for c in anchas.columns]
    base = base.merge(anchas, left_on="matricula", right_index=True, how="left")
    base["fuente"] = "CITC"
    if gfw is None or gfw.empty:
        return base
    g = gfw.copy()
    g["clave_buque"] = g["nombre"].map(clave_buque)
    # Un nombre puede repetirse en GFW (un mismo casco con dos identificadores AIS): se queda el de más horas.
    g = g.sort_values("horas_total", ascending=False).drop_duplicates("clave_buque")
    # El AIS admite 20 caracteres: «CENTURION DEL ATLANTICO» llega como «CENTURION DEL ATLANT». Si el nombre
    # completo no aparece, se prueba con el corte, siempre que el corte no sea ambiguo.
    corte = {_corte20(n): k for n, k in zip(g["nombre"], g["clave_buque"], strict=True)}
    ambiguos = {c for c in corte if (g["nombre"].map(_corte20) == c).sum() > 1}
    base["clave_gfw"] = [k if k in set(g["clave_buque"]) else corte.get(_corte20(n)) if _corte20(n) not in ambiguos
                         else None for n, k in zip(base["buque"], base["clave_buque"], strict=True)]
    # Último recurso: el MMSI que el buscador de GFW asocia al nombre (AIS con errores como «PUE0NTE MAYOR»).
    por_mmsi = dict(zip(g["mmsi"].astype(str), g["clave_buque"], strict=True))
    for b in busquedas or []:
        candidatos = {por_mmsi[m] for m in b["mmsi"] if m in por_mmsi}
        fila = base["clave_buque"] == clave_buque(b["nombre"])
        if len(candidatos) == 1 and base.loc[fila, "clave_gfw"].isna().all():
            base.loc[fila, "clave_gfw"] = candidatos.pop()
    # Dos matrículas no pueden quedarse con la misma identidad AIS: ante la duda, ninguna.
    base.loc[base["clave_gfw"].duplicated(keep=False) & base["clave_gfw"].notna(), "clave_gfw"] = None
    con = base.merge(g.rename(columns={"clave_buque": "clave_gfw"}), on="clave_gfw", how="left",
                     suffixes=("", "_gfw"))
    sin_cuota = g[~g["clave_buque"].isin(set(base["clave_gfw"].dropna()))].assign(fuente="GFW")
    return pd.concat([con.drop(columns="clave_gfw"), sin_cuota], ignore_index=True)


def _corte20(nombre: str) -> str:
    return clave_buque(re.sub(r"\s+", " ", str(nombre).strip().upper())[:20])


def construir(raw: Path, salida: Path) -> dict[str, pd.DataFrame]:
    """Escribe en ``salida``: ``cuotas_citc.parquet`` (buque × especie), ``buques.parquet`` (catálogo),
    ``gfw_esfuerzo.parquet`` (buque × mes), ``gfw_grilla.parquet`` (celdas de 0,1° por arte y año),
    ``milla201_*.parquet`` (todas las banderas en la franja de alta mar: bandera × mes, buque × año y grilla) y
    ``buques_procedencia.json`` (fuentes, licencias y observaciones sobre los documentos oficiales)."""
    import json

    from . import gfw

    c = cuotas(raw / "cfp")
    g = gfw.construir(raw)
    busq = raw / "gfw" / "busquedas.json.gz"
    cat = catalogo(c, g.get("buques"), gfw.leer(busq) if busq.exists() else None)
    salida.mkdir(parents=True, exist_ok=True)
    c.to_parquet(salida / "cuotas_citc.parquet", index=False)
    cat.to_parquet(salida / "buques.parquet", index=False)
    if g:
        g["esfuerzo"].to_parquet(salida / "gfw_esfuerzo.parquet", index=False)
        g["grilla"].to_parquet(salida / "gfw_grilla.parquet", index=False)
    m201 = gfw.construir_milla201(raw)
    for nombre, d in m201.items():
        if len(d):
            d.to_parquet(salida / f"milla201_{nombre}.parquet", index=False)
    proc_gfw = raw / "gfw" / "procedencia.json"
    (salida / "buques_procedencia.json").write_text(json.dumps({
        "cuotas": {**DISPOSICION, "anexos": {n: v[0] for n, v in ANEXOS.items()},
                   "observaciones": c.attrs.get("observaciones", [])},
        "gfw": json.loads(proc_gfw.read_text()) if proc_gfw.exists() else None,
        "cruce": "por nombre del buque normalizado (y el corte de 20 caracteres del AIS); si no, por el MMSI que "
                 "el buscador de GFW asocia al nombre con bandera argentina. Una identidad AIS no se asigna a dos "
                 "matrículas.",
    }, ensure_ascii=False, indent=1, default=float))
    return {"cuotas": c, "buques": cat, "gfw_buques": g.get("buques"), "esfuerzo": g.get("esfuerzo"),
            "grilla": g.get("grilla"), "milla201": m201}
