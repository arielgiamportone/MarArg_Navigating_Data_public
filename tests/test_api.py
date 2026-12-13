import numpy as np
import pandas as pd
import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from mararg import registro as R  # noqa: E402


@pytest.fixture(scope="module")
def cliente(tmp_path_factory, monkeypatch_module):
    d = tmp_path_factory.mktemp("modelo")
    f = pd.date_range("2015-01-01", periods=96, freq="MS")
    y = 500 * (1 + 0.3 * np.sin(np.arange(96) * 2 * np.pi / 12))
    m = pd.concat([pd.DataFrame({"fecha": f, "dimension": dim, "valor": v, "toneladas": y, "completo": True})
                   for dim, v in [("total", "Total"), ("puerto", "Mar del Plata")]], ignore_index=True)
    R.entrenar(m, d, origenes=6, log=lambda *_: None,
               series=[("total", "Total"), ("puerto", "Mar del Plata")])
    monkeypatch_module.setenv("MARARG_MODEL_DIR", str(d))
    from api.main import app
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def monkeypatch_module():
    mp = pytest.MonkeyPatch()
    yield mp
    mp.undo()


def test_health(cliente):
    r = cliente.get("/health").json()
    assert r["status"] == "ok" and r["datos_hasta"] == "2022-12-01"


def test_series(cliente):
    assert {s["serie"] for s in cliente.get("/series").json()} == {"total-total", "puerto-mar-del-plata"}


def test_forecast(cliente):
    r = cliente.get("/forecast", params={"dimension": "puerto", "valor": "mar del plata", "h": 6})
    assert r.status_code == 200
    p = r.json()["pronostico"]
    assert len(p) == 6 and p[0]["fecha"] == "2023-01-01"
    assert all(x["inf80"] <= x["pronostico"] <= x["sup80"] for x in p)
    assert r.json()["intervalo"] in ("modelo", "calibrado")


def test_catalog(cliente):
    r = cliente.get("/catalog")
    assert r.status_code == 200 and set(r.json()) == {"especies", "puertos", "flotas", "equivalencias"}
    eq = cliente.get("/catalog", params={"tabla": "equivalencias"}).json()
    assert any(x["id_externo"] == "hake_hubbsi" for x in eq)
    assert cliente.get("/catalog", params={"tabla": "otra"}).status_code == 422


def test_errores(cliente):
    assert cliente.get("/forecast", params={"serie": "puerto-ushuaia"}).status_code == 404
    assert cliente.get("/forecast").status_code == 422
    assert cliente.get("/forecast", params={"serie": "total-total", "h": 99}).status_code == 422
