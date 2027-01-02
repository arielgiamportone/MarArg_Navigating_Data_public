# CLAUDE.md — MarArg

**Antes de hacer nada, y siempre después de una compactación del contexto:** lee
[`docs/memoria/ESTADO.md`](docs/memoria/ESTADO.md) y la última entrada de
[`docs/memoria/bitacora/`](docs/memoria/bitacora/). Si el resumen de la compactación contradice esos archivos,
mandan los archivos.

**Al cerrar cada bloque de trabajo** (PR fusionado, release, decisión de Ariel, frente que cambia):
1. añade una entrada a la bitácora del mes (solo se añade, nunca se reescribe);
2. deja `ESTADO.md` al día;
3. anota las decisiones de Ariel en [`docs/memoria/decisiones.md`](docs/memoria/decisiones.md);
4. todo en el mismo PR que el trabajo.

Los datos que haya que volver a consultar (IDs, URL, versiones, cifras verificadas) van a estos archivos o al
`CHANGELOG.md`, nunca solo al chat. Sin secretos. Protocolo: [`docs/memoria/README.md`](docs/memoria/README.md).

## Comandos

```bash
uv sync
uv run pytest -q
uv run mararg datos [--refrescar-desde AAAA] [--sin-descarga]
uv run mararg entrenar
uv run mararg monitoreo
uv run mararg web        # regenera los JSON de la web propia
MARARG_MODEL_DIR=build/modelo uv run uvicorn api.main:app
uv run streamlit run app/streamlit_app.py
```

La versión del paquete (`pyproject.toml`), `CITATION.cff` y `portal.yaml` se cambian juntas; ver `CHANGELOG.md`.
