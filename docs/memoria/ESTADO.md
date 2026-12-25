# Estado de MarArg

> **Actualizado: 2026-12-25.** Foto de hoy. Lo que deja de ser cierto se mueve a la bitácora. Si un resumen de
> compactación contradice este archivo, manda este archivo. Detalle técnico de la versión 2.x: `CHANGELOG.md`.

## Qué es

Desembarques de la pesca marítima argentina con datos oficiales reproducibles, indicadores por puerto, especie y flota,
pronóstico mensual evaluado contra el ingenuo estacional y un circuito MLOps con servicios gratuitos. Pieza del Portal
de datos pesqueros (repo privado `arielgiamportone/portal-datos-pesqueros`, propuesta **en preparación**, no
presentada a la UTN). MarArg es la única fuente de desembarques, exportaciones y pronósticos del portal.

## Piezas en producción

| Pieza | Dónde |
|---|---|
| Web propia (GitHub Pages, `web/`, workflow `web.yml`) | https://arielgiamportone.github.io/MarArg_Navigating_Data_public/ |
| App Streamlit | https://mararg.streamlit.app |
| API (Render, `render.yaml`, servicio `mararg-api-dogx`) | https://mararg-api-dogx.onrender.com/docs · API 1.2.0 |
| Registro de modelos | https://huggingface.co/ArielGiamportone/mararg-forecast (versión `vAAAA.MM`) |
| Reentreno y datos | `datos.yml`, día 9 de cada mes; publica en el Hub con el secreto `HF_TOKEN` |
| Manifiesto del portal | `portal.yaml` (versión 2.1.0, DOI `null` hasta que Zenodo archive la release) |

Render: workspace `tea-d3nlqmer433s73bkn0rg`, blueprint `exs-dcf6cb7f3r2c73fsf0m0`, servicio
`srv-dcf6ceo473hc739jprr0`.

## Versión y cambios sin publicar

- Última versión: **2.1.0** (2026-12-13).
- Sin publicar (PR #5): web propia; desembarques 1989-1999 y serie anual 1989-hoy; catálogo de buques (cuotas CITC
  2026 y actividad AIS de Global Fishing Watch, secreto `GFW_API_KEY`); **corrección del desglose 2010-2019** (venía
  cruzado entre filas en el archivo del MAGyP): puertos, especies y flotas desde 2014 con la SSPyA, 2010-2013 solo
  total, 2019 completo sin imputación; modelos y evaluación recalculados.

## Pendientes

1. Release y DOI de Zenodo; completar `doi` en `portal.yaml` y `CITATION.cff`.
2. Avisar al repo del perfil (`cv-perfil-profesional`) cuando cambie algo visible: la ficha de la web personal
   (`/proyectos/mararg/`) todavía describe la serie 2010-2026, la imputación de 2019 y 26 series; hay que rehacerla
   con la web propia, el histórico 1989 y el catálogo de buques.
3. Monitoreo: primera emisión 2026-11; el error real aparece con los datos de diciembre (corrida del 9 de enero).

## Reglas

- La API gratuita no se mantiene despierta: las 750 h gratuitas del workspace de Render se comparten con
  `trawl-design-lab-api`.
- Versiones de librerías fijadas en `uv.lock` y Python 3.12: la API no carga un modelo entrenado con otras.
- Secretos solo como secretos de GitHub o Render (`HF_TOKEN`, `GFW_API_KEY`); nunca en el repo ni en el chat.
- Commits con `arielgiamportone <72769815+arielgiamportone@users.noreply.github.com>`, sin identificador de modelo.
- El repo original `MarArg_Navigating_Data` es privado; la clave de Azure sigue en su historial (el recurso ya no
  existe); reescribirlo solo con confirmación expresa de Ariel.
