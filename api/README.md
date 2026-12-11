---
title: MarArg API
emoji: 🐟
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
license: mit
short_description: Pronóstico de desembarques pesqueros de Argentina
---

# MarArg · API de pronóstico

API (FastAPI) que sirve los modelos del registro
[`ArielGiamportone/mararg-forecast`](https://huggingface.co/ArielGiamportone/mararg-forecast). Se despliega
automáticamente desde [GitHub](https://github.com/arielgiamportone/MarArg_Navigating_Data_public) y la consume la
app [mararg.streamlit.app](https://mararg.streamlit.app).

- `GET /health` · versión del modelo y corte de datos
- `GET /series` · series modeladas, modelo elegido y MASE
- `GET /forecast?dimension=puerto&valor=Mar del Plata&h=12` · pronóstico con intervalo del 80 %
- `GET /docs` · documentación interactiva
