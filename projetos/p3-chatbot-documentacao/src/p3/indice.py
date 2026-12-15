"""Índice incremental em SQLite: só recalcula o que mudou.

Cada pedaço guarda uma assinatura (texto, público e data de
revisão). Na atualização, pedaço igual fica como está, pedaço
novo ou alterado ganha vetor novo e pedaço que sumiu do manual
sai do índice. A busca roda em memória, como na BaseMemoria do
capítulo 14, com a mesma interface.
"""
import json
import sqlite3
from dataclasses import dataclass

import numpy as np
from cap08.documentos import Buscador
from cap08.documentos import Trecho as TrechoCap08
from cap14.base import Candidato, assinatura
from cap14.ingestao import Pedaco

ESQUEMA = """
CREATE TABLE IF NOT EXISTS pedacos (
    id         TEXT PRIMARY KEY,
    arquivo    TEXT NOT NULL,
    documento  TEXT NOT NULL,
    secoes     TEXT NOT NULL,
    texto      TEXT NOT NULL,
    publico    TEXT NOT NULL,
    atualizado TEXT NOT NULL,
    assinatura TEXT NOT NULL,
    modelo     TEXT NOT NULL,
    vetor      BLOB NOT NULL
);
"""


@dataclass(frozen=True)
class Atualizacao:
    novos: int
    alterados: int
    removidos: int
    iguais: int

    @property
    def vetorizados(self) -> int:
        return self.novos + self.alterados


class Indice:
    def __init__(self, con: sqlite3.Connection) -> None:
        self.con = con
        con.executescript(ESQUEMA)
        self._carregar()

    def atualizar(self, pedacos: list[Pedaco],
                  embedder) -> Atualizacao:
        antigos = dict(self.con.execute(
            "SELECT id, assinatura || '|' || modelo"
            " FROM pedacos"))
        mudaram = [p for p in pedacos
                   if antigos.get(p.id) !=
                   f"{assinatura(p)}|{embedder.nome}"]
        vetores = (embedder.vetorizar(
            [p.para_embedding for p in mudaram])
            if mudaram else [])
        with self.con:
            for p, v in zip(mudaram, vetores):
                self.con.execute(
                    "INSERT OR REPLACE INTO pedacos VALUES"
                    " (?,?,?,?,?,?,?,?,?,?)",
                    (p.id, p.arquivo, p.documento,
                     json.dumps(p.secoes, ensure_ascii=False),
                     p.texto, p.publico, p.atualizado,
                     assinatura(p), embedder.nome,
                     np.asarray(v, np.float32).tobytes()))
            sumiram = antigos.keys() - {p.id for p in pedacos}
            self.con.executemany(
                "DELETE FROM pedacos WHERE id = ?",
                [(i,) for i in sumiram])
        self._carregar()
        novos = sum(p.id not in antigos for p in mudaram)
        return Atualizacao(novos, len(mudaram) - novos,
                           len(sumiram),
                           len(pedacos) - len(mudaram))

    def _carregar(self) -> None:
        linhas = self.con.execute(
            "SELECT id, arquivo, documento, secoes, texto,"
            " publico, atualizado, vetor FROM pedacos"
            " ORDER BY id").fetchall()
        self._pedacos = [
            Pedaco(i, a, d, tuple(json.loads(s)), t, pu, at)
            for i, a, d, s, t, pu, at, _ in linhas]
        self._matriz = (np.vstack([np.frombuffer(v, np.float32)
                                   for *_, v in linhas])
                        if linhas else np.zeros((0, 1)))

    def __len__(self) -> int:
        return len(self._pedacos)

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
        if not idx:
            return []
        notas = self._matriz[idx] @ vetor
        ordem = np.argsort(-notas)[:k]
        return [Candidato(self._pedacos[idx[i]], float(notas[i]))
                for i in ordem]
