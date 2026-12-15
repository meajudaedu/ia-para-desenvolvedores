"""Indexa (ou reindexa) o manual no banco do projeto.

uv run python -m p3.indexar [--pasta caminho]

Rodar de novo sem mudar nada não calcula vetor nenhum.
"""
import argparse
from pathlib import Path

from cap13.embeddings import criar_embedder

from . import banco
from .montagem import BANCO, criar_indice


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--pasta", type=Path)
    args.add_argument("--banco", default=str(BANCO))
    opcoes = args.parse_args()
    Path(opcoes.banco).parent.mkdir(exist_ok=True)
    con = banco.abrir(opcoes.banco)
    indice, a = criar_indice(con, criar_embedder(), opcoes.pasta)
    print(f"{len(indice)} pedaços: {a.novos} novos, "
          f"{a.alterados} alterados, {a.removidos} removidos, "
          f"{a.iguais} iguais; {a.vetorizados} vetores calculados")


if __name__ == "__main__":
    main()
