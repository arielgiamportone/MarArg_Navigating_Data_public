"""Versión en inglés: las páginas traducidas lo declaran, y el menú y el aviso están en los dos idiomas."""
import re
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "web"
TRADUCIDAS = ["inicio", "especies", "exportaciones", "calamar", "langostino", "merluza"]


def test_paginas_traducidas_declaran_ingles():
    for p in TRADUCIDAS:
        js = (WEB / "js" / "paginas" / f"{p}.js").read_text()
        assert "export const ingles = true;" in js, p
        assert re.search(r"\bt\(", js), p


def test_menu_tiene_etiquetas_en_ingles():
    html = (WEB / "index.html").read_text()
    nav = re.search(r'<nav id="navegacion".*?</nav>', html, re.S).group(0)
    items = re.findall(r"<(?:a|button)\b[^>]*>", nav)
    assert items
    sin = [i for i in items if "data-en=" not in i]
    assert not sin, sin
    assert 'class="idioma-boton"' in html


def test_aviso_de_pagina_sin_traducir():
    app = (WEB / "js" / "app.js").read_text()
    assert "!pagina.ingles" in app and "In Spanish only, for now." in app
    util = (WEB / "js" / "util.js").read_text()
    assert "mararg-idioma" in util and "export const t = " in util
