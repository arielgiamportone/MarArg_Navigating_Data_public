"""Línea de órdenes: ``mararg datos`` descarga y reconstruye los conjuntos de datos."""
from __future__ import annotations

import argparse
from pathlib import Path

from .construir import construir
from .fuentes import descargar_todo


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="mararg")
    sub = p.add_subparsers(dest="orden", required=True)
    d = sub.add_parser("datos", help="descarga las fuentes oficiales y construye data/processed")
    d.add_argument("--raw", type=Path, default=Path("data/raw"))
    d.add_argument("--salida", type=Path, default=Path("data/processed"))
    d.add_argument("--refrescar-desde", type=int, default=None,
                   help="vuelve a bajar las tablas de la SSPyA desde este año (corrigen las cifras recientes)")
    d.add_argument("--sin-descarga", action="store_true", help="usa solo lo que ya está en --raw")
    a = p.parse_args(argv)
    if a.orden == "datos":
        if not a.sin_descarga:
            descargar_todo(a.raw, refrescar_desde=a.refrescar_desde)
        res = construir(a.raw, a.salida)
        m = res["mensual"]
        print(f"Listo: {len(res['historico'])} filas 2010-2019, series mensuales hasta {m['fecha'].max():%Y-%m}.")


if __name__ == "__main__":
    main()
