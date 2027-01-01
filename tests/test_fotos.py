"""Fotos de especies: cada una existe, tiene autor y una licencia que permite reutilizarla."""
import json
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "web"
LIBRES = {"CC0", "Dominio público", "CC BY", "CC BY-SA", "CC BY-NC", "CC BY-NC-SA"}


def test_fotos_con_autor_y_licencia_libre():
    fotos = json.loads((WEB / "datos" / "fotos_especies.json").read_text())
    especies = {e["codigo"] for e in json.loads((WEB / "datos" / "especies.json").read_text())}
    assert len(fotos) >= 70
    for cod, f in fotos.items():
        assert cod in especies
        assert (WEB / f["archivo"]).stat().st_size < 200_000
        assert f["autor"] and f["licencia"] in LIBRES and "ND" not in f["licencia"]
        assert f["fuente"].startswith("https://www.inaturalist.org/photos/")
    assert "langostino" in fotos and "merluza-hubbsi" in fotos
