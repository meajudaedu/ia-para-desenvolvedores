"""Dois índices com a mesma interface: PostgreSQL e memória.

O de PostgreSQL usa pgvector para os vetores (índice HNSW) e a
busca textual do próprio banco para as palavras. O de memória usa
numpy e o BM25 do capítulo 8; serve para os testes e para quem
ainda não subiu o banco.
"""
import os
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

import numpy as np
from psycopg import sql
from cap08.documentos import Buscador
from cap08.documentos import Trecho as TrechoCap08

from .embeddings import Embedder
from .trechos import Trecho


@dataclass(frozen=True)
class Achado:
    id: str
    nota: float


@dataclass(frozen=True)
class Atualizacao:
    novos: int
    alterados: int
    removidos: int
    iguais: int


class Indice(Protocol):
    def atualizar(self, trechos: Sequence[Trecho],
                  embedder: Embedder) -> Atualizacao: ...

    def por_palavras(self, consulta: str,
                     k: int) -> list[Achado]: ...

    def por_vetor(self, vetor: np.ndarray,
                  k: int) -> list[Achado]: ...

    def trecho(self, ident: str) -> Trecho: ...


class IndiceMemoria:
    def __init__(self) -> None:
        self._trechos: dict[str, Trecho] = {}
        self._ids: list[str] = []
        self._matriz = np.zeros((0, 0), dtype=np.float32)
        self._bm25 = Buscador([])

    def atualizar(self, trechos, embedder):
        antigos = {t.id: t.hash for t in self._trechos.values()}
        self._trechos = {t.id: t for t in trechos}
        self._ids = list(self._trechos)
        self._matriz = embedder.vetorizar(
            [t.para_embedding for t in trechos])
        self._bm25 = Buscador([TrechoCap08(t.id, t.para_embedding)
                               for t in trechos])
        novos = sum(t.id not in antigos for t in trechos)
        alterados = sum(t.id in antigos and antigos[t.id] != t.hash
                        for t in trechos)
        removidos = len(antigos.keys() - self._trechos.keys())
        return Atualizacao(novos, alterados, removidos,
                           len(trechos) - novos - alterados)

    def por_palavras(self, consulta, k):
        return [Achado(t.fonte, nota) for nota, t
                in self._bm25.buscar(consulta)[:k]]

    def por_vetor(self, vetor, k):
        notas = self._matriz @ vetor   # cosseno: vetores unitários
        ordem = np.argsort(-notas)[:k]
        return [Achado(self._ids[i], float(notas[i]))
                for i in ordem]

    def trecho(self, ident):
        return self._trechos[ident]


ESQUEMA = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS {t} (
    id         text PRIMARY KEY,
    documento  text NOT NULL,
    secao      text NOT NULL,
    texto      text NOT NULL,
    hash       text NOT NULL,
    modelo     text NOT NULL,
    embedding  vector({dim}) NOT NULL,
    busca      tsvector GENERATED ALWAYS AS (to_tsvector(
                   'portuguese', documento || ' ' || secao
                   || ' ' || texto)) STORED
);
CREATE INDEX IF NOT EXISTS {hnsw} ON {t}
    USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS {gin} ON {t}
    USING gin (busca);
"""


class ModeloDiferente(Exception):
    """O índice foi feito com outro modelo de embeddings."""


class IndicePostgres:
    def __init__(self, url: str | None = None,
                 tabela: str = "cap13_trechos") -> None:
        import psycopg
        from pgvector.psycopg import register_vector
        self.tabela = tabela
        self._con = psycopg.connect(
            url or os.environ["DATABASE_URL"], autocommit=True)
        self._con.execute("CREATE EXTENSION IF NOT EXISTS vector")
        register_vector(self._con)

    def _sql(self, texto: str, **extra) -> sql.Composed:
        # O nome da tabela entra como identificador, nunca
        # colado no texto (padrões de código da Aurora).
        t = self.tabela
        return sql.SQL(texto).format(
            t=sql.Identifier(t), hnsw=sql.Identifier(t + "_hnsw"),
            gin=sql.Identifier(t + "_gin"), **extra)

    def recriar(self, dimensoes: int) -> None:
        self._con.execute(self._sql("DROP TABLE IF EXISTS {t}"))
        self._con.execute(self._sql(
            ESQUEMA, dim=sql.Literal(int(dimensoes))))

    def _existe(self) -> bool:
        return self._con.execute(
            "SELECT to_regclass(%s) IS NOT NULL",
            (self.tabela,)).fetchone()[0]

    def atualizar(self, trechos, embedder):
        if not self._existe():
            self.recriar(embedder.dimensoes)
        linhas = self._con.execute(
            self._sql("SELECT id, hash, modelo FROM {t}")).fetchall()
        if any(m != embedder.nome for _, _, m in linhas):
            raise ModeloDiferente(
                "o índice usa outro modelo; recrie com --recriar")
        antigos = {i: h for i, h, _ in linhas}
        mudaram = [t for t in trechos if antigos.get(t.id) != t.hash]
        vetores = (embedder.vetorizar(
            [t.para_embedding for t in mudaram])
            if mudaram else [])
        with self._con.transaction():
            for t, v in zip(mudaram, vetores):
                self._con.execute(
                    self._sql("""INSERT INTO {t} (id, documento,
                        secao, texto, hash, modelo, embedding)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        documento = excluded.documento,
                        secao = excluded.secao,
                        texto = excluded.texto,
                        hash = excluded.hash,
                        embedding = excluded.embedding"""),
                    (t.id, t.documento, t.secao, t.texto, t.hash,
                     embedder.nome, v))
            sumiram = antigos.keys() - {t.id for t in trechos}
            for ident in sumiram:
                self._con.execute(
                    self._sql("DELETE FROM {t} WHERE id = %s"),
                    (ident,))
        novos = sum(t.id not in antigos for t in mudaram)
        return Atualizacao(novos, len(mudaram) - novos,
                           len(sumiram), len(trechos) - len(mudaram))

    def por_palavras(self, consulta, k):
        # plainto_tsquery liga os termos com E (&); trocamos por
        # OU (|), senão uma pergunta longa não acha nada.
        linhas = self._con.execute(self._sql("""
            SELECT id, ts_rank_cd(busca, q) AS nota
            FROM {t}, CAST(replace(CAST(
                plainto_tsquery('portuguese', %s) AS text),
                '&', '|') AS tsquery) AS q
            WHERE busca @@ q
            ORDER BY nota DESC, id LIMIT %s"""),
            (consulta, k)).fetchall()
        return [Achado(i, float(n)) for i, n in linhas]

    def por_vetor(self, vetor, k):
        linhas = self._con.execute(self._sql("""
            SELECT id, 1 - (embedding <=> %s) AS nota
            FROM {t}
            ORDER BY embedding <=> %s LIMIT %s"""),
            (vetor, vetor, k)).fetchall()
        return [Achado(i, float(n)) for i, n in linhas]

    def trecho(self, ident):
        d, s, t = self._con.execute(self._sql(
            "SELECT documento, secao, texto FROM {t} "
            "WHERE id = %s"), (ident,)).fetchone()
        return Trecho(ident, d, s, t)
