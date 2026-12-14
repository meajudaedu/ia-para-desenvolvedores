"""Fila de revisão: o que a conferência não aprovou."""
import json
import sqlite3


class FilaDeRevisao:
    def __init__(self, caminho: str = "triagem.sqlite"):
        self.banco = sqlite3.connect(caminho)
        self.banco.execute(
            "CREATE TABLE IF NOT EXISTS revisao (id INTEGER"
            " PRIMARY KEY, arquivo TEXT, motivos TEXT,"
            " lido TEXT, situacao TEXT DEFAULT 'pendente')")

    def incluir(self, t) -> None:
        lido = t.lido.model_dump_json() if t.lido else None
        self.banco.execute(
            "INSERT INTO revisao (arquivo, motivos, lido)"
            " VALUES (?, ?, ?)",
            (t.arquivo, json.dumps(t.motivos, ensure_ascii=False),
             lido))
        self.banco.commit()

    def pendentes(self) -> list[tuple]:
        return self.banco.execute(
            "SELECT id, arquivo FROM revisao WHERE"
            " situacao = 'pendente' ORDER BY id").fetchall()
