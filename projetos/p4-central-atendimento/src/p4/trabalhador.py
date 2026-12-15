"""Trabalhador da central: lê a caixa de e-mail e esvazia a fila.

    uv run python -m p4.trabalhador --caixa dados/emails --uma-vez

Rode quantos quiser ao mesmo tempo, como no capítulo 16.
"""
import argparse
import os
import time
from pathlib import Path

from cap16.fila import contagem, pegar

from .banco import abrir
from .caixa import ler_caixa
from .montagem import criar_cascata, criar_erp, criar_sugeridor
from .passo import processar
from .pedidos import nomes_dos_clientes


def esvaziar(con, erp, cascata, sugeridor, relogio=time.time,
             esperar=time.sleep, uma_vez: bool = True) -> None:
    while True:
        t = pegar(con, relogio())
        if t is None:
            pendentes = {"pendente", "em_andamento"} & set(
                contagem(con))
            if uma_vez and not pendentes:
                return
            esperar(1.0)
            continue
        resultado = processar(con, erp, t, cascata, sugeridor,
                              relogio())
        print(f"tarefa {t.id:>3}  tentativa {t.tentativas}"
              f"  {resultado}")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--caixa", type=Path,
                   help="pasta com os .eml do atendimento")
    p.add_argument("--uma-vez", action="store_true")
    args = p.parse_args()
    caminho = Path(os.environ.get("AURORA_P4_BANCO",
                                  "trabalho/central.sqlite"))
    caminho.parent.mkdir(exist_ok=True)
    con, erp = abrir(caminho), criar_erp()
    if args.caixa:
        lidos = ler_caixa(con, args.caixa, nomes_dos_clientes(erp),
                          time.time())
        novos = sum(not dup for _, dup in lidos)
        print(f"caixa: {len(lidos)} lidos, {novos} novos")
    esvaziar(con, erp, criar_cascata(), criar_sugeridor(),
             uma_vez=args.uma_vez)
    print("tarefas:", contagem(con))


if __name__ == "__main__":
    main()
