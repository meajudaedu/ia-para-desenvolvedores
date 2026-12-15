"""Monta as peças da central a partir do ambiente."""
import os
from pathlib import Path

from aurora_ia import criar_provedor
from aurora_ia.dados import banco_aurora
from cap07.biblioteca import carregar as carregar_prompt
from cap13.embeddings import criar_embedder
from cap13.montagem import criar_reranker
from cap14.base import BaseMemoria
from cap14.ingestao import carregar, fatiar
from cap14.recuperacao import Recuperador
from cap16.classificador import Cascata, Tfidf

from .gravacoes import provedor_gravado
from .sugestao import Sugeridor

DADOS = Path(__file__).resolve().parents[2] / "dados"
# O mesmo do Projeto 3 para o embedder simulado. Nos chamados de
# exemplo, a melhor nota nunca fica abaixo de 0,24: o limiar só
# corta ruído, e quem recusa é o modelo (NAO_ENCONTREI) ou a
# conferência das citações. Com outro embedder, calibre de novo.
LIMIAR = 0.20
LIMIAR_TRIAGEM = 0.5      # o mesmo do capítulo 16


def criar_recuperador() -> Recuperador:
    embedder = criar_embedder()
    base = BaseMemoria()
    base.atualizar(fatiar(carregar(DADOS / "base"), "secao"),
                   embedder)
    return Recuperador(base, embedder, criar_reranker())


def criar_sugeridor() -> Sugeridor:
    prompt = carregar_prompt("sugerir-resposta", 1)
    if os.environ.get("AURORA_PROVEDOR", "simulado") == "simulado":
        provedor, modelo = provedor_gravado(), "gravado"
    else:
        provedor = criar_provedor()
        modelo = os.environ["AURORA_MODELO"]
    limiar = float(os.environ.get("AURORA_P4_LIMIAR", LIMIAR))
    return Sugeridor(criar_recuperador(), provedor, prompt,
                     modelo, limiar)


def criar_cascata() -> Cascata:
    return Cascata(Tfidf(), LIMIAR_TRIAGEM)


def criar_erp():
    return banco_aurora()
