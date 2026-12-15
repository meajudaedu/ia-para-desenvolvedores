"""O assistente de cada empresa: base própria, prompt com o nome.

Cada empresa tem o seu índice: a busca de uma nunca enxerga os
documentos da outra, porque eles nem estão no mesmo objeto. A
Aurora usa o manual do capítulo 14; as outras, dados/bases/<id>.
Sem AURORA_PROVEDOR, as respostas vêm de arquivos escritos à mão.
"""
import os
import re
from dataclasses import replace
from string import Template

import yaml
from aurora_ia import ProvedorSimulado, criar_provedor
from cap07.biblioteca import Prompt
from cap07.biblioteca import carregar as carregar_prompt
from cap13.embeddings import criar_embedder
from cap13.montagem import criar_reranker
from cap14 import montagem
from cap14.assistente import Assistente
from cap14.base import BaseMemoria
from cap14.ingestao import carregar as carregar_docs
from cap14.ingestao import fatiar
from cap14.recuperacao import Recuperador
from cap22 import dourado

from .inquilinos import DADOS, Inquilino

SECAO = re.compile(r'<fonte n="(\d+)"[^>]*secao="([^"]+)"')
MARCA = re.compile(r"\[\[(.+?)\]\]")
# O limiar do cosseno do capítulo 14 (0,45) foi calibrado com o
# embedder local; com o simulado, a plataforma usa o dos Projetos
# 3 e 4 (0,20). Troque o embedder e calibre de novo.
LIMIAR_SIMULADO = 0.20


def prompt_da_empresa(versao: int, inq: Inquilino) -> Prompt:
    p = carregar_prompt("responder-empresa", versao)
    sistema = Template(p.sistema).safe_substitute(
        empresa=inq.nome)
    return replace(p, sistema=sistema,
                   variaveis=("contexto", "pergunta"))


def itens(inq: Inquilino, extras: bool = False
          ) -> list[dourado.Item]:
    if inq.base == "manual-aurora":
        return dourado.carregar()
    lista = dourado.carregar(DADOS / f"dourado-{inq.id}.yaml")
    arquivo = DADOS / f"extras-{inq.id}.yaml"
    if extras and arquivo.exists():
        lista += dourado.carregar(arquivo)
    return lista


def respostas_gravadas(inq: Inquilino, versao: int
                       ) -> dict[str, str]:
    if inq.base == "manual-aurora":   # as do capítulo 22
        arquivo = dourado.DADOS / "respostas" / f"v{versao}.yaml"
    else:
        arquivo = DADOS / "respostas" / f"v{versao}.yaml"
    textos = yaml.safe_load(arquivo.read_text(
        encoding="utf-8"))["respostas"]
    return {i.pergunta: textos[i.id]
            for i in itens(inq, extras=True) if i.id in textos}


class Gravado:
    """Provedor que devolve a resposta escrita à mão para a
    pergunta. Pergunta que ninguém gravou recebe NAO_ENCONTREI,
    como um modelo que não acha base nas fontes."""

    def __init__(self, por_pergunta: dict[str, str]) -> None:
        self.por_pergunta = por_pergunta

    def escolher(self, conteudo: str) -> str:
        return self.por_pergunta.get(conteudo, "NAO_ENCONTREI")

    def gerar(self, mensagens, **opcoes):
        texto = self.escolher(mensagens[-1].conteudo)
        numeros = {s: n for n, s in
                   SECAO.findall(mensagens[0].conteudo)}
        if any(s not in numeros for s in MARCA.findall(texto)):
            texto = "NAO_ENCONTREI"       # a fonte não veio
        texto = MARCA.sub(lambda m: f"[{numeros[m[1]]}]", texto)
        return ProvedorSimulado(lambda _: texto).gerar(
            mensagens, **opcoes)


class Medidor:
    """Guarda a última resposta do provedor, para o consumo."""

    def __init__(self, provedor) -> None:
        self.provedor, self.ultima = provedor, None

    def gerar(self, mensagens, **opcoes):
        self.ultima = self.provedor.gerar(mensagens, **opcoes)
        return self.ultima


def criar_recuperador(inq: Inquilino) -> Recuperador:
    # Índice em memória por empresa, inclusive o da Aurora (o
    # cap14 usaria o PostgreSQL quando há DATABASE_URL).
    embedder = criar_embedder()
    base = BaseMemoria()
    docs = (carregar_docs() if inq.base == "manual-aurora"
            else carregar_docs(DADOS / "bases" / inq.base))
    base.atualizar(fatiar(docs, "secao"), embedder)
    return Recuperador(base, embedder, criar_reranker())


def criar_provedor_da_empresa(inq: Inquilino, versao: int):
    if os.environ.get("AURORA_PROVEDOR", "simulado") == "simulado":
        return Gravado(respostas_gravadas(inq, versao))
    # Cada empresa usa o formato da sua rota (capítulo 21): a
    # Boreal, que não pode mandar dados para fora, usa o Ollama.
    return criar_provedor(inq.rota["formato"])


def criar_assistente(inq: Inquilino, versao: int,
                     recuperador=None, provedor=None) -> Assistente:
    rec = recuperador or criar_recuperador(inq)
    # O recuperador pode vir envolto num span (portão): olhe o de
    # dentro para saber se há reranker.
    interno = getattr(rec, "interno", rec)
    if interno.reranker:
        limiar = montagem.LIMIAR_RERANKER
    elif os.environ.get("AURORA_EMBEDDINGS", "simulado") == "simulado":
        limiar = LIMIAR_SIMULADO
    else:
        limiar = montagem.LIMIAR_COSSENO
    prov = provedor or Medidor(criar_provedor_da_empresa(inq, versao))
    return Assistente(rec, prov, prompt_da_empresa(versao, inq),
                      inq.rota["modelos"]["resposta"], limiar)
