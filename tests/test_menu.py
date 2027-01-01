"""El menú y el buscador solo enlazan a páginas que existen en el enrutador de la web."""
import re
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "web"


def _rutas():
    app = (WEB / "js" / "app.js").read_text()
    cuerpo = re.search(r"const RUTAS = \{(.*?)\};", app, re.S).group(1)
    rutas = set()
    for parte in cuerpo.split(","):
        k = parte.split(":")[0].strip().strip('"')
        rutas.add("" if k == "" else k)
    return rutas


def test_enlaces_del_menu_y_del_buscador():
    rutas = _rutas()
    html = (WEB / "index.html").read_text()
    buscador = (WEB / "js" / "buscador.js").read_text()
    enlaces = set(re.findall(r'href="#/([a-z0-9-]*)"', html)) | set(re.findall(r'"#/([a-z0-9-]*)"', buscador))
    assert enlaces, "no se encontraron enlaces"
    faltan = {e for e in enlaces if e not in rutas}
    assert not faltan, faltan
    assert {"langostino", "cuotas", "resumen", "exportaciones"} <= enlaces
