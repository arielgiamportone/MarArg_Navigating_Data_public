import pytest

from mararg import normalizar as nz


@pytest.mark.parametrize("a,b", [("GRAL. LAVALLE", "General Lavalle"), ("PTO. DESEADO", "Puerto Deseado"),
                                 ("CALETA OLIVIA/PAULA", "Caleta Olivia / Paula"),
                                 ("SAN CLEMENTE DEL TUY?", "San Clemente del Tuyú"),
                                 ("ING. WHITE", "Bahía Blanca / Ing. White")])
def test_puertos_de_las_dos_fuentes_coinciden(a, b):
    assert nz.puerto(a)[0] == nz.puerto(b)[0]


def test_flotas_y_stocks():
    assert nz.flota("Congeladores poteros nacionales") == nz.flota("POTEROS") == ("Congeladores", "Poteros")
    assert nz.flota("Fresqueros") == ("Fresqueros", "Altura")
    assert nz.especie("Merluza hubbsi S 41") == ("Merluza hubbsi", "Sur del 41")
    assert nz.especie("Ancho?a al sur del 41")[0] == nz.especie("Anchoíta")[0]


def test_lo_desconocido_falla():
    with pytest.raises(KeyError):
        nz.puerto("Puerto Inventado")
    with pytest.raises(KeyError):
        nz.flota("Balleneros")
