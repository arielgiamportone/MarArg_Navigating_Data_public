"""Registro de modelos: entrena una serie por puerto, especie y flota, guarda el elegido y su ficha.

Para cada serie se evalúan los tres modelos con origen móvil, se elige el de menor MASE (el ingenuo estacional
entra en la competencia: si nada lo mejora, se publica él) y se ajusta con todos los datos. El resultado es una
carpeta lista para subir a un repositorio de modelos de Hugging Face:

    modelos/<slug>.joblib   modelo ajustado (pronostico.Ajuste)
    catalogo.json           una entrada por serie: modelo elegido y MASE de los tres
    pronosticos.csv         pronóstico a 12 meses de todas las series (lo que se «emite» este mes)
    version.json            corte de los datos, fecha de entrenamiento, commit y versiones de las librerías
    README.md               ficha del modelo (model card)
"""
from __future__ import annotations

import json
import re
import subprocess
import unicodedata
from datetime import UTC, datetime
from importlib.metadata import version as _v
from pathlib import Path

import joblib
import pandas as pd

from . import indicadores as I
from . import pronostico as P

LIBRERIAS = ("numpy", "pandas", "scipy", "statsmodels", "joblib")
# Todas las series por puerto, especie y flota salen de la SSPyA; no hace falta recortar ninguna por comparabilidad.
DESDE: dict[str, str] = {}
# Los modelos se siguen entrenando y evaluando con los mismos años que antes de sumar 2008-2013 (informe de la SSPyA):
# alargar las series cambia la selección y el error medido, y se evalúa aparte antes de adoptarlo.
ENTRENAR_DESDE = {"total": "2010-01-01", "puerto": "2014-01-01", "especie": "2014-01-01", "flota": "2014-01-01"}


def _agregado_residual(valor: str) -> bool:
    """«Rayas nep», «Otras especies de peces»…: su contenido cambia cuando una fuente desagrega especies."""
    return valor.endswith(" nep") or valor.startswith("Otras")


def slug(dimension: str, valor: str) -> str:
    s = unicodedata.normalize("NFKD", f"{dimension}-{valor}").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def serie_modelable(mensual: pd.DataFrame, dimension: str, valor: str) -> pd.Series:
    """La serie con la que se entrena y se evalúa."""
    y = P.serie(mensual, dimension, valor)
    corte = max(DESDE.get(dimension, ""), ENTRENAR_DESDE.get(dimension, "")) or None
    if corte:
        imp = y.attrs.get("imputados", [])
        y = y[corte:].copy()
        y.attrs["imputados"] = [t for t in imp if t >= pd.Timestamp(corte)]
    return y


def series_a_entrenar(mensual: pd.DataFrame, n: int = 8) -> list[tuple[str, str]]:
    """El total, los ``n`` primeros puertos y especies de los últimos 12 meses y todas las flotas."""
    s = [("total", "Total")]
    for dim in ("puerto", "especie"):
        s += [(dim, v) for v in I.ultimos_12(mensual, dim).index if not _agregado_residual(v)][:n]
    s += [("flota", v) for v in sorted(I.ultimos_12(mensual, "flota").index)]  # sin «Otros», que solo está en 2012-2013
    return s


def _commit() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return None


def versiones() -> dict[str, str]:
    return {lib: _v(lib) for lib in LIBRERIAS}


