<p align="center"><img src="assets/banner.webp" alt="MarArg: navigating data. Argentine marine fisheries landings 2010-2026" width="100%"></p>

<p align="center">
<a href="https://mararg.streamlit.app"><img src="https://static.streamlit.io/badges/streamlit_badge_black_white.svg" alt="Live app"></a>
<a href="https://github.com/arielgiamportone/MarArg_Navigating_Data_public/actions/workflows/ci.yml"><img src="https://github.com/arielgiamportone/MarArg_Navigating_Data_public/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
<img src="https://img.shields.io/badge/data-2010--2026-22d3ee?style=flat-square&labelColor=0b1120" alt="Data 2010-2026">
<a href="https://huggingface.co/ArielGiamportone/mararg-forecast"><img src="https://img.shields.io/badge/%F0%9F%A4%97%20model-mararg--forecast-22d3ee?style=flat-square&labelColor=0b1120" alt="Model on Hugging Face"></a>
<img src="https://img.shields.io/badge/license-MIT-22d3ee?style=flat-square&labelColor=0b1120" alt="MIT">
</p>
<p align="center"><a href="README.md">Español</a> · <b>English</b></p>

# MarArg: navigating data

**Argentine marine fisheries landings from 2010 to today, built reproducibly from the official data:** how much is
landed, in which ports, of which species and by which fleets, how it changes month by month and how well it can be
forecast.

