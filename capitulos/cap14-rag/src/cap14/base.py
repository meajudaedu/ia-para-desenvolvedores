"""A base de conhecimento: pedaços, vetores e filtro de público.

O filtro de público fica dentro da consulta. Um pedaço que a
pessoa não pode ler nunca sai do banco, então nunca chega ao
prompt.
"""
import hashlib
import os
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from cap08.documentos import Buscador
from cap08.documentos import Trecho as TrechoCap08
from cap13.embeddings import Embedder
from cap13.indice import Atualizacao, ModeloDiferente
from psycopg import sql

from .ingestao import Pedaco


def assinatura(p: Pedaco) -> str:
    texto = "|".join([p.para_embedding, p.publico, p.atualizado])
    return hashlib.sha256(texto.encode()).hexdigest()


@dataclass(frozen=True)
class Candidato:
    pedaco: Pedaco
    similaridade: float   # cosseno; 0 se veio só das palavras


class BaseMemoria:
    def __init__(self) -> None:
        self._pedacos: list[Pedaco] = []
        self._matriz = np.zeros((0, 0), dtype=np.float32)

    def atualizar(self, pedacos: Sequence[Pedaco],
                  embedder: Embedder) -> Atualizacao:
        antigos = {p.id: assinatura(p) for p in self._pedacos}
        self._pedacos = list(pedacos)
        self._matriz = embedder.vetorizar(
            [p.para_embedding for p in pedacos])
        novos = sum(p.id not in antigos for p in pedacos)
        alterados = sum(p.id in antigos
                        and antigos[p.id] != assinatura(p)
                        for p in pedacos)
        removidos = len(antigos.keys() - {p.id for p in pedacos})
        return Atualizacao(novos, alterados, removidos,
                           len(pedacos) - novos - alterados)

    def _visiveis(self, publicos):
        return [i for i, p in enumerate(self._pedacos)
                if p.publico in publicos]

    def por_palavras(self, consulta, publicos, k):
        idx = self._visiveis(publicos)
        bm25 = Buscador([TrechoCap08(str(i),
                         self._pedacos[i].para_embedding)
                         for i in idx])
        return [Candidato(self._pedacos[int(t.fonte)], 0.0)
                for _, t in bm25.buscar(consulta)[:k]]

    def por_vetor(self, vetor, publicos, k):
        idx = self._visiveis(publicos)
        notas = self._matriz[idx] @ vetor
        ordem = np.argsort(-notas)[:k]
        return [Candidato(self._pedacos[idx[i]], float(notas[i]))
                for i in ordem]


ESQUEMA = """
CREATE TABLE IF NOT EXISTS cap14_pedacos (
    id          text PRIMARY KEY,
    arquivo     text NOT NULL,
    documento   text NOT NULL,
    secoes      text[] NOT NULL,
    texto       text NOT NULL,
    publico     text NOT NULL,
    atualizado  date NOT NULL,
    assinatura  text NOT NULL,
    modelo      text NOT NULL,
    embedding   vector({dim}) NOT NULL,
    busca       tsvector GENERATED ALWAYS AS (to_tsvector(
                    'portuguese', documento || ' ' || texto))
                    STORED
);
CREATE INDEX IF NOT EXISTS cap14_pedacos_hnsw ON cap14_pedacos
    USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS cap14_pedacos_gin ON cap14_pedacos
    USING gin (busca);
"""

def _pedaco(linha) -> Pedaco:
    i, a, d, s, t, p, at = linha
    return Pedaco(i, a, d, tuple(s), t, p, at.isoformat())


class BasePostgres:
    def __init__(self, url: str | None = None) -> None:
        import psycopg
        from pgvector.psycopg import register_vector
        self._con = psycopg.connect(
            url or os.environ["DATABASE_URL"], autocommit=True)
        self._con.execute("CREATE EXTENSION IF NOT EXISTS vector")
        register_vector(self._con)
        # Com WHERE, o HNSW pode devolver menos que k linhas;
        # a varredura iterativa continua até completar.
        self._con.execute(
            "SET hnsw.iterative_scan = relaxed_order")

    def recriar(self, dimensoes: int) -> None:
        self._con.execute("DROP TABLE IF EXISTS cap14_pedacos")
        self._con.execute(sql.SQL(ESQUEMA).format(
            dim=sql.Literal(int(dimensoes))))

    def atualizar(self, pedacos, embedder):
        existe = self._con.execute("SELECT to_regclass("
                                   "'cap14_pedacos') IS NOT NULL")
        if not existe.fetchone()[0]:
            self.recriar(embedder.dimensoes)
        linhas = self._con.execute("SELECT id, assinatura, modelo "
                                   "FROM cap14_pedacos").fetchall()
        if any(m != embedder.nome for _, _, m in linhas):
            raise ModeloDiferente("recrie a base com --recriar")
        antigos = {i: a for i, a, _ in linhas}
        mudaram = [p for p in pedacos
                   if antigos.get(p.id) != assinatura(p)]
        vetores = embedder.vetorizar(
            [p.para_embedding for p in mudaram]) if mudaram else []
        sumiram = antigos.keys() - {p.id for p in pedacos}
        with self._con.transaction():
            for p, v in zip(mudaram, vetores):
                self._con.execute(
                    "DELETE FROM cap14_pedacos WHERE id = %s",
                    (p.id,))
                self._con.execute(
                    "INSERT INTO cap14_pedacos (id, arquivo, "
                    "documento, secoes, texto, publico, atualizado,"
                    " assinatura, modelo, embedding) VALUES "
                    "(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                    (p.id, p.arquivo, p.documento, list(p.secoes),
                     p.texto, p.publico, p.atualizado,
                     assinatura(p), embedder.nome, v))
            for i in sumiram:
                self._con.execute(
                    "DELETE FROM cap14_pedacos WHERE id = %s", (i,))
        novos = sum(p.id not in antigos for p in mudaram)
        return Atualizacao(novos, len(mudaram) - novos, len(sumiram),
                           len(pedacos) - len(mudaram))

    def por_palavras(self, consulta, publicos, k):
        linhas = self._con.execute("""
            SELECT id, arquivo, documento, secoes, texto, publico,
                atualizado FROM cap14_pedacos,
                CAST(replace(CAST(plainto_tsquery('portuguese', %s)
                    AS text), '&', '|') AS tsquery) AS q
            WHERE busca @@ q AND publico = ANY(%s)
            ORDER BY ts_rank_cd(busca, q) DESC, id
            LIMIT %s""", (consulta, list(publicos), k)).fetchall()
        return [Candidato(_pedaco(l), 0.0) for l in linhas]

    def por_vetor(self, vetor, publicos, k):
        linhas = self._con.execute("""
            SELECT id, arquivo, documento, secoes, texto, publico,
                atualizado, 1 - (embedding <=> %s)
            FROM cap14_pedacos
            WHERE publico = ANY(%s)
            ORDER BY embedding <=> %s
            LIMIT %s""",
            (vetor, list(publicos), vetor, k)).fetchall()
        return [Candidato(_pedaco(l[:-1]), float(l[-1]))
                for l in linhas]
