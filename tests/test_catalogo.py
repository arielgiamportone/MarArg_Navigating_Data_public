from pathlib import Path

import pandas as pd
import pytest

from mararg import catalogo as C
from mararg import registro as R

D = Path(__file__).resolve().parents[1] / "data" / "processed"


def test_listado_oficial_completo():
    ref = C._referencia("especies_sspya.csv")
    assert len(ref) >= 120 and ref["alfa3_sspya"].str.fullmatch(r"[A-Z]{3}").all()
    merluza = ref[ref["nombre_comun"] == "Merluza hubbsi"].iloc[0]
    assert merluza["nombre_cientifico"] == "Merluccius hubbsi" and merluza["alfa3_sspya"] == "HKP"


def test_codigo_coincide_con_las_series_del_registro():
    assert "especie-" + C.codigo("especie", "Merluza hubbsi") == R.slug("especie", "Merluza hubbsi")
    assert C.codigo("puerto", "Caleta Olivia / Paula") == "caleta-olivia-paula"


def test_especies_y_alias():
    e = C.especies(["Merluza hubbsi", "Vieira (callos)", "Otras especies de peces", "Panopea"]).set_index("nombre")
    assert e.loc["Merluza hubbsi", "alfa3_sspya"] == "HKP"
    assert e.loc["Vieira (callos)", "nombre_cientifico"] == "Zygochlamys patagonica"
    assert e.loc["Otras especies de peces", "agregado"] and e.loc["Otras especies de peces", "alfa3_sspya"] == "MZZ"
    assert not e.loc["Panopea", "en_listado_oficial"]


@pytest.mark.skipif(not (D / "mensual.parquet").exists(), reason="sin datos procesados")
def test_catalogo_con_datos_reales():
    c = C.construir(pd.read_parquet(D / "mensual.parquet"), pd.read_csv(D / "puertos.csv"))
    assert C.equivalencias_rotas(c) == []
    e = c["especies"]
    assert e["codigo"].is_unique and c["puertos"]["codigo"].is_unique
    # las especies que se modelan tienen referencia oficial
    assert e.set_index("codigo").loc[["merluza-hubbsi", "langostino", "calamar-illex"], "en_listado_oficial"].all()
