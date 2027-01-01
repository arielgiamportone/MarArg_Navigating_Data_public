"""Fotos de las especies con licencia libre, desde iNaturalist, con su autor y licencia.

    uv run --with pillow python scripts/fotos_especies.py [--solo CODIGO ...]

Por cada especie con nombre científico busca el taxón en iNaturalist y toma la primera foto con una licencia que
permita reutilizarla (CC0, dominio público, CC BY, CC BY-SA, CC BY-NC y CC BY-NC-SA; MarArg no es comercial). Primero
entre las fotos destacadas del taxón y, si no hay, entre las observaciones de grado de investigación. Las licencias
«sin derivadas» (ND) y «todos los derechos reservados» se descartan. Guarda cada foto achicada a 640 px en
web/img/especies/<codigo>.jpg y su atribución en web/datos/fotos_especies.json. Wikimedia Commons se probó primero,
pero rechaza las consultas automáticas desde servidores compartidos.
"""
from __future__ import annotations

import argparse
import io
import json
import re
import time
from pathlib import Path

import requests
from PIL import Image

RAIZ = Path(__file__).resolve().parents[1]
UA = {"User-Agent": "MarArgBot/2.3 (https://github.com/arielgiamportone/MarArg_Navigating_Data_public; datos abiertos)"}
API = "https://api.inaturalist.org/v1"
OK = ["cc0", "pd", "cc-by", "cc-by-sa", "cc-by-nc", "cc-by-nc-sa"]
LICENCIAS = {"cc0": ("CC0", "https://creativecommons.org/publicdomain/zero/1.0/"),
             "pd": ("Dominio público", "https://creativecommons.org/publicdomain/mark/1.0/"),
             "cc-by": ("CC BY", "https://creativecommons.org/licenses/by/4.0/"),
             "cc-by-sa": ("CC BY-SA", "https://creativecommons.org/licenses/by-sa/4.0/"),
             "cc-by-nc": ("CC BY-NC", "https://creativecommons.org/licenses/by-nc/4.0/"),
             "cc-by-nc-sa": ("CC BY-NC-SA", "https://creativecommons.org/licenses/by-nc-sa/4.0/")}
# fotos revisadas a mano: la primera libre no servía (una cápsula de huevos, el pez casi invisible en el fondo), así que
# se toma otra de las candidatas; la merluza hubbsi se queda con la primera (en el mercado) porque las otras eran peores
REVISADAS = {"caracol-negro": 4, "salmonete": 1}
# nombres científicos que iNaturalist registra de otra forma, o grupos sin nombre en el catálogo
EXTRA = {"vieira-tehuelche": "Aequipecten tehuelchus", "calamar-loligo": "Doryteuthis", "lisa": "Mugil",
         "pulpitos": "Octopus", "navaja": "Ensis macha", "panopea": "Panopea abbreviata", "testolin": "Prionotus"}


def _get(url, **params):
    for intento in range(6):
        time.sleep(1.5 * (2 ** intento) if intento else 1.5)  # iNaturalist pide menos de una consulta por segundo
        r = requests.get(url, params=params, headers=UA, timeout=60)
        if r.status_code != 429:
            r.raise_for_status()
            return r.json()
    r.raise_for_status()


def _autor(attr: str | None) -> str:
    m = re.match(r"\(c\)\s*([^,，]+)", attr or "")
    return m.group(1).strip() if m else (attr or "Autor sin nombre").strip()


def buscar(nombre: str, saltar: int = 0) -> tuple[dict | None, dict | None, str | None]:
    n = nombre.replace(" spp", "").replace(" nep", "").split("/")[0].strip()
    res = _get(f"{API}/taxa", q=n, per_page=10).get("results", [])
    t = next((x for x in res if x["name"].lower() == n.lower() or x.get("matched_term", "").lower() == n.lower()), None)
    if not t:
        return None, None, None
    full = _get(f"{API}/taxa/{t['id']}")["results"][0]
    cand = [(tp["photo"], "taxon") for tp in full.get("taxon_photos", []) if tp["photo"].get("license_code") in OK]
    if len(cand) <= saltar:
        obs = _get(f"{API}/observations", taxon_id=t["id"], photo_license=",".join(x for x in OK if x != "pd"),
                   quality_grade="research", order_by="votes", per_page=10).get("results", [])
        cand += [(ph, "observacion") for o in obs for ph in o.get("photos", [])[:1] if ph.get("license_code") in OK]
    if len(cand) <= saltar:
        return t, None, None
    return t, *cand[saltar]


