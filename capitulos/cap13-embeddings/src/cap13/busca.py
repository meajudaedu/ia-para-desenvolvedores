"""As quatro buscas do capítulo: palavras, vetor, híbrida e
híbrida com reranking."""
from collections.abc import Sequence
from typing import Literal, Protocol

from .embeddings import Embedder
from .fusao import rrf
from .indice import Achado, Indice

Metodo = Literal["palavras", "vetor", "hibrida", "rerank"]
CANDIDATOS = 20   # quantos cada busca entrega para a fusão


class Reranker(Protocol):
    def notas(self, consulta: str,
              textos: Sequence[str]) -> list[float]: ...


class RerankerLocal:
    """Cross-encoder: lê pergunta e trecho juntos e dá uma nota."""

    def __init__(self, modelo: str = "BAAI/bge-reranker-v2-m3"):
        from sentence_transformers import CrossEncoder
        self._ce = CrossEncoder(modelo, device="cpu",
                                max_length=512)

    def notas(self, consulta, textos):
        pares = [(consulta, t) for t in textos]
        return [float(n) for n in self._ce.predict(pares)]


class Busca:
    def __init__(self, indice: Indice, embedder: Embedder,
                 reranker: Reranker | None = None) -> None:
        self.indice, self.embedder = indice, embedder
        self.reranker = reranker

    def buscar(self, consulta: str, metodo: Metodo = "hibrida",
               k: int = 5) -> list[Achado]:
        if metodo == "palavras":
            return self.indice.por_palavras(consulta, k)
        vetor = self.embedder.vetorizar([consulta], "consulta")[0]
        if metodo == "vetor":
            return self.indice.por_vetor(vetor, k)
        listas = [
            [a.id for a in self.indice.por_palavras(
                consulta, CANDIDATOS)],
            [a.id for a in self.indice.por_vetor(
                vetor, CANDIDATOS)]]
        fundidos = [Achado(i, n) for i, n in rrf(listas)]
        if metodo == "hibrida":
            return fundidos[:k]
        if self.reranker is None:
            raise ValueError("rerank pede um reranker")
        textos = [self.indice.trecho(a.id).para_embedding
                  for a in fundidos]
        notas = self.reranker.notas(consulta, textos)
        ordem = sorted(zip(fundidos, notas), key=lambda x: -x[1])
        return [Achado(a.id, n) for a, n in ordem[:k]]
