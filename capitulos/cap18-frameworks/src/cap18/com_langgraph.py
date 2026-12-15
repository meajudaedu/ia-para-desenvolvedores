"""O agente de suporte do capítulo 17 como grafo do
LangGraph 1.3.

Aqui o ciclo continua sendo nosso: cada nó é uma função, e as
arestas dizem para onde ir. O framework guarda o estado a cada
passo (checkpoint) e sabe pausar o grafo à espera de uma pessoa
e retomá-lo depois, mesmo em outro processo.
"""
import operator
from typing import Annotated, TypedDict

from aurora_ia import Mensagem
from cap17.agente import (LEMBRETE, Limites, _chave,
                          _instrucoes, compactar, executar)
from cap17.ferramentas import DEFINICOES, Bancada
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt


# O checkpoint guarda o estado serializado. Só voltam do
# armazenamento os tipos desta lista; o resto é recusado.
SERDE = JsonPlusSerializer(allowed_msgpack_modules=[
    ("aurora_ia.modelos", "Mensagem"),
    ("aurora_ia.modelos", "ChamadaDeFerramenta"),
    ("aurora_ia.modelos", "ResultadoDeFerramenta"),
])


class Estado(TypedDict):
    conversa: Annotated[list[Mensagem], operator.add]
    chaves: Annotated[list[tuple[str, str]], operator.add]
    passos: int
    tokens: int
    parada: str
    proposta: dict
    decisao: str


def criar_grafo(bancada: Bancada, provedor, modelo: str,
                limites: Limites = Limites(), checkpointer=None):

    def pensar(e: Estado) -> dict:
        if e["passos"] >= limites.max_passos:
            return {"parada": "limite de passos"}
        if e["tokens"] >= limites.max_tokens:
            return {"parada": "orçamento de tokens"}
        contexto = [Mensagem("system", _instrucoes(bancada)),
                    *compactar(e["conversa"],
                               limites.manter_resultados)]
        r = provedor.gerar(contexto, modelo=modelo,
                           max_tokens=800, ferramentas=DEFINICOES)
        novas = [r.como_mensagem()]
        if not r.chamadas:
            novas.append(Mensagem("user", LEMBRETE))
        return {"conversa": novas, "passos": e["passos"] + 1,
                "tokens": e["tokens"] + r.tokens_entrada
                + r.tokens_saida}

    def agir(e: Estado) -> dict:
        chamadas = e["conversa"][-1].chamadas
        chaves = [_chave(c) for c in chamadas]
        vistas = e["chaves"] + chaves
        for c, k in zip(chamadas, chaves):
            if vistas.count(k) > limites.max_repeticoes:
                return {"parada": f"chamada repetida: {c.nome}"}
        resultados = tuple(executar(bancada, c) for c in chamadas)
        novo = {"conversa": [Mensagem("user", "",
                                      resultados=resultados)],
                "chaves": chaves}
        if bancada.final:
            novo["parada"] = bancada.final.tipo
            novo["proposta"] = {"texto": bancada.final.texto,
                                "fontes":
                                    list(bancada.final.fontes),
                                "severidade":
                                    bancada.final.severidade}
        return novo

    def aprovar(e: Estado) -> dict:
        return {"decisao": interrupt(e["proposta"])}

    def depois_de_pensar(e: Estado) -> str:
        if e["parada"]:
            return END
        if e["conversa"][-1].papel == "user":   # lembrete
            return "pensar"
        return "agir"

    def depois_de_agir(e: Estado) -> str:
        if e["parada"] == "resposta":
            return "aprovar"
        return END if e["parada"] else "pensar"

    g = StateGraph(Estado)
    g.add_node("pensar", pensar)
    g.add_node("agir", agir)
    g.add_node("aprovar", aprovar)
    g.add_edge(START, "pensar")
    g.add_conditional_edges("pensar", depois_de_pensar)
    g.add_conditional_edges("agir", depois_de_agir)
    g.add_edge("aprovar", END)
    return g.compile(checkpointer=checkpointer
                     or InMemorySaver(serde=SERDE))


def inicio(chamado: str) -> Estado:
    return Estado(conversa=[Mensagem("user", chamado)],
                  chaves=[], passos=0, tokens=0, parada="",
                  proposta={}, decisao="")
