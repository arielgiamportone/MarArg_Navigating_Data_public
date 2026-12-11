"""Publica en Hugging Face: el modelo entrenado en el registro, o el código de la API en el Space.

    python scripts/publicar_hf.py modelo [build/modelo]   sube la carpeta al repo de modelos y etiqueta la versión
    python scripts/publicar_hf.py api                     sube Dockerfile, README, pyproject, uv.lock, src y api al Space

Necesita HF_TOKEN (token con permiso de escritura) en el entorno.
"""
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

from huggingface_hub import HfApi

RAIZ = Path(__file__).resolve().parents[1]
MODELO = os.environ.get("MARARG_MODEL_REPO", "ArielGiamportone/mararg-forecast")
SPACE = os.environ.get("MARARG_SPACE", "ArielGiamportone/mararg-api")
COMMIT = os.environ.get("GITHUB_SHA", "local")[:7]


def modelo(carpeta: Path, api: HfApi) -> None:
    v = json.loads((carpeta / "version.json").read_text(encoding="utf-8"))
    api.create_repo(MODELO, repo_type="model", exist_ok=True)
    info = api.upload_folder(repo_id=MODELO, repo_type="model", folder_path=carpeta, delete_patterns=["modelos/*"],
                             commit_message=f"Modelo {v['version']} (datos hasta {v['datos_hasta']}, código {COMMIT})")
    etiqueta = f"v{v['version']}"
    if etiqueta not in {t.name for t in api.list_repo_refs(MODELO).tags}:
        api.create_tag(MODELO, tag=etiqueta, revision=info.oid)
    print(f"Publicado {MODELO}@{etiqueta}")
    try:  # el Space carga el modelo al arrancar: se reinicia para que tome la versión nueva
        api.restart_space(SPACE)
        print(f"Reiniciado {SPACE}")
    except Exception as e:
        print(f"No se pudo reiniciar {SPACE}: {e}")


def space(api: HfApi) -> None:
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        for f in ("pyproject.toml", "uv.lock"):
            shutil.copy(RAIZ / f, t / f)
        shutil.copy(RAIZ / "api" / "Dockerfile", t / "Dockerfile")
        shutil.copy(RAIZ / "api" / "README.md", t / "README.md")
        shutil.copytree(RAIZ / "src", t / "src", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(RAIZ / "api", t / "api", ignore=shutil.ignore_patterns("__pycache__", "Dockerfile", "README.md"))
        api.create_repo(SPACE, repo_type="space", space_sdk="docker", exist_ok=True)
        api.upload_folder(repo_id=SPACE, repo_type="space", folder_path=t, delete_patterns=["src/**", "api/**"],
                          commit_message=f"Despliegue desde GitHub ({COMMIT})")
    print(f"Desplegado {SPACE}")


if __name__ == "__main__":
    hf = HfApi(token=os.environ["HF_TOKEN"])
    if sys.argv[1] == "modelo":
        modelo(Path(sys.argv[2] if len(sys.argv) > 2 else RAIZ / "build" / "modelo"), hf)
    elif sys.argv[1] == "api":
        space(hf)
    else:
        sys.exit(__doc__)
