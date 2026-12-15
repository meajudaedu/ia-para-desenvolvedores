"""Monta índice, provedor e chatbot a partir do ambiente."""
import os
from pathlib import Path

from aurora_ia import criar_provedor
from cap07.biblioteca import carregar as carregar_prompt
from cap13.embeddings import criar_embedder
from cap14.ingestao import carregar, fatiar

from . import banco
from .chatbot import Chatbot
from .gravacoes import provedor as provedor_gravado
from .indice import Indice

RAIZ = Path(__file__).resolve().parents[2]
BANCO = RAIZ / "trabalho" / "p3.sqlite"


def criar_indice(con, embedder, pasta=None):
    indice = Indice(con)
    docs = carregar(pasta) if pasta else carregar()
    return indice, indice.atualizar(fatiar(docs), embedder)


def criar_chatbot(caminho: str = ":memory:", pasta=None,
                  limiar: float | None = None) -> Chatbot:
    con = banco.abrir(caminho)
    embedder = criar_embedder()
    indice, _ = criar_indice(con, embedder, pasta)
    # Versões fixas: uma versão nova só entra depois de passar
    # pela avaliação (p3.avaliar).
    condensar = carregar_prompt("condensar-pergunta", 1)
    responder = carregar_prompt("responder-com-fontes", 1)
    if os.environ.get("AURORA_PROVEDOR", "simulado") == "simulado":
        provedor = provedor_gravado(condensar, responder)
        modelo = modelo_c = "gravado"
    else:
        provedor = criar_provedor()
        modelo = os.environ["AURORA_MODELO"]
        modelo_c = os.environ.get("AURORA_MODELO_BARATO", modelo)
    extra = {} if limiar is None else {"limiar": limiar}
    return Chatbot(con, indice, embedder, provedor, condensar,
                   responder, modelo, modelo_c, **extra)