def miniatura(origen: Path, destino: Path, ancho: int = 96, alto: int = 72) -> None:
    """Recorte 4:3 centrado y achicado, para tablas y buscador (unos 3 KB en lugar de 50 KB)."""
    img = Image.open(origen).convert("RGB")
    w, h = img.size
    r = ancho / alto
    if w / h > r:
        nw = int(h * r)
        img = img.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = int(w / r)
        img = img.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    destino.parent.mkdir(parents=True, exist_ok=True)
    img.resize((ancho, alto), Image.LANCZOS).save(destino, quality=75, optimize=True)


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--solo", nargs="*", help="códigos de especie a rehacer")
    a.add_argument("--saltar", type=int, default=0, help="con --solo: tomar la foto libre n+1 (si la primera no sirve)")
    a.add_argument("--miniaturas", action="store_true", help="solo rehace las miniaturas desde las fotos ya bajadas")
    args = a.parse_args()
    if args.miniaturas:
        salida = RAIZ / "web/datos/fotos_especies.json"
        fotos = json.loads(salida.read_text())
        for cod, f in fotos.items():
            miniatura(RAIZ / "web" / f["archivo"], RAIZ / "web/img/especies/mini" / f"{cod}.jpg")
            f["mini"] = f"img/especies/mini/{cod}.jpg"
        salida.write_text(json.dumps(dict(sorted(fotos.items())), ensure_ascii=False, indent=1))
        print(f"{len(fotos)} miniaturas")
        return
    especies = json.loads((RAIZ / "web/datos/especies.json").read_text())
    dest = RAIZ / "web/img/especies"
    dest.mkdir(parents=True, exist_ok=True)
    salida = RAIZ / "web/datos/fotos_especies.json"
    fotos = json.loads(salida.read_text()) if salida.exists() else {}
    for e in especies:
        cod = e["codigo"]
        if args.solo and cod not in args.solo:
            continue
        if not args.solo and cod in fotos:
            continue
        nombre = EXTRA.get(cod) or (e.get("cientifico") or "").strip()
        if not nombre or (" " not in nombre and cod not in EXTRA):
            continue
        t, p, fuente = buscar(nombre, args.saltar if args.solo else REVISADAS.get(cod, 0))
        if not p:
            print(f"{cod}: sin foto libre ({nombre})")
            continue
        url = (p.get("medium_url") or p["url"].replace("square", "medium")).replace("medium", "large")
        img = Image.open(io.BytesIO(requests.get(url, headers=UA, timeout=60).content)).convert("RGB")
        img.thumbnail((640, 640))
        img.save(dest / f"{cod}.jpg", quality=78, optimize=True, progressive=True)
        nom, lic_url = LICENCIAS[p["license_code"]]
        miniatura(dest / f"{cod}.jpg", dest / "mini" / f"{cod}.jpg")
        fotos[cod] = {"archivo": f"img/especies/{cod}.jpg", "mini": f"img/especies/mini/{cod}.jpg",
                      "ancho": img.width, "alto": img.height,
                      "autor": _autor(p.get("attribution")), "licencia": nom, "licencia_url": lic_url,
                      "fuente": f"https://www.inaturalist.org/photos/{p['id']}",
                      "taxon": t["name"], "rango": t.get("rank"), "origen": fuente}
        print(f"{cod}: {nom}, {fotos[cod]['autor']} ({t['name']}, {fuente})")
        salida.write_text(json.dumps(dict(sorted(fotos.items())), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
