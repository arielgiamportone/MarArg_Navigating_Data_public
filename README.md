<p align="center"><img src="assets/banner.webp" alt="MarArg: navegando datos. Desembarques de la pesca marítima argentina 2010-2026" width="100%"></p>

<p align="center">
<a href="https://arielgiamportone.github.io/MarArg_Navigating_Data_public/"><img src="https://img.shields.io/badge/web-MarArg-22d3ee?style=flat-square&labelColor=0b1120" alt="Web"></a>
<a href="https://github.com/arielgiamportone/MarArg_Navigating_Data_public/actions/workflows/ci.yml"><img src="https://github.com/arielgiamportone/MarArg_Navigating_Data_public/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
<img src="https://img.shields.io/badge/datos-1989--2026-22d3ee?style=flat-square&labelColor=0b1120" alt="Datos 1989-2026">
<a href="https://huggingface.co/ArielGiamportone/mararg-forecast"><img src="https://img.shields.io/badge/%F0%9F%A4%97%20modelo-mararg--forecast-22d3ee?style=flat-square&labelColor=0b1120" alt="Modelo en Hugging Face"></a>
<a href="https://doi.org/10.5281/zenodo.25898353"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.25898353.svg" alt="DOI 10.5281/zenodo.25898353"></a>
<img src="https://img.shields.io/badge/license-MIT-22d3ee?style=flat-square&labelColor=0b1120" alt="MIT">
</p>
<p align="center"><b>Español</b> · <a href="README.en.md">English</a></p>

# MarArg: navegando datos

**Los desembarques de la pesca marítima argentina, de 1989 a hoy, a partir de los datos oficiales y en forma
reproducible:** cuánto se descarga, en qué puertos, de qué especies y con qué flotas, qué buques tienen cuota y
dónde pescan, cómo cambia mes a mes y qué tan bien se puede pronosticar.

