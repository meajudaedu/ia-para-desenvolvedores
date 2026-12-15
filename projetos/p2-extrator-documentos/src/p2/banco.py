"""Onde cada documento fica: o que o modelo leu, o que a
conferência disse, o que a pessoa corrigiu e se já foi enviado.
"""
import json
import sqlite3
from pathlib import Path

ESQUEMA = """
CREATE TABLE IF NOT EXISTS documentos (
  id INTEGER PRIMARY KEY,
  arquivo TEXT NOT NULL,
  caminho TEXT NOT NULL,
  sha256 TEXT NOT NULL UNIQUE,      -- o mesmo arquivo não entra 2x
  identificador TEXT,               -- chave da NF-e ou linha
  tipo TEXT,
  destino TEXT NOT NULL,            -- lancar, conciliar, revisao...
  motivos TEXT NOT NULL,
  lido TEXT,                        -- o que o modelo devolveu
  final TEXT,                       -- o que vai para o ERP
  situacao TEXT NOT NULL,           -- automatico, pendente...
  revisor TEXT,
  justificativa TEXT
);
CREATE TABLE IF NOT EXISTS envios (
  documento_id INTEGER PRIMARY KEY REFERENCES documentos(id),
  tentativas INTEGER NOT NULL DEFAULT 0,
  ultimo_erro TEXT,
  enviado_em TEXT,
  desistiu INTEGER NOT NULL DEFAULT 0
);
"""


def abrir(caminho: Path | str = ":memory:") -> sqlite3.Connection:
    con = sqlite3.connect(caminho, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.executescript(ESQUEMA)
    return con


def documento(con: sqlite3.Connection, id_: int) -> dict | None:
    linha = con.execute("SELECT * FROM documentos WHERE id = ?",
                        (id_,)).fetchone()
    if linha is None:
        return None
    d = dict(linha)
    for campo in ("motivos", "lido", "final"):
        d[campo] = json.loads(d[campo]) if d[campo] else None
    return d


def listar(con: sqlite3.Connection,
           situacao: str | None = None) -> list[dict]:
    sql, args = "SELECT id FROM documentos", ()
    if situacao:
        sql, args = sql + " WHERE situacao = ?", (situacao,)
    return [documento(con, i) for (i,) in
            con.execute(sql + " ORDER BY id", args).fetchall()]
