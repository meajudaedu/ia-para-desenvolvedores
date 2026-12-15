"""Roda a equipe numa demanda, num repositório criado na hora.

  python -m cap20.equipe --demanda D-42
  python -m cap20.equipe --demanda D-43

Cria trabalho/D-xx/aurora-frete (um repositório Git com main),
roda a equipe no ramo demanda/D-xx e grava estado e rastro em
trabalho/D-xx/. Nada é mesclado nem enviado a lugar nenhum.
"""
import argparse
import textwrap
from pathlib import Path

from . import repo as git
from .coordenador import Coordenador
from .roteiros import DEMANDAS, provedores


def mostrar(texto: str) -> None:
    print(textwrap.fill(texto, 66, subsequent_indent="  "))


def principal() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--demanda", choices=sorted(DEMANDAS),
                   default="D-42")
    p.add_argument("--pasta", default="trabalho")
    p.add_argument("--tokens", type=int, default=30_000)
    a = p.parse_args()
    pasta = Path(a.pasta) / a.demanda
    repo = git.preparar(pasta)
    (pasta / "rastro.jsonl").unlink(missing_ok=True)
    mostrar(f"demanda {a.demanda}: {DEMANDAS[a.demanda]}")
    c = Coordenador(repo, a.demanda, DEMANDAS[a.demanda],
                    provedores(a.demanda), pasta,
                    tokens=a.tokens, mostrar=mostrar)
    estado = c.executar()
    mostrar(f"tokens: {c.orcamento.gastos} de {a.tokens}; "
            f"commits: {len(estado.commits)}")
    for nota in estado.pendencias:
        for linha in nota.splitlines():
            mostrar(f"- {linha}")
    for d in estado.duvidas:
        mostrar(f"- dúvida: {d}")


if __name__ == "__main__":
    principal()
