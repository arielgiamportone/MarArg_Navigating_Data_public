"""API de pronóstico de MarArg (FastAPI). Corre en Docker en Render (render.yaml).

Al arrancar baja la última versión del registro de modelos de Hugging Face (``MARARG_MODEL_REPO``) o lee una
carpeta local (``MARARG_MODEL_DIR``) y sirve los pronósticos. Como mucho una vez por hora comprueba si el registro
tiene una versión nueva y, si la hay, la carga sin reiniciar. Documentación interactiva en /docs.
"""
from __future__ import annotations

import os
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from mararg.registro import cargar, cargar_catalogo_comun

REPO = os.environ.get("MARARG_MODEL_REPO", "ArielGiamportone/mararg-forecast")
REVISION = os.environ.get("MARARG_MODEL_REVISION", "main")
LOCAL = os.environ.get("MARARG_MODEL_DIR")
CADA = int(os.environ.get("MARARG_REFRESCO_S", "3600"))
ESTADO: dict = {"revision": None, "comprobado": 0.0}
_cerrojo = threading.Lock()


def cargar_modelos() -> None:
    if LOCAL:
        d, rev = Path(LOCAL), "local"
    else:
        from huggingface_hub import HfApi, snapshot_download
        rev = HfApi().model_info(REPO, revision=REVISION).sha
        d = Path(snapshot_download(REPO, revision=rev))
    version, catalogo, modelos = cargar(d)
    ESTADO.update(version=version, catalogo={c["serie"]: c for c in catalogo}, modelos=modelos, revision=rev,
                  comun=cargar_catalogo_comun(d), comprobado=time.time())


def _comprobar_registro() -> None:
    """Carga la versión nueva del registro si la hay. Un fallo deja servir la versión actual."""
    if not _cerrojo.acquire(blocking=False):
        return
    try:
        from huggingface_hub import HfApi
        ESTADO["comprobado"] = time.time()
        if HfApi().model_info(REPO, revision=REVISION).sha != ESTADO["revision"]:
            cargar_modelos()
    except Exception:
        pass
    finally:
        _cerrojo.release()


def quizas_actualizar() -> None:
    if not LOCAL and time.time() - ESTADO["comprobado"] > CADA:
        threading.Thread(target=_comprobar_registro, daemon=True).start()


@asynccontextmanager
async def ciclo(app: FastAPI):
    cargar_modelos()
    yield


app = FastAPI(title="MarArg · API de pronóstico",
              description="Pronóstico mensual de desembarques de la pesca marítima argentina por puerto, especie "
                          "y flota. Modelos reentrenados cada mes; código en "
                          "https://github.com/arielgiamportone/MarArg_Navigating_Data_public",
              version="1.2.0", lifespan=ciclo, dependencies=[Depends(quizas_actualizar)])
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"])


def _buscar(serie: str | None, dimension: str | None, valor: str | None) -> dict:
    cat = ESTADO["catalogo"]
    if serie:
        if serie in cat:
            return cat[serie]
    elif dimension and valor:
        for c in cat.values():
            if c["dimension"] == dimension and c["valor"].casefold() == valor.casefold():
                return c
    else:
        raise HTTPException(422, "Indica 'serie' o bien 'dimension' y 'valor'")
    raise HTTPException(404, "Serie no modelada; la lista está en /series")


@app.get("/")
def inicio():
    v = ESTADO["version"]
    return {"servicio": "MarArg · API de pronóstico", "modelo": REPO, "version": v["version"],
            "datos_hasta": v["datos_hasta"], "series": len(ESTADO["catalogo"]),
            "endpoints": ["/health", "/series", "/forecast", "/catalog", "/model-card", "/docs"]}


@app.get("/health")
def salud():
    v = ESTADO["version"]
    return {"status": "ok", "version": v["version"], "datos_hasta": v["datos_hasta"], "entrenado": v["entrenado"],
            "commit": v["commit"], "registro": REPO, "revision_registro": ESTADO["revision"]}


@app.get("/series")
def series(dimension: str | None = None):
    return [{k: c[k] for k in ("serie", "dimension", "valor", "modelo", "mase", "mejora_al_ingenuo")}
            for c in ESTADO["catalogo"].values() if dimension in (None, c["dimension"])]


@app.get("/forecast")
def pronostico(serie: str | None = None, dimension: str | None = None, valor: str | None = None,
               h: Annotated[int, Query(ge=1, le=24)] = 12):
    c = _buscar(serie, dimension, valor)
    f = ESTADO["modelos"][c["serie"]].predecir(h)
    return {"serie": c["serie"], "dimension": c["dimension"], "valor": c["valor"], "modelo": c["modelo"],
            "nombre_modelo": c["nombre_modelo"], "mase": c["mase"], "intervalo": c.get("intervalo", "modelo"),
            "evaluacion_intervalo": c.get("evaluacion_intervalo"), "version": ESTADO["version"]["version"],
            "datos_hasta": ESTADO["version"]["datos_hasta"], "unidad": "toneladas",
            "pronostico": [{"fecha": f"{i:%Y-%m-%d}", "pronostico": round(float(r.pronostico), 1),
                            "inf80": round(float(r.inf80), 1), "sup80": round(float(r.sup80), 1)}
                           for i, r in f.iterrows()]}


@app.get("/model-card")
def ficha():
    return {"version": ESTADO["version"], "catalogo": list(ESTADO["catalogo"].values())}


TABLAS = ("especies", "puertos", "flotas", "equivalencias")


@app.get("/catalog")
def catalogo_comun(tabla: Annotated[str | None, Query(pattern="^(especies|puertos|flotas|equivalencias)$")] = None):
    """Catálogo común de códigos: especies (nombre científico, Alfa-3 FAO), puertos, flotas y equivalencias con
    otros proyectos."""
    comun = ESTADO.get("comun") or {}
    if not comun:
        raise HTTPException(404, "Esta versión del registro aún no publica el catálogo común")
    return comun[tabla] if tabla else {t: comun.get(t, []) for t in TABLAS}
