"""Distribución por especie (GBIF): presencia por celda, con la cita y el dato del sesgo de muestreo."""
import json
from pathlib import Path

D = Path(__file__).resolve().parents[1] / "web" / "datos" / "distribucion"


def test_indice_y_archivos():
    indice = json.loads((D / "indice.json").read_text())
    especies = {e["codigo"] for e in json.loads((D.parent / "especies.json").read_text())}
    assert len(indice) >= 80 and set(indice) <= especies
    for cod in indice:
        d = json.loads((D / f"{cod}.json").read_text())
        assert d["gbif"].startswith("https://www.gbif.org/occurrence/search?taxon_key=")
        assert d["registros_usados"] <= d["registros_caja"]
        assert "conjuntos" in d
        if d["registros_usados"]:  # sin registros en la caja no hay mapa (la ficha no lo muestra)
            assert 0 < d["conjunto_principal_pct"] <= 100 and d["celdas"]
        for la, lo, _ in d["celdas"]:
            assert -60 <= la <= -30 and -70 <= lo <= -45
