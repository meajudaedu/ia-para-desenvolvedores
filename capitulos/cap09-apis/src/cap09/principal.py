"""Aplicação montada a partir do ambiente, para o uvicorn.

    uv run uvicorn cap09.principal:app --port 8009
"""
import os

from aurora_ia import RegistroDeConsumo, criar_provedor

from .app import criar_app
from .chaves import Chaves
from .config import ler_config

app = criar_app(
    criar_provedor(), Chaves(),
    RegistroDeConsumo(os.environ.get(
        "AURORA_CONSUMO", "consumo.sqlite")),
    ler_config())
