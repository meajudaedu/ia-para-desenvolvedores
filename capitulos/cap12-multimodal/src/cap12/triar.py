"""Uso: python -m cap12.triar dados/documentos [--mostrar 05]

Sem AURORA_PROVEDOR (ou com "simulado"), usa as leituras
escritas à mão.
"""
import argparse
import os
import textwrap
from datetime import date
from pathlib import Path

from aurora_ia import criar_provedor

from .fila import FilaDeRevisao
from .gravacoes import provedor_gravado
from .triagem import PROMPT, triar


def principal() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("pasta", type=Path)
    p.add_argument("--mostrar", metavar="NN")
    p.add_argument("--hoje", type=date.fromisoformat,
                   default=date.today())
    a = p.parse_args()
    if os.environ.get("AURORA_PROVEDOR",
                      "simulado") != "simulado":
        provedor = criar_provedor()
        modelo = os.environ["AURORA_MODELO"]
    else:
        provedor, modelo = provedor_gravado(PROMPT), "gravado"
    fila = FilaDeRevisao(os.environ.get("AURORA_FILA",
                                        "triagem.sqlite"))
    for arquivo in sorted(a.pasta.iterdir()):
        t = triar(arquivo, provedor, modelo, a.hoje)
        print(f"{t.arquivo:32} {t.destino}")
        for m in t.motivos:
            print(textwrap.fill(m, 66, initial_indent="  - ",
                                subsequent_indent="    "))
        if t.destino == "revisao":
            fila.incluir(t)
        if a.mostrar and t.arquivo.startswith(a.mostrar):
            print(textwrap.indent(
                t.lido.model_dump_json(indent=2), "    "))
    print(f"na fila de revisão: {len(fila.pendentes())}")


if __name__ == "__main__":
    principal()
