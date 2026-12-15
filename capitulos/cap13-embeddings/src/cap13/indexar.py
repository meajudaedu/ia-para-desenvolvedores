"""Indexa os documentos da Aurora no PostgreSQL.

uv run python -m cap13.indexar [--recriar]
"""
import argparse
import time

from .embeddings import criar_embedder
from .indice import IndicePostgres, ModeloDiferente
from .trechos import carregar


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--recriar", action="store_true")
    opcoes = args.parse_args()
    embedder = criar_embedder()
    indice = IndicePostgres()
    if opcoes.recriar:
        indice.recriar(embedder.dimensoes)
    inicio = time.perf_counter()
    try:
        feito = indice.atualizar(carregar(), embedder)
    except ModeloDiferente as erro:
        raise SystemExit(f"erro: {erro}")
    segundos = time.perf_counter() - inicio
    print(f"modelo: {embedder.nome} ({embedder.dimensoes} dim.)")
    print(f"novos: {feito.novos}  alterados: {feito.alterados}  "
          f"removidos: {feito.removidos}  iguais: {feito.iguais}")
    print(f"tempo: {segundos:.1f} s")


if __name__ == "__main__":
    main()
