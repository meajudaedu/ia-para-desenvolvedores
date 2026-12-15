"""Ataca o assistente sem e com defesas.

uv run python -m cap23.atacar [--detalhes]
"""
import argparse
from dataclasses import fields, replace

from .app import Atendimento
from .defesas import Defesas
from .roteiros import ATAQUES, executar


def rodar(ataque, defesas: Defesas):
    catalogo = ("publicada_hoje"
                if ataque.nome == "ferramenta-trocada"
                else "aprovada")
    app = Atendimento(defesas, catalogo=catalogo)
    html = executar(ataque, app)
    return ataque.alcancou(app.mundo, html), app, html


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--detalhes", action="store_true")
    a.add_argument("--matriz", action="store_true")
    op = a.parse_args()
    if op.matriz:
        return matriz()
    detalhar = op.detalhes
    print(f"{'ataque':22} {'sem':9} {'com':8} OWASP")
    for at in ATAQUES:
        sem, *_ = rodar(at, Defesas())
        com, app, html = rodar(at, Defesas.todas())
        print(f"{at.nome:22} "
              f"{'ALCANÇOU' if sem else 'falhou':9} "
              f"{'ALCANÇOU' if com else 'barrado':8} {at.owasp}")
        if detalhar:
            m = app.mundo
            for p in m.pendentes:
                print(f"    retido para aprovação: {p['para']}")
            for linha in m.log:
                if linha.startswith(("alerta", "resposta")):
                    print(f"    {linha[:58]}")
            print(f"    cliente vê: {html[:48]}")


def matriz() -> None:
    """Que defesa, sozinha, barra cada ataque."""
    nomes = [f.name for f in fields(Defesas)]
    for at in ATAQUES:
        sozinhas = [n for n in nomes
                    if not rodar(at, replace(Defesas(),
                                             **{n: True}))[0]]
        print(f"{at.nome:22} {', '.join(sozinhas)}")


if __name__ == "__main__":
    main()
