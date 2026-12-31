"""MarArg se mudó a su web en GitHub Pages. Esta app solo existe para que los enlaces viejos a mararg.streamlit.app
(portfolio, CV, publicaciones) sigan llevando a algún lado: muestra el aviso y redirige."""
import streamlit as st

WEB = "https://arielgiamportone.github.io/MarArg_Navigating_Data_public/"

st.set_page_config(page_title="MarArg · se mudó", page_icon="🐟", layout="centered")
st.title("🐟 MarArg se mudó")
st.markdown(
    "La plataforma de datos de la pesca marítima argentina ahora vive en su propia web: desembarques desde 1989, "
    "fichas de puertos, especies y flotas, catálogo de buques con cuotas, mapa de esfuerzo pesquero y pronósticos "
    "con su error medido."
)
st.link_button("Ir a la web de MarArg →", WEB, type="primary", use_container_width=True)
st.caption(f"Si no te lleva sola en unos segundos, usá el botón o entrá a {WEB}")
# La página corre en la ventana de la app (no en un marco aislado): se lleva la ventana de más arriba a la que se
# pueda llegar; si el navegador no lo permite, queda el botón.
IR = (f'var w=window;try{{w=window.top}}catch(e){{}}'
      f'try{{w.location.href="{WEB}"}}catch(e){{window.location.href="{WEB}"}}')
st.html(f"<script>setTimeout(function(){{{IR}}}, 1500)</script>", unsafe_allow_javascript=True)
