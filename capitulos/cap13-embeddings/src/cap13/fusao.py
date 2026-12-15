"""Fusão por posição recíproca (Reciprocal Rank Fusion, RRF).

Cada lista dá a um documento 1 / (k + posição). A soma decide a
ordem final. Só a posição importa: a nota do BM25 e o cosseno do
vetor estão em escalas diferentes e não precisam ser comparadas.
"""
from collections import defaultdict
from collections.abc import Sequence


def rrf(listas: Sequence[Sequence[str]], k: int = 60
        ) -> list[tuple[str, float]]:
    notas: dict[str, float] = defaultdict(float)
    for lista in listas:
        for posicao, ident in enumerate(lista, start=1):
            notas[ident] += 1 / (k + posicao)
    return sorted(notas.items(), key=lambda x: (-x[1], x[0]))
