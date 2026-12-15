"""Busca uma pergunta e mostra os primeiros trechos.

uv run python -m cap13.buscar "pergunta" [--metodo vetor]
"""
import argparse

from .busca import Busca
from .embeddings import criar_embedder
from .montagem import criar_indice, criar_reranker


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("pergunta")
    args.add_argument("--metodo", default="hibrida", choices=[
        "palavras", "vetor", "hibrida", "rerank"])
    args.add_argument("-k", type=int, default=3)
    opcoes = args.parse_args()
    embedder = criar_embedder()
    reranker = (criar_reranker() if opcoes.metodo == "rerank"
                else None)
    busca = Busca(criar_indice(embedder), embedder, reranker)
    achados = busca.buscar(opcoes.pergunta, opcoes.metodo,
                           opcoes.k)
    if not achados:
        print("(nenhum trecho)")
    for a in achados:
        print(f"{a.nota:7.3f}  {a.id}")


if __name__ == "__main__":
    main()
