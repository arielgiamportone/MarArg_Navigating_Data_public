<p align="center"><img src="assets/banner.webp" alt="MarArg: navegando datos. Desembarques de la pesca marítima argentina 2010-2026" width="100%"></p>

<p align="center">
<a href="https://mararg.streamlit.app"><img src="https://static.streamlit.io/badges/streamlit_badge_black_white.svg" alt="App en vivo"></a>
<a href="https://github.com/arielgiamportone/MarArg_Navigating_Data_public/actions/workflows/ci.yml"><img src="https://github.com/arielgiamportone/MarArg_Navigating_Data_public/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
<img src="https://img.shields.io/badge/datos-2010--2026-22d3ee?style=flat-square&labelColor=0b1120" alt="Datos 2010-2026">
<a href="https://huggingface.co/ArielGiamportone/mararg-forecast"><img src="https://img.shields.io/badge/%F0%9F%A4%97%20modelo-mararg--forecast-22d3ee?style=flat-square&labelColor=0b1120" alt="Modelo en Hugging Face"></a>
<img src="https://img.shields.io/badge/license-MIT-22d3ee?style=flat-square&labelColor=0b1120" alt="MIT">
</p>
<p align="center"><b>Español</b> · <a href="README.en.md">English</a></p>

# MarArg: navegando datos

**Los desembarques de la pesca marítima argentina, de 2010 a hoy, a partir de los datos oficiales y en forma
reproducible:** cuánto se descarga, en qué puertos, de qué especies y con qué flotas, cómo cambia mes a mes y qué
tan bien se puede pronosticar.

