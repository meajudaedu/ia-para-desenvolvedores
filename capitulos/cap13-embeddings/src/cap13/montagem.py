"""Escolhe índice e reranker a partir do ambiente."""
import os

from .busca import RerankerLocal
from .indice import IndiceMemoria, IndicePostgres
from .trechos import carregar


def criar_indice(embedder):
    """PostgreSQL se houver DATABASE_URL; senão, memória."""
    if os.environ.get("DATABASE_URL"):
        return IndicePostgres()
    indice = IndiceMemoria()
    indice.atualizar(carregar(), embedder)
    return indice


def criar_reranker():
    modelo = os.environ.get("AURORA_RERANKER_MODELO")
    return RerankerLocal(modelo) if modelo else None
