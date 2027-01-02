"""Línea de órdenes.

    mararg datos       descarga y reconstruye los conjuntos de datos
    mararg entrenar    entrena y empaqueta los modelos para el registro (Hugging Face Hub)
    mararg monitoreo   guarda la emisión del mes y la compara con lo ya observado
    mararg buques      catálogo de buques: cuotas (CITC) y actividad AIS de Global Fishing Watch
    mararg comex       exportaciones pesqueras del INDEC por mes, producto y destino
    mararg web         exporta los datos a JSON para la web estática (web/datos)
"""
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
    e = sub.add_parser("entrenar", help="entrena los modelos y deja la carpeta lista para el registro")
    e.add_argument("--datos", type=Path, default=Path("data/processed"))
    e.add_argument("--salida", type=Path, default=Path("build/modelo"))
    e.add_argument("--n", type=int, default=8, help="puertos y especies principales a modelar")
    mo = sub.add_parser("monitoreo", help="registra la emisión del mes y compara con lo observado")
    mo.add_argument("--datos", type=Path, default=Path("data/processed"))
    mo.add_argument("--modelo", type=Path, default=Path("build/modelo"))
    mo.add_argument("--carpeta", type=Path, default=Path("data/monitoreo"))
    b = sub.add_parser("buques", help="catálogo de buques (cuotas del régimen federal + Global Fishing Watch)")
    b.add_argument("--raw", type=Path, default=Path("data/raw"))
    b.add_argument("--salida", type=Path, default=Path("data/processed"))
    b.add_argument("--sin-descarga", action="store_true",
                   help="no consulta Global Fishing Watch; usa lo que ya está en --raw/gfw")
    x = sub.add_parser("comex", help="exportaciones pesqueras del INDEC (por mes, producto y destino)")
    x.add_argument("--raw", type=Path, default=Path("data/raw"))
    x.add_argument("--salida", type=Path, default=Path("data/processed"))
    x.add_argument("--refrescar-desde", type=int, default=None,
                   help="vuelve a bajar los años desde este (el INDEC corrige los meses recientes)")
    x.add_argument("--sin-descarga", action="store_true", help="usa solo lo que ya está en --raw/indec")
    w = sub.add_parser("web", help="exporta los datos a JSON para la web estática")
    w.add_argument("--datos", type=Path, default=Path("data/processed"))
    w.add_argument("--salida", type=Path, default=Path("web/datos"))
    w.add_argument("--modelo", type=Path, default=Path("build/modelo"),
                   help="carpeta de «mararg entrenar»; si no existe, el pronóstico se baja del registro")
    w.add_argument("--monitoreo", type=Path, default=Path("data/monitoreo"))
    a = p.parse_args(argv)
    if a.orden == "web":
        from .web import exportar
        t = exportar(a.datos, a.salida, a.modelo, a.monitoreo)
        print("\n".join(f"{k:28s} {v / 1024:8.1f} KB" for k, v in t.items()))
    if a.orden == "comex":
        from . import comex
        if not a.sin_descarga:
            comex.descargar(a.raw, refrescar_desde=a.refrescar_desde)
        x = comex.construir(a.raw)
        a.salida.mkdir(parents=True, exist_ok=True)
        x.to_parquet(a.salida / "exportaciones.parquet", index=False)
        u = x[x["fecha"] > x["fecha"].max() - comex.pd.DateOffset(months=12)]
        print(f"Exportaciones pesqueras hasta {x['fecha'].max():%Y-%m}: USD {u['usd'].sum() / 1e6:,.0f} M "
              f"en los últimos 12 meses ({len(x):,} filas).")
    if a.orden == "buques":
        import os

        from . import buques, gfw
        if not a.sin_descarga:
            if os.environ.get("GFW_API_KEY"):
                c = buques.cuotas(a.raw / "cfp")
                gfw.descargar(a.raw, buscar_nombres=c["buque"].tolist())
                gfw.descargar_milla201(a.raw)
            else:
                print("Sin GFW_API_KEY: se usa la actividad AIS ya descargada")
        r = buques.construir(a.raw, a.salida)
        cat = r["buques"]
        con = cat[cat["fuente"] == "CITC"]
        print(f"Catálogo: {len(cat)} buques; {len(con)} con cuota, {con['vesselId'].notna().sum()} de ellos con "
              f"actividad AIS.")
        m = r["milla201"]["banderas"]
        if len(m):
            print(f"Milla 201: {m['bandera'].nunique()} banderas, {m['horas'].sum():,.0f} h de pesca desde 2020.")
    if a.orden == "entrenar":
        import pandas as pd

        from .registro import entrenar
        puertos = a.datos / "puertos.csv"
        v = entrenar(pd.read_parquet(a.datos / "mensual.parquet"), a.salida, n=a.n,
                     tabla_puertos=pd.read_csv(puertos) if puertos.exists() else None)
        print(f"Modelo {v['version']} (datos hasta {v['datos_hasta']}) en {a.salida}")
    if a.orden == "monitoreo":
        import json

        import pandas as pd

        from .monitoreo import actualizar, registrar_emision
        v = json.loads((a.modelo / "version.json").read_text(encoding="utf-8"))
        nueva = registrar_emision(pd.read_csv(a.modelo / "pronosticos.csv"), v["datos_hasta"], a.carpeta)
        print(f"Emisión guardada en {nueva}" if nueva else "La emisión de este mes ya estaba guardada")
        res = actualizar(a.carpeta, pd.read_parquet(a.datos / "mensual.parquet"))
        print(res.to_string(index=False) if len(res) else "Todavía no hay pronósticos emitidos con dato observado")
    if a.orden == "datos":
        if not a.sin_descarga:
            descargar_todo(a.raw, refrescar_desde=a.refrescar_desde)
        res = construir(a.raw, a.salida)
        m = res["mensual"]
        print(f"Listo: series mensuales hasta {m['fecha'].max():%Y-%m} "
              "(desde 2008: 2008-2013 del informe impreso de la SSPyA).")


if __name__ == "__main__":
    main()
