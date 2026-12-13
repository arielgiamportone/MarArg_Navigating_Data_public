# Imagen de la API (Render, render.yaml): instala las mismas versiones que el entrenamiento (uv.lock) y sirve la API.
FROM python:3.12-slim
RUN pip install --no-cache-dir uv==0.11.32
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user PATH=/home/user/app/.venv/bin:$PATH UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
WORKDIR /home/user/app
COPY --chown=user pyproject.toml uv.lock README.md ./
COPY --chown=user src ./src
RUN uv sync --frozen --no-dev --group api
COPY --chown=user api ./api
ENV PORT=8000
EXPOSE 8000
# Render indica el puerto en PORT
CMD ["sh", "-c", "uvicorn api.main:app --host 0.0.0.0 --port $PORT"]
