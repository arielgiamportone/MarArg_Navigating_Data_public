"""Publica el modelo entrenado en el registro de Hugging Face y etiqueta la versión.

    python scripts/publicar_hf.py [build/modelo]

Necesita HF_TOKEN (token con permiso de escritura) en el entorno. La API de Render comprueba el registro cada hora y
carga la versión nueva sola.
"""
import json
import os
import sys
from pathlib import Path

from huggingface_hub import HfApi

RAIZ = Path(__file__).resolve().parents[1]
MODELO = os.environ.get("MARARG_MODEL_REPO", "ArielGiamportone/mararg-forecast")
COMMIT = os.environ.get("GITHUB_SHA", "local")[:7]


def publicar(carpeta: Path, api: HfApi) -> None:
    v = json.loads((carpeta / "version.json").read_text(encoding="utf-8"))
    api.create_repo(MODELO, repo_type="model", exist_ok=True)
    info = api.upload_folder(repo_id=MODELO, repo_type="model", folder_path=carpeta, delete_patterns=["modelos/*"],
                             commit_message=f"Modelo {v['version']} (datos hasta {v['datos_hasta']}, código {COMMIT})")
    etiqueta = f"v{v['version']}"
    if etiqueta not in {t.name for t in api.list_repo_refs(MODELO).tags}:
        api.create_tag(MODELO, tag=etiqueta, revision=info.oid)
    print(f"Publicado {MODELO}@{etiqueta}")


if __name__ == "__main__":
    publicar(Path(sys.argv[1] if len(sys.argv) > 1 else RAIZ / "build" / "modelo"), HfApi(token=os.environ["HF_TOKEN"]))
