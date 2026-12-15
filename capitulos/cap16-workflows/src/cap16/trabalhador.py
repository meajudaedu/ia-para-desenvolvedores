"""Trabalhador: pega tarefas da fila e tria os chamados.

    uv run python -m cap16.trabalhador --uma-vez
    uv run python -m cap16.trabalhador            # fica rodando
    AURORA_PROVEDOR=openai AURORA_MODELO=<modelo> \\
        uv run python -m cap16.trabalhador --segunda-opiniao

Rode quantos quiser ao mesmo tempo: o UPDATE da fila garante
que dois trabalhadores não peguem a mesma tarefa.
"""
import argparse
import os
import time

from aurora_ia import criar_provedor

from .banco import abrir
from .central import CentralLocal
from .classificador import Cascata, SegundaOpiniao, Tfidf
from .fila import contagem, pegar
from .triagem import processar


def montar_cascata(segunda_opiniao: bool) -> Cascata:
    limiar = float(os.environ.get("AURORA_LIMIAR", "0.5"))
    opiniao = None
    if segunda_opiniao:
        opiniao = SegundaOpiniao(criar_provedor(),
                                 os.environ["AURORA_MODELO"])
    return Cascata(Tfidf(), limiar, opiniao)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--uma-vez", action="store_true",
                   help="processa o que houver e termina")
    p.add_argument("--segunda-opiniao", action="store_true")
    args = p.parse_args()
    con = abrir()
    cascata = montar_cascata(args.segunda_opiniao)
    central = CentralLocal(con)
    while True:
        t = pegar(con, time.time())
        if t is None:
            if args.uma_vez:
                break
            time.sleep(1.0)
            continue
        resultado = processar(con, t, cascata, central)
        print(f"tarefa {t.id:>3}  tentativa {t.tentativas}"
              f"  {resultado}")
    print("tarefas:", contagem(con))


if __name__ == "__main__":
    main()