def entrenar(mensual: pd.DataFrame, salida: Path, n: int = 8, origenes: int = 36, h: int = 12,
             series: list[tuple[str, str]] | None = None, log=print,
             tabla_puertos: pd.DataFrame | None = None) -> dict:
    salida = Path(salida)
    _guardar_catalogo_comun(mensual, tabla_puertos, salida)
    (salida / "modelos").mkdir(parents=True, exist_ok=True)
    catalogo, pron = [], []
    for dim, valor in series or series_a_entrenar(mensual, n):
        y = serie_modelable(mensual, dim, valor)
        evaluacion = P.evaluar(y, origenes=origenes, h=h)
        ev = evaluacion.resumen
        mase = ev["MASE"].dropna()
        elegido = str(mase.idxmin()) if len(mase) else "ingenuo_estacional"
        cal = P.calibrar_intervalo(y, elegido, evaluacion.detalle, h=h, prueba=origenes, calentamiento=origenes)
        ajuste = P.ajustar(y, elegido)
        ajuste.calibracion = cal.cuantiles
        s = slug(dim, valor)
        joblib.dump(ajuste, salida / "modelos" / f"{s}.joblib", compress=3)
        f = ajuste.predecir(h).rename_axis("fecha").reset_index()
        f.insert(0, "modelo", elegido)
        f.insert(0, "valor", valor)
        f.insert(0, "dimension", dim)
        f.insert(0, "serie", s)
        pron.append(f)
        catalogo.append({
            "serie": s, "dimension": dim, "valor": valor, "modelo": elegido,
            "nombre_modelo": P.NOMBRES[elegido], "desde": str(y.index[0].date()), "hasta": str(y.index[-1].date()),
            "meses": len(y), "origenes_evaluados": int(ev["n"].max() // h) if ev["n"].notna().any() else 0,
            "imputados": [str(t.date()) for t in y.attrs.get("imputados", [])],
            "mase": {k: (None if pd.isna(v) else round(float(v), 4)) for k, v in ev["MASE"].items()},
            "cobertura80": {k: (None if pd.isna(v) else round(float(v), 4)) for k, v in ev["cobertura80"].items()},
            "mejora_al_ingenuo": bool(elegido != "ingenuo_estacional"),
            "intervalo": "calibrado" if cal.usar else "modelo",
            "evaluacion_intervalo": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in cal.resumen.items()},
        })
        log(f"{s}: {elegido} (MASE {mase.min():.2f}, intervalo {'calibrado' if cal.usar else 'del modelo'})"
            if len(mase) else f"{s}: sin evaluación")
    pronosticos = pd.concat(pron, ignore_index=True)
    pronosticos.to_csv(salida / "pronosticos.csv", index=False)
    corte = max(pd.Timestamp(c["hasta"]) for c in catalogo)
    version = {
        "version": corte.strftime("%Y.%m"),
        "datos_hasta": str(corte.date()),
        "entrenado": datetime.now(UTC).isoformat(timespec="seconds"),
        "commit": _commit(),
        "horizonte": h, "origenes_evaluacion": origenes,
        "librerias": versiones(),
    }
    (salida / "catalogo.json").write_text(json.dumps(catalogo, ensure_ascii=False, indent=1), encoding="utf-8")
    (salida / "version.json").write_text(json.dumps(version, ensure_ascii=False, indent=1), encoding="utf-8")
    (salida / "README.md").write_text(ficha(catalogo, version), encoding="utf-8")
    return version


COMUN = "catalogo_comun"


def _guardar_catalogo_comun(mensual: pd.DataFrame, tabla_puertos: pd.DataFrame | None, salida: Path) -> None:
    """Catálogo común de códigos (ver ``catalogo.py``), publicado junto a los modelos."""
    from .catalogo import construir
    d = Path(salida) / COMUN
    d.mkdir(parents=True, exist_ok=True)
    for nombre, tabla in construir(mensual, tabla_puertos).items():
        tabla.to_csv(d / f"{nombre}.csv", index=False)


def cargar_catalogo_comun(directorio: Path) -> dict[str, list[dict]]:
    """Las tablas del catálogo común como listas de dicts; vacío si la versión del registro no lo trae."""
    d = Path(directorio) / COMUN
    if not d.exists():
        return {}
    return {f.stem: pd.read_csv(f, dtype=str, keep_default_na=False).to_dict("records")
            for f in sorted(d.glob("*.csv"))}


