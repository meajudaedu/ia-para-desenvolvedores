"""Uso: python -m cap11.assistente --usuario marina "pergunta"

Sem AURORA_PROVEDOR (ou com "simulado"), usa os roteiros
escritos à mão.
"""
import argparse
import os
import textwrap

from aurora_ia import criar_provedor

from .banco import abrir
from .ciclo import conversar
from .roteiros import provedor_de_roteiro
from .usuarios import USUARIOS


def principal() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--usuario", required=True,
                   choices=sorted(USUARIOS))
    p.add_argument("pergunta")
    a = p.parse_args()
    if os.environ.get("AURORA_PROVEDOR",
                      "simulado") != "simulado":
        provedor = criar_provedor()
        modelo = os.environ["AURORA_MODELO"]
    else:
        provedor = provedor_de_roteiro(a.pergunta)
        modelo = "roteiro-escrito-a-mao"
    erp = abrir()
    c = conversar(a.pergunta, USUARIOS[a.usuario], provedor,
                  modelo, erp)
    for ch in c.chamadas:
        print(textwrap.fill(f"-> {ch.nome} {ch.argumentos}", 66,
                            subsequent_indent="   "))
    print(textwrap.fill(c.resposta, 66))
    print(f"[passos: {c.passos}]")


if __name__ == "__main__":
    principal()