Es la versión pública y rehecha de MarArg, un proyecto de 2024 ([vídeo](https://youtu.be/RpGWN1O-cOw) ·
[artículo](https://www.linkedin.com/pulse/mararg-navegando-datos-ariel-luj%C3%A1n-giamportone-nqyhf/)).
Ver [qué cambió respecto de 2024](#qué-cambió-respecto-de-2024).

## Lo que muestra

<p align="center"><img src="assets/serie-total.webp" alt="Desembarques mensuales 2010-2026 con media móvil de 12 meses" width="100%"></p>

- **Entre 690.000 y 840.000 t al año** desde 2010, con los dos años más altos al final de la serie: 823.283 t en
  2024 y 835.826 t en 2025.
- **Tres especies suman casi nueve de cada diez toneladas** en los últimos 12 meses: merluza hubbsi (40 %),
  langostino (25 %) y calamar Illex (22 %).
- **Mar del Plata descarga el 40 %** del país, seguido de Puerto Madryn (22 %) y Rawson (11 %). Hay puertos
  casi monoespecíficos: en 2025, el 98 % de lo descargado en Rawson fue langostino.

<p align="center"><img src="assets/puertos.webp" alt="Diez primeros puertos en los últimos 12 meses y su variación interanual" width="100%"></p>

## Pronóstico, con su error a la vista

Cada serie se pronostica a 12 meses con tres modelos y se evalúa con **origen móvil**: se entrena hasta un mes, se
pronostican los 12 siguientes y se repite en 36 orígenes. La métrica es el **MASE**: si el modelo no queda por
debajo del ingenuo estacional («el mismo mes del año anterior»), no aporta nada.

<p align="center"><img src="assets/pronostico.webp" alt="MASE de tres modelos en once series" width="100%"></p>

El resultado es mixto y se publica tal cual:

- Los modelos **mejoran** al ingenuo en el total nacional (ETS, 1,05 frente a 1,26), Mar del Plata (SARIMA, 0,61
  frente a 0,94), Puerto Deseado, el calamar Illex y la polaca.
- **Empatan o pierden** en la merluza hubbsi, el langostino, Rawson, Puerto Madryn, Caleta Olivia / Paula y la
  corvina. En la merluza y el langostino, el mejor pronóstico sigue siendo el mismo mes del año anterior.
  Probablemente pesan las decisiones de gestión (aperturas y cierres de zonas, cupos), que la historia de los
  desembarques no anticipa.
- La app elige en cada serie el modelo que mejor resultó en esa evaluación, y avisa cuando ninguno supera al
  ingenuo.
- El **intervalo del 80 %** también se elige por serie: el del modelo o uno calibrado con los errores observados,
  el que tenga menor *interval score* en una evaluación que no mira el futuro. En las 17 series con historia
  suficiente, la distancia mediana entre la cobertura medida y el 80 % baja de 15 a 9 puntos. Puerto Madryn, la
  polaca y el langostino siguen por debajo del 60 %: tuvieron cambios de régimen que ningún intervalo anticipa.

## Del modelo a producción

El pronóstico no vive solo dentro de la app: se entrena, se versiona, se sirve y se vigila como un modelo en
producción, con servicios gratuitos: GitHub Actions, el Hub de Hugging Face y Render.

```mermaid
flowchart LR
  A[GitHub Actions<br/>cada mes] -->|datos nuevos| B[Reentrenar<br/>26 series]
  B -->|versión AAAA.MM| C[(Registro<br/>Hugging Face Hub)]
  C --> D[API FastAPI<br/>Docker en Render]
  D --> E[App Streamlit]
  B --> F[Monitoreo<br/>emitido vs observado]
```

| Pieza | Dónde | Qué hace |
|---|---|---|
| Entrenamiento | [`datos.yml`](.github/workflows/datos.yml), cada mes | Reconstruye los datos, evalúa los tres modelos en 26 series (total, 8 puertos, 8 especies y 9 flotas) y ajusta el de menor MASE |
| Registro | [`ArielGiamportone/mararg-forecast`](https://huggingface.co/ArielGiamportone/mararg-forecast) | Un modelo por serie, ficha del modelo con las métricas, versión etiquetada (`v2026.11`) y versiones exactas de las librerías |
| Servicio | [Render](https://mararg-api-dogx.onrender.com/docs) ([`render.yaml`](render.yaml)) | API FastAPI en Docker: `/health`, `/series`, `/forecast`, `/catalog`, `/docs`. Render la reconstruye al cambiar el código y ella misma carga cada versión nueva del registro (lo comprueba cada hora) |
| Consumo | La app | Pide el pronóstico a la API y dice qué versión lo sirvió; si la API no responde (el plan gratuito se duerme sin uso), lo calcula ella misma |
| Catálogo común | [`catalogo.py`](src/mararg/catalogo.py), publicado con el modelo y en `/catalog` | Un código por especie, puerto y flota (el de las series), con nombre científico y código Alfa-3 FAO del [listado oficial de la SSPyA](https://magyp.gob.ar/sitio/areas/pesca_maritima/desembarques/_evolucion/Listado3.pdf) y la lista ASFIS; `equivalencias.csv` lo traduce a los identificadores de otros proyectos |
| Monitoreo | [`data/monitoreo/`](data/monitoreo) | Cada emisión mensual se guarda sin reescribirse y, cuando llega el dato, se compara con lo observado y con el ingenuo estacional |

La evaluación con origen móvil dice cuánto *habría* acertado el modelo; el monitoreo dice cuánto acierta con
pronósticos emitidos antes de conocer el dato. La primera emisión es la de noviembre de 2026.

```bash
uv run mararg entrenar                                     # empaqueta el modelo en build/modelo
MARARG_MODEL_DIR=build/modelo uv run uvicorn api.main:app  # la API en local, con ese modelo
uv run mararg monitoreo                                    # guarda la emisión y compara con lo observado
```

## La app

**[Abrir la app → mararg.streamlit.app](https://mararg.streamlit.app)**

Cinco secciones: panorama nacional con mapa, ficha por puerto (evolución, estacionalidad, dependencia de una
especie con el índice HHI y flotas que descargan), especies y flotas, pronóstico con su evaluación, y datos y
método (con descarga en CSV).

```bash
uv sync
uv run streamlit run app/streamlit_app.py
```

## Los datos

| Periodo | Fuente | Detalle |
|---|---|---|
| 2010-2019 | Ministerio de Agricultura, Ganadería y Pesca, en [datos.gob.ar](https://datos.gob.ar/dataset/agroindustria-pesca---desembarques-capturas-maritimas) (CC BY 4.0) | Mensual, por puerto × flota × especie |
| 2020-hoy | [Subsecretaría de Pesca y Acuicultura](https://www.magyp.gob.ar/sitio/areas/pesca_maritima/desembarques/) | Tablas anuales de dos dimensiones: especie × puerto, especie × mes, puerto × mes, flota × mes, puerto × flota y especie × flota |

```bash
uv run mararg datos                          # descarga lo que falta y reconstruye data/processed
uv run mararg datos --refrescar-desde 2025   # vuelve a bajar 2025 en adelante (la SSPyA corrige cifras recientes)
```

- **Cada tabla se comprueba al leerla** contra su fila «Total», y los seis cruces de cada año suman lo mismo.
- **Nombres unificados** de puertos, flotas y especies entre las dos fuentes. Las especies que desde 2020 se
  publican por stock (merluza, anchoíta, caballa) se suman en la especie, y el stock queda en otra columna.
- **2019 está incompleto en la fuente:** noviembre corta a mitad de mes y no hay diciembre. Para las series se
  estiman con el mismo mes de 2018 escalado por la variación enero-octubre. El total resultante (771.554 t) queda
  a un 1,3 % del oficial (781.336 t).
- **Las flotas no se clasifican igual en las dos fuentes** (por ejemplo, «Rada o ría» pasa de unas 300.000 t al
  año a unas 45.000 t en 2020): antes y después de 2020 son series distintas, y se modelan solo desde 2020.
- **El mes en curso no entra en los cálculos**, porque la SSPyA publica hasta el día de corte.
- Un workflow mensual baja las tablas nuevas, reconstruye los datos, vuelve a evaluar los modelos y regenera las
  figuras (y reentrena los modelos publicados, ver arriba).

`data/raw` guarda las fuentes tal como se descargaron, con su hash en `procedencia.json`. `data/processed` guarda
los conjuntos limpios en Parquet.

## Qué cambió respecto de 2024

| | 2024 | Ahora |
|---|---|---|
| Datos | 2010-2019, un CSV ya limpio | 2010-2026, descargados de la fuente y reconstruibles |
| Modelos | Regresión, bosque aleatorio y redes con partición aleatoria: R² entre -0,18 y 0,02, es decir, no predecían | Indicadores descriptivos y pronóstico con validación temporal contra el ingenuo estacional |
| App | Mapas pregenerados (un HTML de 36 MB), una sección con el modelo sin terminar | Mapa calculado al vuelo, ficha por puerto, pronóstico con su error |
| Código | Notebook de 76 MB | Paquete `mararg`, pruebas y CI |

El repo original sigue siendo privado: contiene modelos y registros de experimentos que no aportan aquí.

## Integración con otros proyectos

MarArg forma parte del Portal de datos pesqueros que se propone a la UTN, junto con CFP Audit Intelligence y
Trawl Design Lab. [`portal.yaml`](portal.yaml) dice qué versión hay, qué endpoints son estables y con qué
proyectos se cruzan los códigos del catálogo común; [`CHANGELOG.md`](CHANGELOG.md) dice qué cambió. Una prueba
comprueba que ambos coinciden con el código.

## Cómo citar

Cada versión publicada en GitHub se archiva en [Zenodo](https://zenodo.org) con un DOI propio (y un DOI conceptual
que apunta siempre a la última). Los metadatos están en [`CITATION.cff`](CITATION.cff) y [`.zenodo.json`](.zenodo.json);
GitHub ofrece la cita lista en «Cite this repository».

> Giamportone, A. L. (2026). *MarArg: desembarques de la pesca marítima argentina 2010-2026* (v2.1.0) [Software].
> Zenodo.

Si usás los datos, citá también sus fuentes: Ministerio de Agricultura, Ganadería y Pesca, en datos.gob.ar
(CC BY 4.0), y Subsecretaría de Pesca y Acuicultura.

## Estructura

```
src/mararg/   sspya.py (lector de tablas) · normalizar.py · fuentes.py · construir.py · indicadores.py · pronostico.py
              registro.py (entrenar y empaquetar) · monitoreo.py
api/          main.py (FastAPI) · Dockerfile (desplegada en Render con render.yaml)
app/          streamlit_app.py
data/         raw/ (fuentes) · processed/ (Parquet, evaluacion.csv, procedencia.json)
scripts/      evaluar.py · figuras.py · figura_banner.py
tests/        lector, nombres, datos y pronóstico
```

---

<p align="center"><sub>Ariel Luján Giamportone · <a href="https://arielgiamportone.github.io">arielgiamportone.github.io</a> · Código MIT; datos de sus fuentes oficiales, con atribución</sub></p>
