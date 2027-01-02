<p align="center"><img src="assets/banner.webp" alt="MarArg: navigating data. Argentine marine fisheries landings 2010-2026" width="100%"></p>

<p align="center">
<a href="https://arielgiamportone.github.io/MarArg_Navigating_Data_public/"><img src="https://img.shields.io/badge/web-MarArg-22d3ee?style=flat-square&labelColor=0b1120" alt="Website"></a>
<a href="https://github.com/arielgiamportone/MarArg_Navigating_Data_public/actions/workflows/ci.yml"><img src="https://github.com/arielgiamportone/MarArg_Navigating_Data_public/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
<img src="https://img.shields.io/badge/data-1989--2026-22d3ee?style=flat-square&labelColor=0b1120" alt="Data 1989-2026">
<a href="https://huggingface.co/ArielGiamportone/mararg-forecast"><img src="https://img.shields.io/badge/%F0%9F%A4%97%20model-mararg--forecast-22d3ee?style=flat-square&labelColor=0b1120" alt="Model on Hugging Face"></a>
<a href="https://doi.org/10.5281/zenodo.25898353"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.25898353.svg" alt="DOI 10.5281/zenodo.25898353"></a>
<img src="https://img.shields.io/badge/license-MIT-22d3ee?style=flat-square&labelColor=0b1120" alt="MIT">
</p>
<p align="center"><a href="README.md">Español</a> · <b>English</b></p>

# MarArg: navigating data

**Argentine marine fisheries landings from 1989 to today, built reproducibly from the official data:** how much is
landed, in which ports, of which species and by which fleets, which vessels hold quota and where they fish, how it
changes month by month and how well it can be forecast.

