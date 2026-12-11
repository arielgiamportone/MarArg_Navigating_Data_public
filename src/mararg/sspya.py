"""Lector de las tablas de desembarques de la Subsecretaría de Pesca y Acuicultura (SSPyA).

Las publica el Ministerio en https://www.magyp.gob.ar/sitio/areas/pesca_maritima/desembarques/ como páginas HTML
(``lectura.php?imp=1&tabla=<cruce>_<año>``), una por año y por cruce de dos dimensiones (especie × puerto,
puerto × mes, etc.), en toneladas. Cada tabla trae filas de grupo (la provincia, la categoría o el tipo de flota),
filas «Subtotal» y una fila «Total». Este módulo las pasa a formato largo y comprueba que los datos sumen el total
que publica la propia tabla.
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass

import pandas as pd

CRUCES = ("especie_puerto", "especie_mes", "especie_flota", "puerto_mes", "puerto_flota", "flota_mes")
MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre",
         "Noviembre", "Diciembre"]
_ETIQUETAS_FILA = {"Especie", "Puerto", "Flota"}


class _Texto(dict):
    """converters de read_html que deja todas las columnas como texto."""
    def get(self, k, d=None):
        return str

    def __contains__(self, k):
        return True


_TODO_TEXTO = _Texto()


@dataclass
class Tabla:
    cruce: str
    anio: int
    titulo: str
    periodo: str
    actualizada: str | None
    datos: pd.DataFrame  # columnas: grupo_fila, fila, grupo_col, col, toneladas


def _es_numero(v) -> bool:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return False
    if isinstance(v, (int, float)):
        return True
    return bool(re.fullmatch(r"-?[\d.]+(,\d+)?", str(v).strip()))


def _num(v) -> float:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    return float(str(v).strip().replace(".", "").replace(",", "."))


def _vacia(v) -> bool:
    return v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() == ""


def leer(html: str, cruce: str, anio: int) -> Tabla:
    """Lee una tabla de la SSPyA (HTML tal como se descarga, en Latin-1 ya decodificado)."""
    # Las cifras vienen en formato español ("1.470,7"). Se leen como texto (sin conversión de pandas, que con
    # columnas mixtas deja cadenas a medio convertir) y las interpreta _num.
    crudo = pd.read_html(io.StringIO(html), thousands=None, header=None, converters=_TODO_TEXTO)[0]
    filas = crudo.astype(object).values.tolist()
    titulo = str(filas[0][0]).strip()
    periodo = str(filas[1][0]).strip()
    actualizada = None
    for f in filas[:4]:
        m = re.search(r"actualizadas al (\d{2}/\d{2}/\d{4})", " ".join(str(x) for x in f))
        if m:
            actualizada = m.group(1)
    n = len(filas[0])

    # Primera fila de datos: la primera con algún número en las columnas 1..n.
    i_datos = next(i for i, f in enumerate(filas) if i > 2 and any(_es_numero(x) for x in f[1:]))
    cabecera = [f for f in filas[3:i_datos]]
    # La fila de etiquetas de columna es la última de la cabecera que no es «todo igual» (grupo de filas)
    # o que tiene la etiqueta del eje en la columna 0.
    def todo_igual(f):
        vals = {str(x).strip() for x in f if not _vacia(x)}
        return len(vals) <= 1
    i_etq = None
    for k in range(len(cabecera) - 1, -1, -1):
        f = cabecera[k]
        if not todo_igual(f) and not all(_vacia(x) for x in f[1:]):
            i_etq = k
            break
    etiquetas = [str(x).strip() if not _vacia(x) else "" for x in cabecera[i_etq]]
    grupos_col = [""] * n
    if i_etq > 0:
        arriba = cabecera[i_etq - 1]
        if not todo_igual(arriba):
            grupos_col = [str(x).strip() if not _vacia(x) else "" for x in arriba]
    grupo_fila = etiquetas[0] if etiquetas[0] not in _ETIQUETAS_FILA else ""
    # Filas de grupo que quedaron en la cabecera después de las etiquetas (p. ej. «Buenos Aires» en puerto × mes).
    for f in cabecera[i_etq + 1:]:
        if todo_igual(f) and not _vacia(f[0]):
            grupo_fila = str(f[0]).strip()

    cols = [(k, grupos_col[k], etiquetas[k]) for k in range(1, n) if etiquetas[k] and etiquetas[k] != "Total"]
    registros, total_publicado = [], None
    for f in filas[i_datos:]:
        c0 = "" if _vacia(f[0]) else str(f[0]).strip()
        if not c0:
            continue
        if c0 == "Total":
            total_publicado = {etq: _num(f[k]) for k, _, etq in cols}
            continue
        if c0 == "Subtotal":
            continue
        if todo_igual(f):
            grupo_fila = c0
            continue
        for k, gcol, etq in cols:
            if _es_numero(f[k]):
                registros.append((grupo_fila, c0, gcol, etq, _num(f[k])))
    datos = pd.DataFrame(registros, columns=["grupo_fila", "fila", "grupo_col", "col", "toneladas"])
    tabla = Tabla(cruce, anio, titulo, periodo, actualizada, datos)
    if total_publicado is not None:
        suma = datos.groupby("col")["toneladas"].sum()
        for etq, tot in total_publicado.items():
            dif = abs(suma.get(etq, 0.0) - tot)
            if dif > max(1.5, 0.002 * abs(tot)):  # cada celda viene redondeada a 0,1 t
                raise ValueError(f"{cruce}_{anio}: la columna {etq!r} suma {suma.get(etq, 0):.1f} t "
                                 f"y la tabla publica {tot:.1f} t")
    return tabla