def ficha(catalogo: list[dict], version: dict) -> str:
    """Model card en formato de Hugging Face (front matter YAML + Markdown)."""
    filas = "\n".join(
        f"| {c['dimension']} | {c['valor']} | {c['modelo']} | "
        + " | ".join("—" if c["mase"].get(m) is None else f"{c['mase'][m]:.2f}" for m in P.MODELOS) + " |"
        for c in catalogo)
    gana = sum(c["mejora_al_ingenuo"] for c in catalogo)

    def _cob(c):
        e = c.get("evaluacion_intervalo", {})
        v = e.get("cobertura80_calibrado" if c.get("intervalo") == "calibrado" else "cobertura80_modelo")
        return "—" if v is None else f"{v:.0%}"

    filas_int = "\n".join(f"| {c['dimension']} | {c['valor']} | {c.get('intervalo', 'modelo')} | {_cob(c)} | "
                           f"{c.get('evaluacion_intervalo', {}).get('n', 0)} |" for c in catalogo)
    calibradas = sum(c.get("intervalo") == "calibrado" for c in catalogo)
    return f"""---
license: mit
language: [es, en]
library_name: statsmodels
pipeline_tag: time-series-forecasting
tags: [time-series, forecasting, fisheries, argentina, ets, sarima, open-data]
---

# MarArg · pronóstico de desembarques pesqueros

Modelos de pronóstico mensual de los desembarques de la pesca marítima argentina, por puerto, especie y tipo de
flota. Se reentrenan cada mes en GitHub Actions con los datos oficiales y los sirve una API FastAPI en Render
(https://mararg-api-dogx.onrender.com/docs), que carga cada versión nueva de este registro.

- **Código:** https://github.com/arielgiamportone/MarArg_Navigating_Data_public
- **Web:** https://arielgiamportone.github.io/MarArg_Navigating_Data_public/
- **Versión:** {version['version']} · datos hasta {version['datos_hasta']} · entrenado {version['entrenado']}
- **Commit:** `{version['commit']}`

## Datos

Desembarques en toneladas de la Subsecretaría de Pesca y Acuicultura desde 2014 (puertos, especies y flotas) y, para
el total 2010-2013, del Ministerio de Agricultura, Ganadería y Pesca (datos.gob.ar, CC BY 4.0). El desglose del
archivo del Ministerio 2010-2019 no se usa: sus totales anuales son correctos, pero las toneladas están cruzadas
entre filas.

## Cómo se elige el modelo

Para cada serie se comparan tres modelos con origen móvil ({version['origenes_evaluacion']} orígenes, horizonte de
{version['horizonte']} meses; puertos, especies y flotas con datos desde 2014, el total desde 2010): ingenuo
estacional, ETS amortiguado sobre log y SARIMA(1,0,1)(0,1,1)₁₂ sobre log.
La métrica es el MASE: por debajo de 1 mejora a «repetir el mismo mes del año anterior». Se publica el de menor
MASE, **aunque sea el ingenuo**: en {len(catalogo) - gana} de {len(catalogo)} series ningún modelo lo mejora.

| Dimensión | Serie | Elegido | MASE ingenuo | MASE ETS | MASE SARIMA |
|---|---|---|---|---|---|
{filas}

## Intervalo del 80 %

Cada serie publica el intervalo propio de su modelo o uno calibrado con los errores observados (cuantiles 10 y 90 %
del error en escala logarítmica, por horizonte). Se elige el de menor *interval score* (ancho más penalización por
quedar fuera) en los últimos {version['origenes_evaluacion']} orígenes, calculado sin mirar el futuro: en cada
origen solo cuentan los errores de meses ya observados. Usan el calibrado {calibradas} de {len(catalogo)} series.
La cobertura es la medida en esa evaluación; lo esperable es cerca del 80 %. Con menos de 120 pronósticos evaluados
(las flotas) se mantiene el intervalo del modelo y la cobertura es solo orientativa.

| Dimensión | Serie | Intervalo | Cobertura medida | Pronósticos evaluados |
|---|---|---|---|---|
{filas_int}

## Límites

- Son series con choques de cuota, vedas y conflictos laborales que ningún modelo univariado anticipa: ningún
  intervalo cubre bien un cambio de régimen (en algunas series la cobertura medida queda lejos del 80 %).
- Los pronósticos emitidos se guardan cada mes en el repositorio de código y se comparan con lo observado
  (`data/monitoreo/`).

## Catálogo común de códigos

La carpeta `catalogo_comun/` trae un código estable para cada especie, puerto y flota (el mismo que usan las series,
p. ej. `merluza-hubbsi`), con el nombre científico y el código Alfa-3 de la FAO según el listado oficial de la
SSPyA y el código vigente en la lista ASFIS. `equivalencias.csv` traduce esos códigos a los de otros proyectos.
También se sirve en la API: `/catalog`.

## Uso

```python
from huggingface_hub import snapshot_download
import joblib
d = snapshot_download("ArielGiamportone/mararg-forecast")
m = joblib.load(f"{{d}}/modelos/puerto-mar-del-plata.joblib")
m.predecir(12)
```

Los archivos `.joblib` son objetos de Python serializados: cárgalos solo desde este repositorio y con las versiones
de `version.json` ({', '.join(f'{k} {v}' for k, v in version['librerias'].items())}).
"""


def cargar(directorio: Path) -> tuple[dict, list[dict], dict]:
    """Devuelve (version, catalogo, modelos por slug). Falla si las librerías no coinciden con las de
    entrenamiento: un modelo de statsmodels serializado no es portable entre versiones."""
    d = Path(directorio)
    version = json.loads((d / "version.json").read_text(encoding="utf-8"))
    catalogo = json.loads((d / "catalogo.json").read_text(encoding="utf-8"))
    actuales = versiones()
    distintas = {k: (v, actuales.get(k)) for k, v in version["librerias"].items() if actuales.get(k) != v}
    if distintas:
        raise RuntimeError(f"Versiones distintas de las de entrenamiento: {distintas}")
    modelos = {c["serie"]: joblib.load(d / "modelos" / f"{c['serie']}.joblib") for c in catalogo}
    return version, catalogo, modelos
