"""Abre (ou cria) o banco do laboratório, que fica em disco."""
import os
import sqlite3
from pathlib import Path

from aurora_ia.dados import banco_aurora

from . import aprovacoes


def abrir(caminho: str | None = None) -> sqlite3.Connection:
    arquivo = Path(caminho or os.environ.get(
        "AURORA_BANCO", "aurora.sqlite"))
    if arquivo.exists():
        erp = sqlite3.connect(arquivo)
        erp.row_factory = sqlite3.Row
    else:
        erp = banco_aurora(arquivo)
        erp.commit()
    aprovacoes.preparar(erp)
    return erp
