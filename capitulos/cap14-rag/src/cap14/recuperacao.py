"""Recuperação híbrida com filtro de público e reranking."""
from dataclasses import dataclass

from cap13.busca import Reranker
from cap13.embeddings import Embedder
from cap13.fusao import rrf

from .ingestao import Pedaco

PERFIS = {"colaborador": ("todos",),
          "gestor": ("todos", "gestores")}


@dataclass(frozen=True)
class Recuperado:
    pedaco: Pedaco
    nota: float   # do reranker; sem reranker, o cosseno


class Recuperador:
    def __init__(self, base, embedder: Embedder,
                 reranker: Reranker | None = None,
                 candidatos: int = 20) -> None:
        self.base, self.embedder = base, embedder
        self.reranker, self.candidatos = reranker, candidatos

    def buscar(self, pergunta: str, perfil: str,
               k: int = 4) -> list[Recuperado]:
        publicos = PERFIS[perfil]
        vetor = self.embedder.vetorizar([pergunta], "consulta")[0]
        por_vetor = self.base.por_vetor(vetor, publicos,
                                        self.candidatos)
        por_palavras = self.base.por_palavras(pergunta, publicos,
                                              self.candidatos)
        todos = {c.pedaco.id: c for c in por_palavras + por_vetor}
        ordem = rrf([[c.pedaco.id for c in por_palavras],
                     [c.pedaco.id for c in por_vetor]])
        fundidos = [todos[i] for i, _ in ordem]
        if self.reranker is None:
            return [Recuperado(c.pedaco, c.similaridade)
                    for c in fundidos[:k]]
        notas = self.reranker.notas(
            pergunta, [c.pedaco.para_embedding for c in fundidos])
        pares = sorted(zip(fundidos, notas), key=lambda x: -x[1])
        return [Recuperado(c.pedaco, n) for c, n in pares[:k]]
