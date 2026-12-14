"""Fila de revisão humana: o que o extrator não pôde decidir."""
import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from .extrator import Resultado


class FilaDeRevisao:
    def __init__(self, caminho: str | Path = ":memory:") -> None:
        self._db = sqlite3.connect(caminho)
        self._db.execute(
            """CREATE TABLE IF NOT EXISTS revisao (
                   id INTEGER PRIMARY KEY,
                   criado_em TEXT NOT NULL,
                   arquivo TEXT NOT NULL,
                   motivos TEXT NOT NULL,
                   extraido TEXT,
                   situacao TEXT NOT NULL DEFAULT 'pendente')""")

    def incluir(self, arquivo: str, r: Resultado) -> int:
        extraido = (r.extraido.model_dump_json()
                    if r.extraido else None)
        with self._db:
            cur = self._db.execute(
                "INSERT INTO revisao (criado_em, arquivo,"
                " motivos, extraido) VALUES (?, ?, ?, ?)",
                (datetime.now(UTC).isoformat(), arquivo,
                 json.dumps(r.motivos, ensure_ascii=False),
                 extraido))
        return cur.lastrowid

    def pendentes(self) -> list[tuple[int, str, list[str]]]:
        linhas = self._db.execute(
            "SELECT id, arquivo, motivos FROM revisao"
            " WHERE situacao = 'pendente' ORDER BY id")
        return [(i, a, json.loads(m)) for i, a, m in linhas]
