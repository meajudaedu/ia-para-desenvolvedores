"""Compara os métodos de busca no conjunto de perguntas.

uv run python -m cap13.avaliar [--erros]
"""
import argparse
import time

from .avaliacao import carregar, medir
from .busca import Busca
from .embeddings import criar_embedder
from .montagem import criar_indice, criar_reranker


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--erros", action="store_true")
    opcoes = args.parse_args()
    perguntas = carregar()
    embedder = criar_embedder()
    reranker = criar_reranker()
    busca = Busca(criar_indice(embedder), embedder, reranker)
    metodos = ["palavras", "vetor", "hibrida"]
    if reranker:
        metodos.append("rerank")
    print(f"{len(perguntas)} perguntas; modelo {embedder.nome}")
    print(f"{'método':9} {'tipo':9} {'ac@1':>5} {'ac@5':>5} "
          f"{'MRR':>5} {'ms':>5}")
    for metodo in metodos:
        resultados, tempos = {}, []
        for p in perguntas:
            inicio = time.perf_counter()
            achados = busca.buscar(p.texto, metodo, 10)
            tempos.append(time.perf_counter() - inicio)
            resultados[p.texto] = [a.id for a in achados]
        ms = 1000 * sum(tempos) / len(tempos)
        for tipo in ("parafrase", "literal", "todas"):
            grupo = [p for p in perguntas
                     if tipo == "todas" or p.tipo == tipo]
            placar = medir(resultados.__getitem__, grupo)
            print(f"{metodo:9} {tipo:9} {placar.acerto1:5.2f} "
                  f"{placar.acerto5:5.2f} {placar.mrr:5.2f} "
                  f"{ms:5.0f}")
            if opcoes.erros and tipo == "todas":
                for e in placar.erros:
                    print(f"    fora do top 5: {e}")

if __name__ == "__main__":
    main()
