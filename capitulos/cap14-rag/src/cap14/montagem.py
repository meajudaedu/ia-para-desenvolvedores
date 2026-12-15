"""Monta o assistente a partir do ambiente."""
import os

from aurora_ia import criar_provedor
from cap07.biblioteca import carregar as carregar_prompt
from cap13.embeddings import criar_embedder
from cap13.montagem import criar_reranker

from .assistente import Assistente
from .base import BaseMemoria, BasePostgres
from .gravacoes import provedor_gravado
from .ingestao import carregar, fatiar
from .recuperacao import Recuperador

# Limiares calibrados com dados/perguntas.yaml (capítulo 14):
# um para a nota do reranker, outro para o cosseno puro.
LIMIAR_RERANKER = 0.01
LIMIAR_COSSENO = 0.45


def criar_base(embedder, estrategia: str = "secao"):
    if os.environ.get("DATABASE_URL"):
        return BasePostgres()
    base = BaseMemoria()
    base.atualizar(fatiar(carregar(), estrategia), embedder)
    return base


def criar_recuperador(estrategia: str = "secao") -> Recuperador:
    embedder = criar_embedder()
    return Recuperador(criar_base(embedder, estrategia), embedder,
                       criar_reranker())


def criar_assistente() -> Assistente:
    recuperador = criar_recuperador()
    padrao = (LIMIAR_RERANKER if recuperador.reranker
              else LIMIAR_COSSENO)
    limiar = float(os.environ.get("AURORA_RAG_LIMIAR", padrao))
    # Versão fixa: uma versão nova só entra depois de passar
    # pela suíte de avaliação (capítulo 22).
    prompt = carregar_prompt("responder-com-fontes", 1)
    if os.environ.get("AURORA_PROVEDOR", "simulado") == "simulado":
        provedor, modelo = provedor_gravado(prompt), "gravado"
    else:
        provedor = criar_provedor()
        modelo = os.environ["AURORA_MODELO"]
    return Assistente(recuperador, provedor, prompt, modelo,
                      limiar)
