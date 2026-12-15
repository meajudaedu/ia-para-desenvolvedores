"""Uso:
    python -m cap18.atender --versao langgraph --chamado credito

Roda o agente de suporte numa das três versões (sem framework,
PydanticAI ou LangGraph) com os roteiros do capítulo 17. Na
versão LangGraph, uma proposta de resposta pausa o grafo à
espera de aprovação; retome com python -m cap18.aprovar.
"""
import argparse
import os
import textwrap
from pathlib import Path

# O PydanticAI mostra um aviso e consulta versões novas na rede
# ao rodar; o laboratório não precisa de nenhum dos dois.
os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
os.environ.setdefault("PYDANTIC_AI_NO_VERSION_CHECK", "1")

from cap17.agente import atender as sem_framework  # noqa: E402
from cap17 import ferramentas as f  # noqa: E402
from cap17.ferramentas import bancada_padrao  # noqa: E402
from cap17.roteiros import (CHAMADOS,  # noqa: E402
                            provedor_de_roteiro)

BANCO = Path("checkpoints.sqlite")


def com_pydantic_ai(nome: str) -> str:
    from .com_pydantic_ai import LIMITES, Repeticao, criar_agente
    from .roteiro import modelo_pydantic_ai
    agente = criar_agente(Path("rastros") / f"{nome}.jsonl")
    try:
        r = agente.run_sync(CHAMADOS[nome],
                            model=modelo_pydantic_ai(nome),
                            deps=bancada_padrao(),
                            usage_limits=LIMITES)
    except Repeticao as e:
        return f"parada: {e}"
    u = r.usage
    linhas = [f"saída: {type(r.output).__name__}; requisições:"
              f" {u.requests}; ferramentas: {u.tool_calls}"]
    if isinstance(r.output, f.Responder):
        fontes = ", ".join(r.output.fontes)
        linhas += [f"PROPOSTA (fontes: {fontes})",
                   textwrap.fill(r.output.texto, 66)]
    else:
        linhas += [f"ESCALADO {r.output.severidade}",
                   textwrap.fill(r.output.resumo, 66)]
    return "\n".join(linhas)


def com_langgraph(nome: str) -> str:
    from langgraph.checkpoint.sqlite import SqliteSaver

    from .com_langgraph import SERDE, criar_grafo, inicio
    with SqliteSaver.from_conn_string(str(BANCO)) as cp:
        cp.serde = SERDE
        grafo = criar_grafo(bancada_padrao(),
                            provedor_de_roteiro(nome),
                            "roteiro", checkpointer=cp)
        fim = grafo.invoke(inicio(CHAMADOS[nome]),
                           {"configurable": {"thread_id": nome}})
    linhas = [f"parada: {fim['parada']}",
              f"passos: {fim['passos']}; tokens: {fim['tokens']}"]
    if "__interrupt__" in fim:
        texto = fim["__interrupt__"][0].value["texto"]
        linhas += [textwrap.fill(texto, 66),
                   f"aguardando aprovação (thread {nome})"]
    return "\n".join(linhas)


def principal() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--versao", required=True,
                   choices=["sem", "pydantic-ai", "langgraph"])
    p.add_argument("--chamado", required=True,
                   choices=sorted(CHAMADOS))
    a = p.parse_args()
    if a.versao == "pydantic-ai":
        print(com_pydantic_ai(a.chamado))
    elif a.versao == "langgraph":
        print(com_langgraph(a.chamado))
    else:
        at = sem_framework(CHAMADOS[a.chamado],
                           provedor_de_roteiro(a.chamado),
                           "roteiro", bancada_padrao())
        print(f"parada: {at.parada}")
        print(f"passos: {at.passos}; tokens: {at.tokens}")


if __name__ == "__main__":
    principal()
