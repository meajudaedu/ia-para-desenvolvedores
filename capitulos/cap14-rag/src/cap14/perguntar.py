"""Pergunta ao assistente do manual.

uv run python -m cap14.perguntar "pergunta" [--perfil gestor]
"""
import argparse

from .montagem import criar_assistente


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("pergunta")
    args.add_argument("--perfil", default="colaborador",
                      choices=["colaborador", "gestor"])
    args.add_argument("--fontes", action="store_true",
                      help="mostra os pedaços recuperados")
    opcoes = args.parse_args()
    r = criar_assistente().perguntar(opcoes.pergunta,
                                     opcoes.perfil)
    if opcoes.fontes:
        for a in r.recuperados:
            print(f"  {a.nota:6.3f}  {a.pedaco.id}")
    print(r.texto)
    for fonte in r.fontes:
        print(f"  {fonte}")
    print(f"({r.situacao})")


if __name__ == "__main__":
    main()