**[Open the website → arielgiamportone.github.io/MarArg_Navigating_Data_public](https://arielgiamportone.github.io/MarArg_Navigating_Data_public/)** (Spanish, with an English version of the home page, species, exports and the hake, shrimp and squid seasons: use the EN button in the header)

This is the public, rebuilt version of MarArg, a 2024 project ([video](https://youtu.be/RpGWN1O-cOw) ·
[article, in Spanish](https://www.linkedin.com/pulse/mararg-navegando-datos-ariel-luj%C3%A1n-giamportone-nqyhf/)).
See [what changed since 2024](#what-changed-since-2024).

## What it shows

<p align="center"><img src="assets/serie-total.webp" alt="Monthly landings 2010-2026 with a 12-month moving average" width="100%"></p>

- **Between 690,000 and 840,000 t a year** since 2010, with the two highest years at the end of the series:
  823,283 t in 2024 and 835,826 t in 2025. Far from the historical peak: 1,341,896 t in 1997, with 587,000 t of
  hake.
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

- The models **beat** the naive forecast for the national total (ETS, 1.09 vs 1.30), Mar del Plata (SARIMA, 0.86
  vs 1.51), hake (ETS, 0.82 vs 1.05), Southern blue whiting, Puerto Deseado and shortfin squid.
- They **improve little or not at all** for shrimp, Rawson, Puerto Madryn, Caleta Olivia / Paula and whitemouth
  croaker: the error stays above that of an in-sample naive forecast (MASE above 1). Management decisions (area
  openings and closures, quotas), which the landings history cannot anticipate, probably weigh in.
- The website and the API publish, for each series, the model that did best in that evaluation, and says so when none beats the
  naive forecast.
- The **80 % interval** is also chosen per series: the model's own or one calibrated on observed errors, whichever
  has the lower *interval score* in an evaluation that never looks ahead. Across the 26 series, the median gap
  between measured coverage and 80 % drops from 6.9 to 4.5 points. Rawson, shrimp, Southern blue whiting and hoki
  stay around or below 55 %: they went through regime shifts that no interval anticipates.

## From model to production

The forecast does not live only inside the website: it is trained, versioned, served and monitored like a production
model, using free services: GitHub Actions, the Hugging Face Hub and Render.

```mermaid
flowchart LR
  A[GitHub Actions<br/>monthly] -->|new data| B[Retrain<br/>26 series]
  B -->|version YYYY.MM| C[(Registry<br/>Hugging Face Hub)]
  C --> D[FastAPI API<br/>Docker on Render]
  D --> E[Website on GitHub Pages]
  B --> F[Monitoring<br/>issued vs actual]
```

| Piece | Where | What it does |
|---|---|---|
| Training | [`datos.yml`](.github/workflows/datos.yml), monthly | Rebuilds the data, evaluates the three models on 26 series (total, 8 ports, 8 species and 9 fleets) and fits the one with the lowest MASE |
| Registry | [`ArielGiamportone/mararg-forecast`](https://huggingface.co/ArielGiamportone/mararg-forecast) | One model per series, a model card with the metrics, a tagged version (`v2026.11`) and the exact library versions |
| Serving | [Render](https://mararg-api-dogx.onrender.com/docs) ([`render.yaml`](render.yaml)) | FastAPI in Docker: `/health`, `/series`, `/forecast`, `/catalog`, `/docs`. Render rebuilds it when the code changes, and it loads each new registry version by itself (checked hourly) |
| Consumption | The website | Requests the forecast from the API and shows which version served it; if the API does not answer (the free plan sleeps when idle), it shows the forecast published in `web/datos` |
| Shared catalogue | [`catalogo.py`](src/mararg/catalogo.py), published with the model and at `/catalog` | One code per species, port and fleet (the series' own), with scientific name and FAO Alpha-3 code from the [official SSPyA list](https://magyp.gob.ar/sitio/areas/pesca_maritima/desembarques/_evolucion/Listado3.pdf) and ASFIS; `equivalencias.csv` maps it to other projects' identifiers |
| Monitoring | [`data/monitoreo/`](data/monitoreo) | Each monthly issue is stored and never rewritten; once the data arrives, it is compared with the actual value and with the seasonal naive forecast |

The rolling-origin evaluation tells how well the model *would have* done; monitoring tells how well it does with
forecasts issued before the data was known. The first issue is November 2026.

```bash
uv run mararg entrenar                                     # packages the model in build/modelo
MARARG_MODEL_DIR=build/modelo uv run uvicorn api.main:app  # the API locally, with that model
uv run mararg monitoreo                                    # stores the issue and compares with actuals
```

## The website

**[arielgiamportone.github.io/MarArg_Navigating_Data_public](https://arielgiamportone.github.io/MarArg_Navigating_Data_public/)**
(in Spanish): a static site on GitHub Pages ([`web/`](web)) that reads the JSON files in [`web/datos`](web/datos),
regenerated every month with `mararg web`, and asks the live API for the forecast (falling back to the published
one if the API is asleep). Pages: home, history 1989-today, ports, species, fleets, a catalogue of 575 vessels
(quota per species and holder from Disposición SSPyA 1/2026, AIS identity, length, tonnage and fishing hours), a
fishing-effort map of the Argentine fleet in the EEZ (0.1° cells, by gear), a shrimp season page, a monthly summary of what changed (generated with each update), seafood exports by species, price and destination (INDEC, since 2018), a satellite nowcast of monthly squid and shrimp landings from AIS fishing hours (evaluated out of sample),
a quota-versus-activity page (each vessel's and holder's hake quota against its fishing hours), a squid (Illex)
season page (cumulative landings against other years, squid jiggers inside and outside the EEZ,
map and forecast), «Milla 201» (fishing by every flag on
the high seas next to the EEZ, 38.5°S-47.5°S: hours by flag and month, vessels, gear and a map), forecasts, and data and method. Every
profile has its own link and CSV download, every chart its data table; light and dark mode, mobile-friendly.

The Streamlit app (mararg.streamlit.app) that came with the 2.x versions has been replaced by this website; that
address stays up and redirects here, so old links do not break.

## The data

| Period | Source | Detail |
|---|---|---|
| 1989-1999 | Ministry of Agriculture, Livestock and Fisheries, on [datos.gob.ar](https://datos.gob.ar/dataset/agroindustria-pesca---desembarques-capturas-maritimas) (CC BY 4.0) | Monthly, by port × fleet × species |
| 2000-2013 | Undersecretariat of Fisheries and Aquaculture, printed report *Evolución de los desembarques 2008-2013* (MAGyP, 2014; non-commercial reproduction with citation) | Yearly by species and total since 2000; monthly by species, port and fleet since 2008 (the same two-way tables as the website, except species × port). Read from the PDF text and checked against its own totals and against FAO. There is no port or fleet breakdown for 2000-2007: that gap is shown, not filled |
| 2014-today | [Undersecretariat of Fisheries and Aquaculture (SSPyA)](https://www.magyp.gob.ar/sitio/areas/pesca_maritima/desembarques/) | Yearly two-way tables: species × port, species × month, port × month, fleet × month, port × fleet and species × fleet |
| 2026 quotas | [Disposición SSPyA 1/2026](https://www.argentina.gob.ar/normativa/nacional/norma-422675/texto) | Individual transferable quotas per vessel: hake, hoki, toothfish, Southern blue whiting and scallop |
| 2020-today | [Global Fishing Watch](https://globalfishingwatch.org) (CC BY-NC 4.0) | Apparent fishing (AIS) by Argentine-flagged vessels in the EEZ: per vessel and month, and a 0.1° grid |
| 2018-today | [INDEC, foreign trade](https://comex.indec.gob.ar) | Exports by month, product (NCM) and destination country, in USD FOB and kg; seafood only |

```bash
uv run mararg datos                          # download what is missing and rebuild data/processed
uv run mararg datos --refrescar-desde 2025   # re-download 2025 onwards (the SSPyA revises recent figures)
```

- **Every table is checked when read** against its own "Total" row, and the six tables of each year add up to the
  same figure.
- **Port, fleet and species names are unified** across both sources. Species published by stock since 2020 (hake,
  anchovy, mackerel) are added up into the species, with the stock kept in a separate column.
- **The Ministry's 2010-2019 breakdown is not reliable.** Its yearly totals match the SSPyA's (2014-2018, less than
  0.02 % apart), but tonnages are shuffled across rows: it gives 45,000 t of shrimp in 2017 (SSPyA: 243,000 t),
  102,000 t landed in General Lavalle in 2015 or 41,000 t of grouper in 2018. Port, species and fleet therefore
  come from the SSPyA (2008-2013 from its printed report), and only the port coordinates are used from this file. The file also stops in
  mid-November 2019; the SSPyA has the full year.
- **Quota annexes are checked against their own totals.** In the hoki annex, per-vessel tonnes add up to 12,155 t
  while the stated total is 57,545 t (percentages do add up): it is published as is, with a note.
- **Vessels are matched** between the quota regulation and Global Fishing Watch by normalised name, the 20-character
  AIS truncation and MMSI: 151 of the 161 vessels with quota have identified activity.
- **The current month is left out of the calculations**, since the SSPyA publishes up to a cut-off day.
- A monthly workflow downloads the new tables, rebuilds the data, re-evaluates the models, regenerates the
  figures, retrains the published models (see above), refreshes the vessels' AIS activity and republishes the
  website.

`data/raw` keeps the sources as downloaded, with their hashes in `procedencia.json`. `data/processed` keeps the
clean datasets in Parquet.

## What changed since 2024

| | 2024 | Now |
|---|---|---|
| Data | 2010-2019, a CSV whose breakdown was shuffled across rows, undetected | 1989-2026 (ports and fleets without 2000-2007), downloaded from the source, cross-checked against a second source and rebuildable; vessels with quota and AIS activity |
| Website | — | Own site with port, species, fleet and vessel profiles, an effort map and downloads |
| Models | Regression, random forest and neural networks with a random split: R² between -0.18 and 0.02, i.e. they did not predict | Descriptive indicators and forecasting with time-based validation against the seasonal naive forecast |
| App | Pre-rendered maps (a 36 MB HTML file), a section with an unfinished model | Replaced by the website: maps computed on the fly, profiles with their own link, forecasts with their error |
| Code | A 76 MB notebook | `mararg` package, tests and CI |

The original repository remains private: it holds models and experiment logs that add nothing here.

## Integration with other projects

MarArg is part of the Fisheries Data Portal, a proposal in preparation, together with CFP Audit Intelligence
and Trawl Design Lab. [`portal.yaml`](portal.yaml) states the current version, which endpoints are stable and which
projects share codes with the common catalog; [`CHANGELOG.md`](CHANGELOG.md) says what changed (in Spanish). A
test checks both against the code.

## How to cite

Every GitHub release is archived on [Zenodo](https://zenodo.org) with its own DOI (plus a concept DOI that always
points to the latest one). The metadata live in [`CITATION.cff`](CITATION.cff) and [`.zenodo.json`](.zenodo.json);
GitHub shows the ready-made citation under "Cite this repository".

> Giamportone, A. L. (2027). *MarArg: plataforma de datos de la pesca marítima argentina, 1989-2026* (v2.4.0) [Software].
> Zenodo. https://doi.org/10.5281/zenodo.25898353

If you use the data, please also cite its sources: Ministerio de Agricultura, Ganadería y Pesca, on datos.gob.ar
(CC BY 4.0), and Subsecretaría de Pesca y Acuicultura.

---

<p align="center"><sub>Ariel Luján Giamportone · <a href="https://arielgiamportone.github.io">arielgiamportone.github.io</a> · Code MIT; data from its official sources, with attribution</sub></p>
