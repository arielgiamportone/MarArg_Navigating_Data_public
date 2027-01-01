"""Descarga de las fuentes oficiales, con caché local y registro de procedencia."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

import requests

from .sspya import CRUCES

DATASET_MAGYP = "https://datos.gob.ar/dataset/agroindustria-pesca---desembarques-capturas-maritimas"
_BASE_MAGYP = "https://datos.magyp.gob.ar/dataset/e2f12522-4dea-495e-877a-b6d2737ae6bf/resource"
HISTORICO = {
    "captura-puerto-flota-2010-2018.csv": f"{_BASE_MAGYP}/1996a5ec-7075-4062-9a79-05868fc2a2e2/download/"
    "captura-puerto-flota-2010-2018.csv",
    "captura-puerto-flota-2019.csv": f"{_BASE_MAGYP}/77a15b4a-71e1-4b81-9732-ae0b6863c8cc/download/"
    "captura-puerto-flota-2019.csv",
}
# 1989-1999: 27 MB en CSV; se guarda comprimido (el hash es el del CSV original, el que publica el MAGyP).
HISTORICO_8999 = ("pesca-captura-1989-1999.csv.gz", f"{_BASE_MAGYP}/57ba6d88-3a19-4291-9d6b-272eea1eed0a/download/"
                  "pesca-captura-1989-1999.csv")
SSPYA = "https://www.magyp.gob.ar/sitio/areas/pesca_maritima/desembarques/lectura.php?imp=1&tabla={cruce}_{anio}"
PRIMER_ANIO_SSPYA = 2014
_CABECERAS = {"User-Agent": "mararg (https://github.com/arielgiamportone/MarArg_Navigating_Data_public)"}


def _descargar(url: str, destino: Path, refrescar: bool) -> dict:
    if destino.exists() and not refrescar:
        contenido = destino.read_bytes()
    else:
        r = requests.get(url, headers=_CABECERAS, timeout=120)
        r.raise_for_status()
        contenido = r.content
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(contenido)
    return {"archivo": destino.name, "url": url, "sha256": hashlib.sha256(contenido).hexdigest(),
            "bytes": len(contenido)}


def _descargar_gz(url: str, destino: Path) -> dict:
    import gzip

    if destino.exists():
        contenido = gzip.decompress(destino.read_bytes())
    else:
        r = requests.get(url, headers=_CABECERAS, timeout=300)
        r.raise_for_status()
        contenido = r.content
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(gzip.compress(contenido, compresslevel=9, mtime=0))
    return {"archivo": destino.name, "url": url, "sha256": hashlib.sha256(contenido).hexdigest(),
            "bytes": len(contenido), "nota": "guardado con gzip; sha256 y bytes del CSV sin comprimir"}


def descargar_todo(raw: Path, hasta: int | None = None, refrescar_desde: int | None = None) -> list[dict]:
    """Descarga el histórico del MAGyP y las tablas de la SSPyA desde 2014 hasta ``hasta`` (por defecto, el año
    actual). Las tablas de ``refrescar_desde`` en adelante se vuelven a bajar aunque estén en caché, porque la
    SSPyA corrige las cifras recientes."""
    hasta = hasta or dt.date.today().year
    registro = [_descargar(url, raw / nombre, refrescar=False) for nombre, url in HISTORICO.items()]
    registro.append(_descargar_gz(HISTORICO_8999[1], raw / HISTORICO_8999[0]))
    for anio in range(PRIMER_ANIO_SSPYA, hasta + 1):
        refrescar = refrescar_desde is not None and anio >= refrescar_desde
        for cruce in CRUCES:
            try:
                registro.append(_descargar(SSPYA.format(cruce=cruce, anio=anio), raw / f"{cruce}_{anio}.html",
                                           refrescar))
            except requests.HTTPError as e:
                # A principios de año la SSPyA todavía no publica las tablas del año nuevo (responde 404): se
                # sigue con lo que hay. Un 404 de un año ya cerrado sí es un error.
                if anio == hasta and e.response is not None and e.response.status_code == 404:
                    registro.append({"archivo": f"{cruce}_{anio}.html", "url": SSPYA.format(cruce=cruce, anio=anio),
                                     "sin_publicar": True})
                    continue
                raise
    (raw / "procedencia.json").write_text(json.dumps(
        {"descargado": dt.date.today().isoformat(), "dataset": DATASET_MAGYP, "archivos": registro},
        ensure_ascii=False, indent=1))
    return registro
