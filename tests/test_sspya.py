import pytest

from mararg import sspya

HTML = """<table>
<tr><td colspan=4>Desembarques de Capturas Maritimas Totales - Por Puerto y Mes (t)</td></tr>
<tr><td colspan=4>Periodo: 01/01/2024 - 31/12/2024</td></tr>
<tr><td colspan=4>Cifras actualizadas al 12/08/2025, sujetas a posibles modificaciones</td></tr>
<tr><td></td><td>Mes</td><td>Mes</td><td>Mes</td></tr>
<tr><td>Puerto</td><td>Enero</td><td>Febrero</td><td>Total</td></tr>
<tr><td>Buenos Aires</td><td>Buenos Aires</td><td>Buenos Aires</td><td>Buenos Aires</td></tr>
<tr><td>MAR DEL PLATA</td><td>15.085,9</td><td>41.840,0</td><td>56.925,9</td></tr>
<tr><td>ING. WHITE</td><td>563,0</td><td>271,5</td><td>834,5</td></tr>
<tr><td>Subtotal</td><td>15.648,9</td><td>42.111,5</td><td>57.760,4</td></tr>
<tr><td>Chubut</td><td>Chubut</td><td>Chubut</td><td>Chubut</td></tr>
<tr><td>RAWSON</td><td>1.000,0</td><td></td><td>1.000,0</td></tr>
<tr><td>Total</td><td>16.648,9</td><td>42.111,5</td><td>58.760,4</td></tr>
</table>"""


def test_lee_formato_espanol_grupos_y_total():
    t = sspya.leer(HTML, "puerto_mes", 2024)
    d = t.datos
    assert t.actualizada == "12/08/2025"
    assert set(d["col"]) == {"Enero", "Febrero"}  # la columna «Total» no entra
    fila = d[(d["fila"] == "MAR DEL PLATA") & (d["col"] == "Enero")]
    assert fila["toneladas"].item() == pytest.approx(15085.9)  # «15.085,9» en formato español
    assert set(d["grupo_fila"]) == {"Buenos Aires", "Chubut"}
    assert "Subtotal" not in set(d["fila"])


def test_falla_si_no_cuadra_con_el_total():
    roto = HTML.replace("<td>Total</td><td>16.648,9</td>", "<td>Total</td><td>99.999,9</td>")
    with pytest.raises(ValueError, match="Enero"):
        sspya.leer(roto, "puerto_mes", 2024)


def test_anio_nuevo_sin_tablas_no_corta_la_descarga(tmp_path, monkeypatch):
    """En enero la SSPyA todavía no publica las tablas del año nuevo (404): se anotan y la descarga sigue."""
    import requests

    from mararg import fuentes

    class R:
        def __init__(self, codigo):
            self.status_code, self.content = codigo, b"<html></html>"

        def raise_for_status(self):
            if self.status_code >= 400:
                raise requests.HTTPError(response=self)

    def falso_get(url, **kw):
        return R(404 if url.endswith("_2027") else 200)

    monkeypatch.setattr(fuentes.requests, "get", falso_get)
    monkeypatch.setattr(fuentes, "HISTORICO", {})
    monkeypatch.setattr(fuentes, "_descargar_gz", lambda url, destino: {"archivo": destino.name})
    monkeypatch.setattr(fuentes, "PRIMER_ANIO_SSPYA", 2026)
    reg = fuentes.descargar_todo(tmp_path, hasta=2027)
    assert sum(1 for r in reg if r.get("sin_publicar")) == len(fuentes.CRUCES)
    monkeypatch.setattr(fuentes, "PRIMER_ANIO_SSPYA", 2027)  # un 404 de un año cerrado sí corta
    with pytest.raises(requests.HTTPError):
        fuentes.descargar_todo(tmp_path, hasta=2028)
