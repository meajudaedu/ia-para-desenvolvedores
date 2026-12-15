"""O webhook do portal, o mesmo do capítulo 16, no banco da central.

    export AURORA_WEBHOOK_SEGREDO=... AURORA_TRIAGEM_TOKEN=...
    uv run uvicorn --factory p4.api:do_ambiente --port 8040
"""
import os
from pathlib import Path

from cap16.api import criar_app

from .banco import abrir
from .montagem import criar_cascata


def do_ambiente():
    caminho = Path(os.environ.get("AURORA_P4_BANCO",
                                  "trabalho/central.sqlite"))
    caminho.parent.mkdir(exist_ok=True)
    abrir(caminho).close()       # cria as tabelas da central
    return criar_app(caminho,
                     os.environ["AURORA_WEBHOOK_SEGREDO"].encode(),
                     os.environ["AURORA_TRIAGEM_TOKEN"],
                     criar_cascata())