**[Abrir la web → arielgiamportone.github.io/MarArg_Navigating_Data_public](https://arielgiamportone.github.io/MarArg_Navigating_Data_public/)**

Es la versión pública y rehecha de MarArg, un proyecto de 2024 ([vídeo](https://youtu.be/RpGWN1O-cOw) ·
[artículo](https://www.linkedin.com/pulse/mararg-navegando-datos-ariel-luj%C3%A1n-giamportone-nqyhf/)).
Ver [qué cambió respecto de 2024](#qué-cambió-respecto-de-2024).

## Lo que muestra

<p align="center"><img src="assets/serie-total.webp" alt="Desembarques mensuales 2010-2026 con media móvil de 12 meses" width="100%"></p>

- **Entre 690.000 y 840.000 t al año** desde 2010, con los dos años más altos al final de la serie: 823.283 t en
  2024 y 835.826 t en 2025. Lejos del máximo histórico: 1.341.896 t en 1997, con la merluza hubbsi en 587.000 t.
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

- Los modelos **mejoran** al ingenuo en el total nacional (ETS, 1,09 frente a 1,30), Mar del Plata (SARIMA, 0,86
  frente a 1,51), la merluza hubbsi (ETS, 0,82 frente a 1,05), la polaca, Puerto Deseado y el calamar Illex.
- **Mejoran poco o nada** en el langostino, Rawson, Puerto Madryn, Caleta Olivia / Paula y la corvina: el error
  sigue por encima del de un pronóstico ingenuo dentro de la muestra (MASE mayor que 1). Probablemente pesan las
  decisiones de gestión (aperturas y cierres de zonas, cupos), que la historia de los desembarques no anticipa.
- La web y la API publican en cada serie el modelo que mejor resultó en esa evaluación, y avisa cuando ninguno supera al
  ingenuo.
- El **intervalo del 80 %** también se elige por serie: el del modelo o uno calibrado con los errores observados,
  el que tenga menor *interval score* en una evaluación que no mira el futuro. En las 26 series, la distancia
  mediana entre la cobertura medida y el 80 % baja de 6,9 a 4,5 puntos. Rawson, el langostino, la polaca y la
  merluza de cola siguen cerca o por debajo del 55 %: tuvieron cambios de régimen que ningún intervalo anticipa.

## Del modelo a producción

El pronóstico no vive solo dentro de la web: se entrena, se versiona, se sirve y se vigila como un modelo en
producción, con servicios gratuitos: GitHub Actions, el Hub de Hugging Face y Render.

```mermaid
flowchart LR
  A[GitHub Actions<br/>cada mes] -->|datos nuevos| B[Reentrenar<br/>26 series]
  B -->|versión AAAA.MM| C[(Registro<br/>Hugging Face Hub)]
  C --> D[API FastAPI<br/>Docker en Render]
  D --> E[Web en GitHub Pages]
  B --> F[Monitoreo<br/>emitido vs observado]
```

| Pieza | Dónde | Qué hace |
|---|---|---|
| Entrenamiento | [`datos.yml`](.github/workflows/datos.yml), cada mes | Reconstruye los datos, evalúa los tres modelos en 26 series (total, 8 puertos, 8 especies y 9 flotas) y ajusta el de menor MASE |
| Registro | [`ArielGiamportone/mararg-forecast`](https://huggingface.co/ArielGiamportone/mararg-forecast) | Un modelo por serie, ficha del modelo con las métricas, versión etiquetada (`v2026.11`) y versiones exactas de las librerías |
| Servicio | [Render](https://mararg-api-dogx.onrender.com/docs) ([`render.yaml`](render.yaml)) | API FastAPI en Docker: `/health`, `/series`, `/forecast`, `/catalog`, `/docs`. Render la reconstruye al cambiar el código y ella misma carga cada versión nueva del registro (lo comprueba cada hora) |
| Consumo | La web | Pide el pronóstico a la API y dice qué versión lo sirvió; si la API no responde (el plan gratuito se duerme sin uso), muestra el pronóstico publicado en `web/datos` |
| Catálogo común | [`catalogo.py`](src/mararg/catalogo.py), publicado con el modelo y en `/catalog` | Un código por especie, puerto y flota (el de las series), con nombre científico y código Alfa-3 FAO del [listado oficial de la SSPyA](https://magyp.gob.ar/sitio/areas/pesca_maritima/desembarques/_evolucion/Listado3.pdf) y la lista ASFIS; `equivalencias.csv` lo traduce a los identificadores de otros proyectos |
| Monitoreo | [`data/monitoreo/`](data/monitoreo) | Cada emisión mensual se guarda sin reescribirse y, cuando llega el dato, se compara con lo observado y con el ingenuo estacional |

La evaluación con origen móvil dice cuánto *habría* acertado el modelo; el monitoreo dice cuánto acierta con
pronósticos emitidos antes de conocer el dato. La primera emisión es la de noviembre de 2026.

```bash
uv run mararg entrenar                                     # empaqueta el modelo en build/modelo
MARARG_MODEL_DIR=build/modelo uv run uvicorn api.main:app  # la API en local, con ese modelo
uv run mararg monitoreo                                    # guarda la emisión y compara con lo observado
```

## La web

**[arielgiamportone.github.io/MarArg_Navigating_Data_public](https://arielgiamportone.github.io/MarArg_Navigating_Data_public/)**:
sitio estático en GitHub Pages ([`web/`](web)) que lee los JSON de [`web/datos`](web/datos), regenerados cada mes
con `mararg web`, y pide el pronóstico a la API en vivo (si está dormida, usa el publicado). No depende de que
ningún servicio esté despierto.

| Sección | Qué tiene |
|---|---|
| Inicio | Indicadores, serie mensual con pronóstico, serie anual 1989-hoy y mapa de puertos |
| Historia | Cualquier especie, puerto o flota año por año desde 1989, con los huecos marcados, y el ranking de cada año |
| Puertos, especies, flotas | Ficha de cada uno: serie, estacionalidad, rankings cruzados, concentración (HHI), stocks, nombre científico y código FAO, cuota y proyectos relacionados |
| Buques | Catálogo de 575 buques: cuota por especie y titular (Disposición SSPyA 1/2026), identidad AIS, eslora, arqueo y horas de pesca; concentración de la cuota de merluza por titular |
| Mapa de esfuerzo | Horas de pesca aparente de la flota argentina en la ZEE, en celdas de 0,1°, por arte y año |
| Calamar | La temporada de Illex: desembarque acumulado frente a otros años, poteros dentro y fuera de la ZEE, mapa y pronóstico |
| Temporada de langostino | Cómo viene la pesquería: acumulado frente a otros años, puertos, flotas, horas en el mar, estimación satelital y exportaciones |
| Resumen del mes | Lo que cambió en el último mes completo, en frases cortas, generado con cada actualización; también por RSS |
| Exportaciones | Qué se exporta del mar, a qué precio (USD por kg) y a qué países, por especie (INDEC, desde 2018) |
| Estimación satelital | En las fichas de calamar y langostino: el desembarque del mes estimado con las horas de pesca AIS, evaluado frente al dato oficial |
| Cuota y actividad | La cuota de merluza de cada buque y titular frente a sus horas de pesca; buques con cuota sin pesca en el año |
| Milla 201 | La pesca de todas las banderas en la alta mar junto a la ZEE (38,5°S-47,5°S): horas por bandera y mes, buques, artes y mapa |
| Pronóstico | Las 26 series, con el error de cada modelo y la cobertura real del intervalo |
| Datos y método | Fuentes, licencias, descargas, inconsistencias encontradas en las fuentes, cómo citar |

Cada ficha tiene enlace propio y descarga en CSV, y cada gráfico su tabla de datos; modo claro y oscuro, y uso
en el celular.

```bash
uv run mararg web                       # regenera web/datos
python3 -m http.server -d web 8000      # la web en local
```

La app de Streamlit (mararg.streamlit.app) que acompañó a las versiones 2.x quedó reemplazada por esta web; esa
dirección sigue activa y redirige aquí, para que los enlaces viejos no se rompan.

## Los datos

| Periodo | Fuente | Detalle |
|---|---|---|
| 1989-1999 | Ministerio de Agricultura, Ganadería y Pesca, en [datos.gob.ar](https://datos.gob.ar/dataset/agroindustria-pesca---desembarques-capturas-maritimas) (CC BY 4.0) | Mensual, por puerto × flota × especie |
| 2000-2013 | Subsecretaría de Pesca y Acuicultura, informe impreso *Evolución de los desembarques 2008-2013* (MAGyP, 2014; reproducción no comercial con cita) | Anual por especie y total desde 2000; mensual por especie, puerto y flota desde 2008 (los mismos cruces que el sitio, salvo especie × puerto). Leído del texto del PDF y controlado contra sus propios totales y contra la FAO. Por puerto y flota no hay dato de 2000-2007: ese hueco se muestra, no se rellena |
| 2014-hoy | [Subsecretaría de Pesca y Acuicultura](https://www.magyp.gob.ar/sitio/areas/pesca_maritima/desembarques/) | Tablas anuales de dos dimensiones: especie × puerto, especie × mes, puerto × mes, flota × mes, puerto × flota y especie × flota |
| Cuotas 2026 | [Disposición SSPyA 1/2026](https://www.argentina.gob.ar/normativa/nacional/norma-422675/texto) | CITC por buque de merluza hubbsi, merluza de cola, merluza negra, polaca y vieira |
| 2020-hoy | [Global Fishing Watch](https://globalfishingwatch.org) (CC BY-NC 4.0) | Pesca aparente (AIS) de buques de bandera argentina en la ZEE: por buque y mes, y grilla de 0,1° |
| 2018-hoy | [INDEC, comercio exterior](https://comex.indec.gob.ar) | Exportaciones por mes, producto (NCM) y país de destino, en USD FOB y kg; solo pescados y mariscos |

```bash
uv run mararg datos                          # descarga lo que falta y reconstruye data/processed
uv run mararg datos --refrescar-desde 2025   # vuelve a bajar 2025 en adelante (la SSPyA corrige cifras recientes)
```

- **Cada tabla se comprueba al leerla** contra su fila «Total», y los seis cruces de cada año suman lo mismo.
- **Nombres unificados** de puertos, flotas y especies entre las dos fuentes. Las especies que desde 2020 se
  publican por stock (merluza, anchoíta, caballa) se suman en la especie, y el stock queda en otra columna.
- **El desglose 2010-2019 del Ministerio no es confiable.** Sus totales anuales coinciden con los de la
  Subsecretaría (2014-2018, menos de 0,02 % de diferencia), pero las toneladas están cruzadas entre filas: da
  45.000 t de langostino en 2017 (la Subsecretaría, 243.000 t), 102.000 t en General Lavalle en 2015 o 41.000 t
  de mero en 2018. Por eso puerto, especie y flota salen de la Subsecretaría (2008-2013, de su informe impreso), y de
  este archivo solo se usan las coordenadas de los puertos. El archivo, además, corta 2019 a mitad de noviembre; la Subsecretaría trae el año completo.
- **Los anexos de cuotas se controlan contra sus propios totales.** En el de merluza de cola las toneladas por
  buque suman 12.155 t y el total declarado es 57.545 t (los porcentajes sí cierran): se publica tal cual, con la
  observación.
- **El cruce de buques** entre la norma de cuotas y Global Fishing Watch se hace por nombre normalizado, el corte
  de 20 caracteres del AIS y el MMSI: 151 de los 161 buques con cuota tienen actividad identificada.
- **El mes en curso no entra en los cálculos**, porque la SSPyA publica hasta el día de corte.
- Un workflow mensual baja las tablas nuevas, reconstruye los datos, vuelve a evaluar los modelos, regenera las
  figuras, reentrena los modelos publicados (ver arriba), actualiza la actividad AIS de los buques y vuelve a
  publicar la web.

`data/raw` guarda las fuentes tal como se descargaron, con su hash en `procedencia.json`. `data/processed` guarda
los conjuntos limpios en Parquet.

## Qué cambió respecto de 2024

| | 2024 | Ahora |
|---|---|---|
| Datos | 2010-2019, un CSV con el desglose cruzado entre filas sin detectar | 1989-2026 (puertos y flotas sin 2000-2007), descargados de la fuente, controlados contra otra fuente y reconstruibles; buques con cuota y actividad AIS |
| Web | — | Sitio propio con fichas de puertos, especies, flotas y buques, mapa de esfuerzo y descargas |
| Modelos | Regresión, bosque aleatorio y redes con partición aleatoria: R² entre -0,18 y 0,02, es decir, no predecían | Indicadores descriptivos y pronóstico con validación temporal contra el ingenuo estacional |
| App | Mapas pregenerados (un HTML de 36 MB), una sección con el modelo sin terminar | Reemplazada por la web: mapas calculados al vuelo, fichas con enlace propio, pronóstico con su error |
| Código | Notebook de 76 MB | Paquete `mararg`, pruebas y CI |

El repo original sigue siendo privado: contiene modelos y registros de experimentos que no aportan aquí.

## Integración con otros proyectos

MarArg forma parte del Portal de datos pesqueros, una propuesta en preparación, junto con CFP Audit
Intelligence y Trawl Design Lab. [`portal.yaml`](portal.yaml) dice qué versión hay, qué endpoints son estables y con qué
proyectos se cruzan los códigos del catálogo común; [`CHANGELOG.md`](CHANGELOG.md) dice qué cambió. Una prueba
comprueba que ambos coinciden con el código.

## Cómo citar

Cada versión publicada en GitHub se archiva en [Zenodo](https://zenodo.org) con un DOI propio (y un DOI conceptual
que apunta siempre a la última). Los metadatos están en [`CITATION.cff`](CITATION.cff) y [`.zenodo.json`](.zenodo.json);
GitHub ofrece la cita lista en «Cite this repository».

> Giamportone, A. L. (2027). *MarArg: plataforma de datos de la pesca marítima argentina, 1989-2026* (v2.4.0) [Software].
> Zenodo. https://doi.org/10.5281/zenodo.25898353

Si usás los datos, citá también sus fuentes: Ministerio de Agricultura, Ganadería y Pesca, en datos.gob.ar
(CC BY 4.0), y Subsecretaría de Pesca y Acuicultura.

## Estructura

```
src/mararg/   sspya.py (lector de tablas) · normalizar.py · fuentes.py · construir.py · indicadores.py · pronostico.py
              registro.py (entrenar y empaquetar) · monitoreo.py
api/          main.py (FastAPI) · Dockerfile (desplegada en Render con render.yaml)
web/          index.html · css/ · js/ · datos/ (JSON de `mararg web`)
app/          streamlit_app.py (solo redirige mararg.streamlit.app a la web)
data/         raw/ (fuentes) · processed/ (Parquet, evaluacion.csv, procedencia.json)
scripts/      evaluar.py · figuras.py · figura_banner.py
tests/        lector, nombres, datos y pronóstico
```

---

<p align="center"><sub>Ariel Luján Giamportone · <a href="https://arielgiamportone.github.io">arielgiamportone.github.io</a> · Código MIT; datos de sus fuentes oficiales, con atribución</sub></p>
