"""API de pronóstico de MarArg (FastAPI). Corre en un Space Docker de Hugging Face.

Al arrancar baja la última versión del registro de modelos (``MARARG_MODEL_REPO``) o lee una carpeta local
(``MARARG_MODEL_DIR``) y sirve los pronósticos. Documentación interactiva en /docs.
"""
from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from mararg.registro import cargar

REPO = os.environ.get("MARARG_MODEL_REPO", "ArielGiamportone/mararg-forecast")
ESTADO: dict = {}


def _directorio() -> Path:
    if local := os.environ.get("MARARG_MODEL_DIR"):
        return Path(local)
    from huggingface_hub import snapshot_download
    return Path(snapshot_download(REPO, revision=os.environ.get("MARARG_MODEL_REVISION", "main")))


def cargar_modelos() -> None:
    d = _directorio()
    version, catalogo, modelos = cargar(d)
    ESTADO.update(dir=d, version=version, catalogo={c["serie"]: c for c in catalogo}, modelos=modelos)


@asynccontextmanager
async def ciclo(app: FastAPI):
    cargar_modelos()
    yield


app = FastAPI(title="MarArg · API de pronóstico",
              description="Pronóstico mensual de desembarques de la pesca marítima argentina por puerto, especie "
                          "y flota. Modelos reentrenados cada mes; código en "
                          "https://github.com/arielgiamportone/MarArg_Navigating_Data_public",
              version="1.0.0", lifespan=ciclo)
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
            "endpoints": ["/health", "/series", "/forecast", "/model-card", "/docs"]}


@app.get("/health")
def salud():
    v = ESTADO["version"]
    return {"status": "ok", "version": v["version"], "datos_hasta": v["datos_hasta"], "entrenado": v["entrenado"],
            "commit": v["commit"]}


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
            "nombre_modelo": c["nombre_modelo"], "mase": c["mase"], "version": ESTADO["version"]["version"],
            "datos_hasta": ESTADO["version"]["datos_hasta"], "unidad": "toneladas",
            "pronostico": [{"fecha": f"{i:%Y-%m-%d}", "pronostico": round(float(r.pronostico), 1),
                            "inf80": round(float(r.inf80), 1), "sup80": round(float(r.sup80), 1)}
                           for i, r in f.iterrows()]}


@app.get("/model-card")
def ficha():
    return {"version": ESTADO["version"], "catalogo": list(ESTADO["catalogo"].values())}
