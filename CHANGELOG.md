# Cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/); versiones según
[SemVer](https://semver.org/lang/es/). La versión del paquete (`pyproject.toml`), la de `CITATION.cff` y la de
`portal.yaml` se cambian juntas. La API tiene su propia versión (`api/main.py`), que sube de mayor solo si un
endpoint estable cambia de forma incompatible. Las actualizaciones mensuales de datos y modelos no cambian la
versión: se identifican por `datos_hasta` y el commit que devuelve `/health`.

## [Sin publicar]

### Añadido
- `portal.yaml`: manifiesto que leen el Portal de datos pesqueros y los demás proyectos (versión, estado,
  interfaces, relaciones). Una prueba comprueba que coincide con el código.
- Este registro de cambios.

## [2.1.0] - 2026-12-13

### Añadido
- Metadatos para archivar cada release en Zenodo con DOI (`.zenodo.json`); `CITATION.cff` con las fuentes de
  datos como referencias; sección «Cómo citar».
- Catálogo común de especies (nombre científico y código Alfa-3 de la FAO), puertos y flotas, con
  equivalencias hacia Trawl Design Lab y CFP Audit Intelligence. Endpoint `/catalog` (API 1.2.0).

### Cambiado
- El intervalo del 80 % se calibra con el origen móvil y se elige por serie (cobertura medida, no supuesta).
- La API corre en Render (`mararg-api-dogx`) en lugar de un Space de Hugging Face.

## [2.0.0] - 2026-12-11

### Añadido
- Datos oficiales 2010-2026 reproducibles desde las fuentes, indicadores y pronóstico a 12 meses con
  validación temporal (MASE frente al ingenuo estacional).
- Circuito MLOps: actualización y reentreno mensual en GitHub Actions, registro de modelos en Hugging Face,
  API FastAPI y monitoreo del error frente a lo observado.
- App en Streamlit Community Cloud.

### Eliminado
- El proyecto académico original (2010-2019, cuadernos y modelos serializados) queda en el historial.

[Sin publicar]: https://github.com/arielgiamportone/MarArg_Navigating_Data_public/compare/v2.1.0...HEAD
[2.1.0]: https://github.com/arielgiamportone/MarArg_Navigating_Data_public/releases/tag/v2.1.0
[2.0.0]: https://github.com/arielgiamportone/MarArg_Navigating_Data_public/commit/020fed3
