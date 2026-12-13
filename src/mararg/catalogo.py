"""Catálogo común de especies, puertos y flotas: un código estable por entidad para cruzar MarArg con otros proyectos.

- **Código**: el mismo que usan las series del registro sin la dimensión (``merluza-hubbsi`` en
  ``especie-merluza-hubbsi``). Se deriva del nombre normalizado de MarArg, así que no cambia mientras no cambie el
  nombre.
- **Especies**: nombre científico y código Alfa-3 de la FAO según el listado oficial de la Subsecretaría de Pesca y
  Acuicultura (``referencia/especies_sspya.csv``, ver ``scripts/listado_especies.py``) y el código vigente en la
  lista ASFIS de la FAO, que a veces difiere.
- **Equivalencias** (``referencia/equivalencias.csv``): el identificador de cada entidad en otros proyectos. Cada
  proyecto agrega sus filas aquí; MarArg no mantiene datos de otros proyectos, solo la correspondencia.
"""
from __future__ import annotations

from importlib.resources import files

import pandas as pd

from .normalizar import clave
from .registro import DESDE, _agregado_residual, slug

FUENTE_ESPECIES = ("Listado de especies de la estadística pesquera nacional (SSPyA): "
                   "https://magyp.gob.ar/sitio/areas/pesca_maritima/desembarques/_evolucion/Listado3.pdf; "
                   "códigos vigentes de la lista ASFIS de la FAO")
# Nombre de MarArg → nombre en el listado oficial, cuando se escriben distinto (más allá de tildes y signos).
_ALIAS = {
    "Tiburón pintaroja": "Tiburón pintarroja",
    "Vieira (callos)": "Vieira",
    "Otras especies de peces": "Otros peces",
    "Otras especies de moluscos": "Otros moluscos",
    "Otras especies de crustáceos": "Otros crustáceos",
}


def _referencia(nombre: str) -> pd.DataFrame:
    with files("mararg.referencia").joinpath(nombre).open(encoding="utf-8") as f:
        return pd.read_csv(f, dtype=str, keep_default_na=False)


def codigo(dimension: str, valor: str) -> str:
    return slug(dimension, valor).removeprefix(f"{dimension}-")


def especies(nombres) -> pd.DataFrame:
    """Una fila por especie de MarArg, con su referencia oficial cuando existe."""
    ref = _referencia("especies_sspya.csv")
    ref["k"] = ref["nombre_comun"].map(clave)
    ref = ref.drop_duplicates("k").set_index("k")
    filas = []
    for n in sorted(set(nombres)):
        k = clave(_ALIAS.get(n, n))
        r = ref.loc[k] if k in ref.index else None
        filas.append({
            "codigo": codigo("especie", n), "nombre": n,
            "grupo": r["grupo"] if r is not None else "",
            "nombre_cientifico": r["nombre_cientifico"] if r is not None else "",
            "alfa3_sspya": r["alfa3_sspya"] if r is not None else "",
            "alfa3_asfis": r["alfa3_asfis"] if r is not None else "",
            "nombre_ingles": r["nombre_ingles"] if r is not None else "",
            "agregado": _agregado_residual(n),
            "en_listado_oficial": r is not None,
        })
    return pd.DataFrame(filas, columns=["codigo", "nombre", "grupo", "nombre_cientifico", "alfa3_sspya",
                                        "alfa3_asfis", "nombre_ingles", "agregado", "en_listado_oficial"])


def puertos(tabla: pd.DataFrame) -> pd.DataFrame:
    """``tabla`` es ``data/processed/puertos.csv`` (puerto, provincia, latitud, longitud)."""
    t = tabla.rename(columns={"puerto": "nombre"}).sort_values("nombre")
    t.insert(0, "codigo", t["nombre"].map(lambda n: codigo("puerto", n)))
    return t.reset_index(drop=True)


def flotas(nombres) -> pd.DataFrame:
    return pd.DataFrame([{"codigo": codigo("flota", n), "nombre": n,
                          "comparable_desde": DESDE.get("flota", "")[:7]} for n in sorted(set(nombres))],
                        columns=["codigo", "nombre", "comparable_desde"])


def equivalencias() -> pd.DataFrame:
    return _referencia("equivalencias.csv")


def construir(mensual: pd.DataFrame, tabla_puertos: pd.DataFrame | None = None) -> dict[str, pd.DataFrame]:
    """Catálogo completo a partir de los datos procesados."""
    valores = lambda d: mensual.loc[mensual["dimension"] == d, "valor"].unique()  # noqa: E731
    if tabla_puertos is None:
        tabla_puertos = pd.DataFrame({"puerto": valores("puerto")})
    return {"especies": especies(valores("especie")), "puertos": puertos(tabla_puertos),
            "flotas": flotas(valores("flota")), "equivalencias": equivalencias()}


def equivalencias_rotas(c: dict[str, pd.DataFrame]) -> list[str]:
    """Equivalencias que apuntan a un código que no existe (p. ej. porque cambió un nombre en MarArg). Los tests
    lo comprueban con los datos reales, para que un cambio de nombre no rompa en silencio los cruces de otros
    proyectos."""
    codigos = {"especie": set(c["especies"]["codigo"]), "puerto": set(c["puertos"]["codigo"]),
               "flota": set(c["flotas"]["codigo"])}
    return [f"{r.tipo}:{r.codigo}" for r in c["equivalencias"].itertuples() if r.codigo not in codigos[r.tipo]]
