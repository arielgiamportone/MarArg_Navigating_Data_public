"""Nombres canónicos de puertos, flotas y especies.

Las dos fuentes escriben lo mismo de formas distintas («GRAL. LAVALLE» y «General Lavalle», «Pto. Deseado» y
«Puerto Deseado», «Congeladores poteros nacionales» y «Poteros») y, desde 2020, separan algunas especies por
stock («Merluza hubbsi S 41», «Anchoíta al sur del 41»). Aquí se pasa todo a un único nombre. Un nombre que no se
reconoce lanza un error: mejor fallar que crear en silencio un puerto o una especie de más.
"""
from __future__ import annotations

import re
import unicodedata


def clave(texto: str) -> str:
    """Minúsculas, sin tildes, sin signos ni espacios repetidos («?» aparece donde se perdió una tilde)."""
    t = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    t = t.lower().replace("?", "").replace("/", " / ")
    t = re.sub(r"[.,()]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


# ---------------------------------------------------------------- puertos
# clave -> (puerto canónico, provincia)
_PUERTOS = {
    # Ingeniero White es el puerto de Bahía Blanca; 2010-2019 los informa juntos, 2020 en adelante por separado.
    "bahia blanca": ("Bahía Blanca / Ing. White", "Buenos Aires"),
    "ing white": ("Bahía Blanca / Ing. White", "Buenos Aires"),
    "bahia blanca / ing white": ("Bahía Blanca / Ing. White", "Buenos Aires"),
    "general lavalle": ("General Lavalle", "Buenos Aires"),
    "gral lavalle": ("General Lavalle", "Buenos Aires"),
    "mar del plata": ("Mar del Plata", "Buenos Aires"),
    "necochea": ("Necochea / Quequén", "Buenos Aires"),
    "necochea / quequen": ("Necochea / Quequén", "Buenos Aires"),
    "rio salado": ("Río Salado", "Buenos Aires"),
    "rosales": ("Rosales", "Buenos Aires"),
    "san clemente del tuyu": ("San Clemente del Tuyú", "Buenos Aires"),
    "san clemente del tuy": ("San Clemente del Tuyú", "Buenos Aires"),
    "puerto de buenos aires": ("Puerto de Buenos Aires", "Buenos Aires"),
    "buenos aires": ("Puerto de Buenos Aires", "Buenos Aires"),  # 1989-1999, provincia «CABA»
    "san antonio este": ("San Antonio Este", "Río Negro"),
    "san antonio oeste": ("San Antonio Oeste", "Río Negro"),
    "punta colorada": ("Punta Colorada", "Río Negro"),
    "caleta cordova": ("Caleta Córdova", "Chubut"),
    "camarones": ("Camarones", "Chubut"),
    "comodoro rivadavia": ("Comodoro Rivadavia", "Chubut"),
    "puerto madryn": ("Puerto Madryn", "Chubut"),
    "pto madryn": ("Puerto Madryn", "Chubut"),
    "pto madyn": ("Puerto Madryn", "Chubut"),  # errata en las tablas SSPyA 2014-2019
    "rawson": ("Rawson", "Chubut"),
    "caleta olivia / paula": ("Caleta Olivia / Paula", "Santa Cruz"),
    "caleta paula": ("Caleta Olivia / Paula", "Santa Cruz"),
    "puerto deseado": ("Puerto Deseado", "Santa Cruz"),
    "pto deseado": ("Puerto Deseado", "Santa Cruz"),
    "punta quilla": ("Punta Quilla", "Santa Cruz"),
    "santa cruz": ("Puerto Santa Cruz", "Santa Cruz"),  # 1989-1999; desde 2010 se informa Punta Quilla
    "san julian": ("San Julián", "Santa Cruz"),
    "puerto san julian": ("San Julián", "Santa Cruz"),  # informe SSPyA 2008-2013
    "puerto quilla": ("Punta Quilla", "Santa Cruz"),  # errata del informe SSPyA 2013
    "ushuaia": ("Ushuaia", "Tierra del Fuego"),
    "almanza": ("Almanza", "Tierra del Fuego"),
}
_PROVINCIAS = {"buenos aires": "Buenos Aires", "rio negro": "Río Negro", "chubut": "Chubut",
               "santa cruz": "Santa Cruz", "tierra del fuego": "Tierra del Fuego"}


def puerto(nombre: str, provincia: str | None = None) -> tuple[str, str]:
    """Devuelve (puerto, provincia). «Otros puertos» queda como «Otros puertos (<provincia>)»."""
    k = clave(nombre)
    if k in _PUERTOS:
        return _PUERTOS[k]
    if k.startswith("otros puertos"):
        resto = k.replace("otros puertos", "").strip()
        prov = _PROVINCIAS.get(resto) or _PROVINCIAS.get(clave(provincia or ""))
        return (f"Otros puertos ({prov})" if prov else "Otros puertos", prov or "Sin especificar")
    raise KeyError(f"Puerto no reconocido: {nombre!r} (clave {k!r})")


# ---------------------------------------------------------------- flotas
_FLOTAS = {
    "costeros": ("Fresqueros", "Costeros"),
    "altura": ("Fresqueros", "Altura"),
    "fresqueros": ("Fresqueros", "Altura"),  # 2010-2019: «Fresqueros» son los de altura
    "rada o ria": ("Fresqueros", "Rada o ría"),
    "arrastreros": ("Congeladores", "Arrastreros"),
    "palangreros": ("Congeladores", "Palangreros"),
    "poteros": ("Congeladores", "Poteros"),
    "poteros nacionales": ("Congeladores", "Poteros"),
    "tangoneros": ("Congeladores", "Tangoneros"),
    "tramperos": ("Congeladores", "Tramperos"),
    "trampas": ("Congeladores", "Tramperos"),
    "surimeros": ("Congeladores", "Surimeros"),
    "de altura": ("Fresqueros", "Altura"),  # 1989-1999
    "poteros charteados": ("Congeladores", "Poteros charteados"),  # 1989-1999: buques extranjeros fletados
    "otros": ("Otros", "Otros"),
    "otras artes": ("Otros", "Otros"),  # informe SSPyA 2012-2013
}


def flota(nombre: str) -> tuple[str, str]:
    """Devuelve (tipo de flota, flota): («Congeladores», «Poteros»)."""
    k = clave(nombre).removeprefix("congeladores ").strip()
    if k in _FLOTAS:
        return _FLOTAS[k]
    raise KeyError(f"Flota no reconocida: {nombre!r}")


# ---------------------------------------------------------------- especies
# Las variantes por stock se unen en la especie y el stock queda aparte.
_STOCKS = [
    (r"^merluza hubbsi (.+)$", "Merluza hubbsi"),
    (r"^anchoita (al (norte|sur) del 41|[ns]41)$", "Anchoíta"),
    (r"^anchoa (al (norte|sur) del 41)$", "Anchoíta"),
    (r"^caballa (al (norte|sur) del 39|[ns]39)$", "Caballa"),
]
_STOCK = {
    "s 41": "Sur del 41", "al sur del 41": "Sur del 41", "n 41 zcpau": "Norte del 41 (ZCPAU)",
    "al norte del 41 zeea": "Norte del 41 (ZEEA)", "al norte del 41": "Norte del 41",
    "golfo san matias": "Golfo San Matías", "al sur del 39": "Sur del 39", "al norte del 39": "Norte del 39",
    # 1989-1999
    "s41": "Sur del 41", "n41": "Norte del 41", "n41 zeea": "Norte del 41 (ZEEA)", "gsm": "Golfo San Matías",
    "s39": "Sur del 39", "n39": "Norte del 39",
    # SSPyA 2014-2019 (CTMFM: la zona común con Uruguay, la misma que la ZCPAU)
    "n 41 zeea": "Norte del 41 (ZEEA)", "n 41 ctmfm": "Norte del 41 (ZCPAU)",
    # informe SSPyA 2008-2013 («norte 41º», «sur 41º»)
    "norte 41o": "Norte del 41", "sur 41o": "Sur del 41",
}
_ESPECIES = {
    "almejas nep": "Almejas nep", "anchoita": "Anchoíta", "atun barrilete": "Atún barrilete",
    "atunes nep": "Atunes nep", "bathyraja": "Rayas nep", "brotola": "Brótola", "calamar martialia":
    "Calamar Martialia", "calamar patagonico": "Calamar patagónico", "camaron": "Camarón",
    "castaneta": "Castañeta", "castata": "Castañeta", "castaeta": "Castañeta", "centollon": "Centollón",
    "tiburonbacota": "Tiburón bacota", "tiburon pintarroja": "Tiburón pintaroja", "cazon": "Cazón",
    "mejillon": "Mejillón", "otros crustaceos":
    "Otras especies de crustáceos", "otras especies de crustac": "Otras especies de crustáceos",
    "otros moluscos": "Otras especies de moluscos", "otras especies de molusco": "Otras especies de moluscos",
    "otras - algas etc": "Otras (algas, etc.)", "pampanito / papafigo": "Pampanito", "pez angel": "Pez ángel",
    "pez limon": "Pez limón", "raya platana": "Raya platana", "raya de circulos": "Raya de círculos",
    "raya marron oscuro": "Raya marrón oscuro", "robalo": "Róbalo", "salmon de mar": "Salmón de mar",
    "savorin": "Savorín", "tiburon bacota": "Tiburón bacota", "tiburon espinoso": "Tiburón espinoso",
    "tiburon gris": "Tiburón gris", "tiburon moteado": "Tiburón moteado", "tiburon pintaroja":
    "Tiburón pintaroja", "tiburon sardinero": "Tiburón sardinero", "tiburon escalandrun": "Tiburón escalandrún",
    "tiburon martillo": "Tiburón martillo", "tiburon peregrino": "Tiburón peregrino",
    "vieira callos": "Vieira (callos)", "vieira tehuelche": "Vieira tehuelche", "lurion comun": "Lurión común",
    # informe SSPyA 2008-2013 (tabla por especie 2000-2013)
    "almeja": "Almejas nep", "atun los demas": "Atunes nep", "calamar loligo o calamarete": "Calamar Loligo",
    "raya hocicuda / picuda": "Raya hocicuda / picuda", "testolin": "Testolin",
    "ootras especies de peces": "Otras especies de peces",  # errata del informe SSPyA 2008-2013
}


def especie(nombre: str) -> tuple[str, str]:
    """Devuelve (especie, stock). El stock es «» si la fuente no lo separa."""
    k = clave(nombre)
    for patron, canon in _STOCKS:
        m = re.match(patron, k)
        if m:
            return canon, _STOCK.get(m.group(1), m.group(1))
    if k in _ESPECIES:
        return _ESPECIES[k], ""
    m = re.match(r"tibur(?:n|on)? (.+)$", k)  # «Tiburn», «Tibur?», «Tiburón»: la tilde perdida en las tablas viejas
    if m:
        resto = _ESPECIES.get(f"tiburon {m.group(1)}", f"Tiburón {m.group(1)}")
        return resto, ""
    # Por defecto: el nombre tal como viene, con mayúscula inicial (las tildes las conserva la fuente).
    return str(nombre).strip()[0].upper() + str(nombre).strip()[1:], ""
