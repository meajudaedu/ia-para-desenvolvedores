"""Uso:
    python -m cap18.aprovar credito --decisao "aprovada"

Retoma, em outro processo, o grafo que parou à espera de
aprovação. O estado vem do checkpoint no SQLite.
"""
import argparse

from cap17.ferramentas import bancada_padrao
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from .atender import BANCO
from .com_langgraph import SERDE, criar_grafo


def principal() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("thread")
    p.add_argument("--decisao", required=True)
    a = p.parse_args()
    cfg = {"configurable": {"thread_id": a.thread}}
    with SqliteSaver.from_conn_string(str(BANCO)) as cp:
        cp.serde = SERDE
        grafo = criar_grafo(bancada_padrao(), None, "-",
                            checkpointer=cp)
        if grafo.get_state(cfg).next != ("aprovar",):
            raise SystemExit(f"nada à espera em {a.thread}")
        fim = grafo.invoke(Command(resume=a.decisao), cfg)
        historico = list(grafo.get_state_history(cfg))
    print(f"decisão: {fim['decisao']}")
    print(f"checkpoints da thread: {len(historico)}")


if __name__ == "__main__":
    principal()
