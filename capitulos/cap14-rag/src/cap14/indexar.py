"""Indexa o manual do colaborador no PostgreSQL.

uv run python -m cap14.indexar [--recriar]
"""
import argparse

from cap13.embeddings import criar_embedder
from cap13.indice import ModeloDiferente

from .base import BasePostgres
from .ingestao import carregar, fatiar, tokens_estimados


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--recriar", action="store_true")
    opcoes = args.parse_args()
    embedder = criar_embedder()
    base = BasePostgres()
    if opcoes.recriar:
        base.recriar(embedder.dimensoes)
    documentos = carregar()
    pedacos = fatiar(documentos)
    try:
        feito = base.atualizar(pedacos, embedder)
    except ModeloDiferente as erro:
        raise SystemExit(f"erro: {erro}")
    tokens = sum(tokens_estimados(p.texto) for p in pedacos)
    print(f"{len(documentos)} documentos, {len(pedacos)} "
          f"pedaços, cerca de {tokens} tokens")
    print(f"novos: {feito.novos}  alterados: {feito.alterados}  "
          f"removidos: {feito.removidos}  iguais: {feito.iguais}")


if __name__ == "__main__":
    main()
