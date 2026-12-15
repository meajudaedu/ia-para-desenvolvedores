"""Busca híbrida (palavras + vetores) com o público do perfil.

Mesmo desenho do Recuperador do capítulo 14, mas o perfil vem do
módulo de acesso do projeto, e a nota de corte usa o cosseno do
melhor candidato, venha ele das palavras ou dos vetores.
"""
from cap13.fusao import rrf
from cap14.recuperacao import Recuperado

from .acesso import publicos


def buscar(indice, embedder, pergunta: str, perfil: str,
           k: int = 4, candidatos: int = 20) -> list[Recuperado]:
    vis = publicos(perfil)
    vetor = embedder.vetorizar([pergunta], "consulta")[0]
    por_vetor = indice.por_vetor(vetor, vis, candidatos)
    por_palavras = indice.por_palavras(pergunta, vis, candidatos)
    cosseno = {c.pedaco.id: c.similaridade for c in por_vetor}
    todos = {c.pedaco.id: c.pedaco
             for c in por_palavras + por_vetor}
    ordem = rrf([[c.pedaco.id for c in por_palavras],
                 [c.pedaco.id for c in por_vetor]])
    return [Recuperado(todos[i], cosseno.get(i, 0.0))
            for i, _ in ordem[:k]]
