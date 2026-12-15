"""MarArg · Desembarques de la pesca marítima argentina 2010-hoy (app Streamlit)."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import pydeck as pdk
import streamlit as st

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from mararg import indicadores as I
from mararg import pronostico as P
from mararg.registro import serie_modelable

DATOS = RAIZ / "data" / "processed"
st.set_page_config(page_title="MarArg · Pesca marítima argentina", page_icon="🐟", layout="wide")
COLOR = "#22d3ee"
API = os.environ.get("MARARG_API_URL", "https://mararg-api-dogx.onrender.com").rstrip("/")
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


@st.cache_data
def cargar():
    m = pd.read_parquet(DATOS / "mensual.parquet")
    ep = pd.read_parquet(DATOS / "sspya_especie_puerto.parquet")
    pf = pd.read_parquet(DATOS / "sspya_puerto_flota.parquet")
    pu = pd.read_csv(DATOS / "puertos.csv")
    proc = json.loads((DATOS / "procedencia.json").read_text())
    return m, ep, pf, pu, proc


@st.cache_data(show_spinner="Evaluando los modelos con origen móvil (36 orígenes × 12 meses)…")
def evaluar(dim: str, valor: str):
    m = cargar()[0]
    e = P.evaluar(serie_modelable(m, dim, valor))
    return e.resumen, e.detalle


def t(x: float) -> str:
    return f"{x:,.0f} t".replace(",", ".")


m, esp_puerto, puerto_flota, puertos, proc = cargar()
hasta = m[m["completo"]]["fecha"].max()

st.sidebar.title("🐟 MarArg")
st.sidebar.caption("Desembarques de la pesca marítima argentina, 2010-" + f"{hasta:%m/%Y}")
pagina = st.sidebar.radio("Sección", ["Panorama", "Puertos", "Especies y flotas", "Pronóstico", "Datos y método"])
st.sidebar.markdown("[**Web de MarArg →**](https://arielgiamportone.github.io/MarArg_Navigating_Data_public/) "
                    "con catálogo de buques, mapa de esfuerzo e historia 1989-hoy.")
st.sidebar.markdown("---")
st.sidebar.caption("Fuentes: Subsecretaría de Pesca y Acuicultura (2014 en adelante) y MAGyP (total 2010-2013, "
                   "datos.gob.ar, CC BY 4.0). Proyecto de [Ariel Luján Giamportone](https://arielgiamportone.github.io).")


def _despertar_api() -> None:
    """El plan gratuito de Render duerme la API tras 15 minutos sin uso y tarda en arrancar: se la despierta al abrir
    la app, en segundo plano, para que esté lista cuando se llegue a Pronóstico."""
    import threading

    import requests

    def ping():
        try:
            requests.get(f"{API}/health", timeout=90)
        except Exception:
            pass
    threading.Thread(target=ping, daemon=True).start()


if API and not st.session_state.get("api_despierta"):
    st.session_state["api_despierta"] = True
    _despertar_api()


@st.cache_data(ttl=3600, show_spinner=False)
def _pedir_api(dim: str, valor: str) -> dict:
    import requests
    r = requests.get(f"{API}/forecast", params={"dimension": dim, "valor": valor, "h": 12}, timeout=8)
    r.raise_for_status()  # los errores no se guardan en caché: se vuelve a intentar en la próxima visita
    return r.json()


def pedir_api(dim: str, valor: str) -> dict | None:
    """Pronóstico servido por la API del registro de modelos. Si no responde (dormida, o la serie no está
    modelada allí), la app calcula el pronóstico localmente."""
    if not API:
        return None
    try:
        return _pedir_api(dim, valor)
    except Exception:
        return None


if pagina == "Panorama":
    st.title("Desembarques de la pesca marítima argentina")
    tot = P.serie(m, "total", "Total")
    u12 = I.ultimos_12(m, "total")
    c1, c2, c3 = st.columns(3)
    c1.metric("Últimos 12 meses", t(u12["toneladas_12m"].iloc[0]), f"{u12['variacion_pct'].iloc[0]:+.1f} %")
    anual = I.anual(m, "total")["Total"]
    c2.metric(f"Año {anual.index[-1]}", t(anual.iloc[-1]))
    c3.metric("Promedio 2010-2019", t(anual.loc[2010:2019].mean()))
    st.caption(f"Datos hasta {hasta:%m/%Y}. Puertos, especies y flotas desde 2014; el total, desde 2010.")
    fig = px.line(tot.rename("toneladas").reset_index().rename(columns={"index": "mes"}), x="mes",
                  y="toneladas", labels={"mes": "", "toneladas": "toneladas"})
    fig.update_traces(line_color=COLOR, line_width=1.2, name="mensual", showlegend=True)
    fig.add_trace(go.Scatter(x=tot.index, y=tot.rolling(12).mean(), mode="lines", name="media móvil 12 meses",
                             line=dict(color="#a78bfa", width=2.5)))
    fig.update_layout(legend=dict(orientation="h", y=1.08))
    fig.add_vline(x=pd.Timestamp("2020-01-01"), line_dash="dot", line_color="#94a3b8")
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Puertos: últimos 12 meses")
    u = I.ultimos_12(m, "puerto").reset_index(names="puerto").merge(puertos, on="puerto", how="left")
    u = u.dropna(subset=["latitud"])
    u["radio"] = (u["toneladas_12m"] ** 0.5) * 120
    u["texto"] = u.apply(lambda r: f"{r['puerto']}: {t(r['toneladas_12m'])} ({r['variacion_pct']:+.0f} %)", axis=1)
    st.pydeck_chart(pdk.Deck(
        map_style=None,
        initial_view_state=pdk.ViewState(latitude=-44, longitude=-63, zoom=3.6),
        layers=[pdk.Layer("ScatterplotLayer", u, get_position="[longitud, latitud]", get_radius="radio",
                          get_fill_color=[34, 211, 238, 150], pickable=True)],
        tooltip={"text": "{texto}"}))

elif pagina == "Puertos":
    st.title("Ficha de puerto")
    u = I.ultimos_12(m, "puerto")
    puerto = st.selectbox("Puerto", u.index.tolist())
    y = P.serie(m, "puerto", puerto)
    fila = u.loc[puerto]
    c1, c2, c3 = st.columns(3)
    c1.metric("Últimos 12 meses", t(fila["toneladas_12m"]), f"{fila['variacion_pct']:+.1f} %")
    c2.metric("Participación nacional", f"{fila['participacion_pct']:.1f} %")
    e = I.estacionalidad(y)
    c3.metric("Fuerza estacional", f"{e['fuerza']:.2f}", help="0 = sin estacionalidad, 1 = muy marcada")
    st.caption("Meses más altos: " + ", ".join(MESES[k - 1] for k in e["meses_altos"]) +
               " · más bajos: " + ", ".join(MESES[k - 1] for k in e["meses_bajos"]))
    st.plotly_chart(px.bar(y.groupby(y.index.year).sum(), labels={"index": "", "value": "toneladas"})
                    .update_traces(marker_color=COLOR).update_layout(showlegend=False), use_container_width=True)
    conc = I.concentracion_especies(esp_puerto)
    c = conc[conc["puerto"] == puerto].sort_values("anio")
    if len(c):
        st.subheader("¿De cuántas especies depende?")
        st.caption("Índice de Herfindahl-Hirschman por especie (0-10.000; más de 2.500 = muy concentrado). Desde "
                   "2020 la SSPyA solo detalla las especies de los puertos principales.")
        st.plotly_chart(px.line(c, x="anio", y="hhi", hover_data=["especie_principal", "peso_principal_pct"],
                                labels={"anio": "", "hhi": "HHI"}).update_traces(line_color=COLOR),
                        use_container_width=True)
    pf = puerto_flota[puerto_flota["puerto"] == puerto]
    if len(pf):
        st.subheader("Flotas que descargan aquí")
        st.plotly_chart(px.bar(pf, x="anio", y="toneladas", color="flota", labels={"anio": ""}),
                        use_container_width=True)

elif pagina == "Especies y flotas":
    st.title("Especies y flotas")
    dim = st.radio("Ver por", ["especie", "flota"], horizontal=True)
    if dim == "flota":
        st.info("Las dos fuentes no clasifican igual las flotas: hasta 2019 (MAGyP) y desde 2020 (SSPyA) son series "
                "distintas. Compara flotas dentro de cada período, no a través de 2020.")
    u = I.ultimos_12(m, dim)
    st.dataframe(u.round(1).rename(columns={"toneladas_12m": "toneladas (12 m)", "anteriores_12m": "12 m anteriores",
                                            "variacion_pct": "variación %", "participacion_pct": "% del total"}),
                 use_container_width=True)
    elegidos = st.multiselect(f"Comparar {dim}s", u.index.tolist(), default=u.index[:3].tolist())
    if elegidos:
        d = pd.concat({v: P.serie(m, dim, v) for v in elegidos}, axis=1)
        d = d.groupby(d.index.year).sum()
        st.plotly_chart(px.line(d, labels={"index": "", "value": "toneladas", "variable": dim}),
                        use_container_width=True)

elif pagina == "Pronóstico":
    st.title("Pronóstico a 12 meses, con su error medido")
    st.markdown("Cada modelo se compara con el **ingenuo estacional** (repetir el mismo mes del año anterior) en "
                "36 orígenes móviles: se entrena hasta un mes y se pronostican los 12 siguientes. "
                "**MASE < 1** mejora al ingenuo; **> 1** lo empeora. Se muestra aunque el modelo no gane.")
    dim = st.selectbox("Serie", ["total", "puerto", "especie", "flota"])
    opciones = ["Total"] if dim == "total" else I.ultimos_12(m, dim).index[:15].tolist()
    valor = st.selectbox("Valor", opciones)
    resumen, _ = evaluar(dim, valor)
    mejor = resumen["MASE"].idxmin()
    tabla = resumen.rename(index=P.NOMBRES).rename(columns={"MASE": "MASE", "cobertura80": "Cobertura del 80 %",
                                                            "n": "pronósticos evaluados"})
    st.dataframe(tabla.style.format({"MASE": "{:.2f}", "Cobertura del 80 %": "{:.0%}"}), use_container_width=True)
    if mejor == "ingenuo_estacional":
        st.warning("Ningún modelo mejora al ingenuo estacional en esta serie: lo más honesto es usar el mismo mes "
                   "del año anterior como referencia.")
    y = serie_modelable(m, dim, valor)
    if dim == "flota":
        st.caption("Flotas: solo datos desde 2020, porque las dos fuentes las clasifican distinto.")
    api = pedir_api(dim, valor)
    if api:
        mejor = api["modelo"]
        f = pd.DataFrame(api["pronostico"]).assign(fecha=lambda d: pd.to_datetime(d["fecha"])).set_index("fecha")
        st.caption(f"🛰️ Servido por la [API]({API}/docs) · modelo `{api['version']}` del registro "
                   f"[mararg-forecast](https://huggingface.co/ArielGiamportone/mararg-forecast), "
                   f"datos hasta {api['datos_hasta']}, reentrenado cada mes.")
        ei = api.get("evaluacion_intervalo") or {}
        calibrado = api.get("intervalo") == "calibrado"
        cob = ei.get("cobertura80_calibrado" if calibrado else "cobertura80_modelo")
        if cob is not None:
            st.caption(f"Intervalo del 80 % {'calibrado con los errores observados' if calibrado else 'del modelo'}"
                       f": cubrió el {cob:.0%} de los meses en la evaluación sin mirar el futuro.")
    else:
        f = P.pronosticar(y, mejor)
        st.caption("Calculado en la app: la API no respondió (puede estar despertando; recarga en un minuto) o esta "
                   "serie no está en el registro.")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=y.index[-48:], y=y.iloc[-48:], name="observado", mode="lines", line_color=COLOR))
    fig.add_trace(go.Scatter(x=f.index, y=f["sup80"], mode="lines", line_width=0, showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=f.index, y=f["inf80"], mode="lines", fill="tonexty", line_width=0,
                             name="intervalo 80 %", fillcolor="rgba(167,139,250,.25)"))
    fig.add_trace(go.Scatter(x=f.index, y=f["pronostico"], mode="lines", name=P.NOMBRES[mejor],
                             line={"color": "#a78bfa", "dash": "dash"}))
    st.plotly_chart(fig, use_container_width=True)

else:
    st.title("Datos y método")
    st.markdown(f"""
- **2010-2013:** solo el total mensual, del Ministerio de Agricultura, Ganadería y Pesca
  ([datos.gob.ar]({proc.get('dataset', '')}), CC BY 4.0). El desglose por puerto, flota y especie de ese archivo
  (2010-2019) no se usa: sus totales anuales coinciden con la Subsecretaría, pero las toneladas están cruzadas
  entre filas (p. ej. 45.000 t de langostino en 2017 frente a 243.000 t en la Subsecretaría).
- **2014-hoy:** tablas de la Subsecretaría de Pesca y Acuicultura (especie × puerto, especie × mes, puerto × mes,
  flota × mes, puerto × flota y especie × flota), con cifras sujetas a revisión. Cada tabla se comprueba contra
  su fila «Total» al leerla.
- **Último dato:** {proc.get('ultimo_mes', '')} (el mes en curso se excluye de los cálculos).
- Nombres de puertos, flotas y especies unificados entre fuentes; las especies que desde 2020 se publican por
  stock (merluza, anchoíta, caballa) se suman en la especie.
""")
    st.download_button("Descargar series mensuales (CSV)", m.to_csv(index=False).encode(), "mararg_mensual.csv")