This is the public, rebuilt version of MarArg, a 2024 project ([video](https://youtu.be/RpGWN1O-cOw) ·
[article, in Spanish](https://www.linkedin.com/pulse/mararg-navegando-datos-ariel-luj%C3%A1n-giamportone-nqyhf/)).
See [what changed since 2024](#what-changed-since-2024).

## What it shows

<p align="center"><img src="assets/serie-total.webp" alt="Monthly landings 2010-2026 with a 12-month moving average" width="100%"></p>

- **Between 690,000 and 840,000 t a year** since 2010, with the two highest years at the end of the series:
  823,283 t in 2024 and 835,826 t in 2025.
- **Three species make up almost nine out of ten tonnes** in the last 12 months: Argentine hake (*Merluccius
  hubbsi*, 40 %), Argentine red shrimp (25 %) and Argentine shortfin squid (*Illex argentinus*, 22 %).
- **Mar del Plata lands 40 %** of the national total, followed by Puerto Madryn (22 %) and Rawson (11 %). Some
  ports depend on a single species: in 2025, 98 % of what was landed in Rawson was shrimp.

<p align="center"><img src="assets/puertos.webp" alt="Top ten ports over the last 12 months and their year-on-year change" width="100%"></p>

## Forecasting, with its error in plain sight

Each series is forecast 12 months ahead with three models and evaluated with a **rolling origin**: train up to a
month, forecast the next 12, and repeat over 36 origins. The metric is **MASE**: a model that does not beat the
seasonal naive forecast ("the same month last year") adds nothing.

<p align="center"><img src="assets/pronostico.webp" alt="MASE of three models on eleven series" width="100%"></p>

The result is mixed and is published as it is:

- The models **beat** the naive forecast for the national total (ETS, 1.05 vs 1.26), Mar del Plata (SARIMA, 0.61
  vs 0.94), Puerto Deseado, shortfin squid and Southern blue whiting.
- They **tie or lose** for hake, shrimp, Rawson, Puerto Madryn, Caleta Olivia / Paula and whitemouth croaker. For
  hake and shrimp, the best forecast is still the same month of the previous year. Management decisions (area
  openings and closures, quotas), which the landings history cannot anticipate, probably weigh in.
- The app picks, for each series, the model that did best in that evaluation, and says so when none beats the
  naive forecast.
- The **80 % interval** is also chosen per series: the model's own or one calibrated on observed errors, whichever
  has the lower *interval score* in an evaluation that never looks ahead. Across the 17 series with enough history,
  the median gap between measured coverage and 80 % drops from 15 to 9 points. Puerto Madryn, Southern blue
  whiting and shrimp stay below 60 %: they went through regime shifts that no interval anticipates.

## From model to production

The forecast does not live only inside the app: it is trained, versioned, served and monitored like a production
model, using free services: GitHub Actions, the Hugging Face Hub and Render.

```mermaid
flowchart LR
  A[GitHub Actions<br/>monthly] -->|new data| B[Retrain<br/>26 series]
  B -->|version YYYY.MM| C[(Registry<br/>Hugging Face Hub)]
  C --> D[FastAPI API<br/>Docker on Render]
  D --> E[Streamlit app]
  B --> F[Monitoring<br/>issued vs actual]
```

| Piece | Where | What it does |
|---|---|---|
| Training | [`datos.yml`](.github/workflows/datos.yml), monthly | Rebuilds the data, evaluates the three models on 26 series (total, 8 ports, 8 species and 9 fleets) and fits the one with the lowest MASE |
| Registry | [`ArielGiamportone/mararg-forecast`](https://huggingface.co/ArielGiamportone/mararg-forecast) | One model per series, a model card with the metrics, a tagged version (`v2026.11`) and the exact library versions |
| Serving | [Render](https://mararg-api-dogx.onrender.com/docs) ([`render.yaml`](render.yaml)) | FastAPI in Docker: `/health`, `/series`, `/forecast`, `/catalog`, `/docs`. Render rebuilds it when the code changes, and it loads each new registry version by itself (checked hourly) |
| Consumption | The app | Requests the forecast from the API and shows which version served it; if the API does not answer (the free plan sleeps when idle), it computes the forecast itself |
| Shared catalogue | [`catalogo.py`](src/mararg/catalogo.py), published with the model and at `/catalog` | One code per species, port and fleet (the series' own), with scientific name and FAO Alpha-3 code from the [official SSPyA list](https://magyp.gob.ar/sitio/areas/pesca_maritima/desembarques/_evolucion/Listado3.pdf) and ASFIS; `equivalencias.csv` maps it to other projects' identifiers |
| Monitoring | [`data/monitoreo/`](data/monitoreo) | Each monthly issue is stored and never rewritten; once the data arrives, it is compared with the actual value and with the seasonal naive forecast |

The rolling-origin evaluation tells how well the model *would have* done; monitoring tells how well it does with
forecasts issued before the data was known. The first issue is November 2026.

```bash
uv run mararg entrenar                                     # packages the model in build/modelo
MARARG_MODEL_DIR=build/modelo uv run uvicorn api.main:app  # the API locally, with that model
uv run mararg monitoreo                                    # stores the issue and compares with actuals
```

## The app

**[Open the app → mararg.streamlit.app](https://mararg.streamlit.app)**

Five sections: national overview with a map, port profile (trend, seasonality, dependence on a single species
measured with the HHI, and the fleets that land there), species and fleets, forecasting with its evaluation, and
data and method (with a CSV download). The interface is in Spanish.

```bash
uv sync
uv run streamlit run app/streamlit_app.py
```

## The data

| Period | Source | Detail |
|---|---|---|
| 2010-2019 | Ministry of Agriculture, Livestock and Fisheries, on [datos.gob.ar](https://datos.gob.ar/dataset/agroindustria-pesca---desembarques-capturas-maritimas) (CC BY 4.0) | Monthly, by port × fleet × species |
| 2020-today | [Undersecretariat of Fisheries and Aquaculture (SSPyA)](https://www.magyp.gob.ar/sitio/areas/pesca_maritima/desembarques/) | Yearly two-way tables: species × port, species × month, port × month, fleet × month, port × fleet and species × fleet |

```bash
uv run mararg datos                          # download what is missing and rebuild data/processed
uv run mararg datos --refrescar-desde 2025   # re-download 2025 onwards (the SSPyA revises recent figures)
```

- **Every table is checked when read** against its own "Total" row, and the six tables of each year add up to the
  same figure.
- **Port, fleet and species names are unified** across both sources. Species published by stock since 2020 (hake,
  anchovy, mackerel) are added up into the species, with the stock kept in a separate column.
- **2019 is incomplete at the source:** November stops mid-month and December is missing. For the series both
  months are estimated as the same month of 2018 scaled by the January-October change. The resulting total
  (771,554 t) is 1.3 % away from the official one (781,336 t).
- **The two sources classify fleets differently** (for example, «Rada o ría» drops from about 300,000 t a year to
  about 45,000 t in 2020): before and after 2020 they are different series, and they are modelled from 2020 only.
- **The current month is left out of the calculations**, since the SSPyA publishes up to a cut-off day.
- A monthly workflow downloads the new tables, rebuilds the data, re-evaluates the models and regenerates the
  figures (and retrains the published models, see above).

`data/raw` keeps the sources as downloaded, with their hashes in `procedencia.json`. `data/processed` keeps the
clean datasets in Parquet.

## What changed since 2024

| | 2024 | Now |
|---|---|---|
| Data | 2010-2019, an already cleaned CSV | 2010-2026, downloaded from the source and rebuildable |
| Models | Regression, random forest and neural networks with a random split: R² between -0.18 and 0.02, i.e. they did not predict | Descriptive indicators and forecasting with time-based validation against the seasonal naive forecast |
| App | Pre-rendered maps (a 36 MB HTML file), a section with an unfinished model | Map computed on the fly, port profile, forecasts with their error |
| Code | A 76 MB notebook | `mararg` package, tests and CI |

The original repository remains private: it holds models and experiment logs that add nothing here.

## Integration with other projects

MarArg is part of the Fisheries Data Portal proposed to UTN, together with CFP Audit Intelligence and Trawl
Design Lab. [`portal.yaml`](portal.yaml) states the current version, which endpoints are stable and which
projects share codes with the common catalog; [`CHANGELOG.md`](CHANGELOG.md) says what changed (in Spanish). A
test checks both against the code.

## How to cite

Every GitHub release is archived on [Zenodo](https://zenodo.org) with its own DOI (plus a concept DOI that always
points to the latest one). The metadata live in [`CITATION.cff`](CITATION.cff) and [`.zenodo.json`](.zenodo.json);
GitHub shows the ready-made citation under "Cite this repository".

> Giamportone, A. L. (2026). *MarArg: desembarques de la pesca marítima argentina 2010-2026* (v2.1.0) [Software].
> Zenodo.

If you use the data, please also cite its sources: Ministerio de Agricultura, Ganadería y Pesca, on datos.gob.ar
(CC BY 4.0), and Subsecretaría de Pesca y Acuicultura.

---

<p align="center"><sub>Ariel Luján Giamportone · <a href="https://arielgiamportone.github.io">arielgiamportone.github.io</a> · Code MIT; data from its official sources, with attribution</sub></p>
