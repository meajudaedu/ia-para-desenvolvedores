"""Conversas, turnos (a auditoria) e avaliações dos usuários.

Cada turno guarda a pergunta como veio, a pergunta usada na
busca, os pedaços que entraram no prompt, a situação, os tokens
e a versão do prompt. É isso que responde, meses depois, "por
que o chatbot disse isso para essa pessoa?".
"""
import json
import sqlite3
from datetime import datetime

ESQUEMA = """
CREATE TABLE IF NOT EXISTS conversas (
    id       INTEGER PRIMARY KEY,
    login    TEXT NOT NULL,
    perfil   TEXT NOT NULL,
    criada   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS turnos (
    id             INTEGER PRIMARY KEY,
    conversa       INTEGER NOT NULL REFERENCES conversas(id),
    n              INTEGER NOT NULL,
    pergunta       TEXT NOT NULL,
    pergunta_usada TEXT NOT NULL,
    resposta       TEXT NOT NULL,
    situacao       TEXT NOT NULL,
    fontes         TEXT NOT NULL,
    pedacos        TEXT NOT NULL,
    nota           REAL NOT NULL,
    tokens_entrada INTEGER NOT NULL,
    tokens_saida   INTEGER NOT NULL,
    chamadas       INTEGER NOT NULL,
    modelo         TEXT NOT NULL,
    prompts        TEXT NOT NULL,
    quando         TEXT NOT NULL,
    UNIQUE (conversa, n)
);
CREATE TABLE IF NOT EXISTS avaliacoes (
    turno      INTEGER PRIMARY KEY REFERENCES turnos(id),
    util       INTEGER NOT NULL,
    comentario TEXT NOT NULL,
    quando     TEXT NOT NULL
);
"""


def abrir(caminho: str = ":memory:") -> sqlite3.Connection:
    con = sqlite3.connect(caminho, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.executescript(ESQUEMA)
    return con


def agora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def nova_conversa(con, login: str, perfil: str) -> int:
    with con:
        cur = con.execute(
            "INSERT INTO conversas (login, perfil, criada)"
            " VALUES (?, ?, ?)", (login, perfil, agora()))
    return cur.lastrowid


def conversa(con, ident: int):
    return con.execute("SELECT * FROM conversas WHERE id = ?",
                       (ident,)).fetchone()


def historico(con, ident: int, ultimos: int = 3) -> list[str]:
    """As últimas perguntas já completas (pergunta usada)."""
    linhas = con.execute(
        "SELECT pergunta_usada FROM turnos WHERE conversa = ?"
        " ORDER BY n DESC LIMIT ?", (ident, ultimos)).fetchall()
    return [r[0] for r in reversed(linhas)]


def registrar(con, ident: int, **turno) -> int:
    n = con.execute("SELECT COUNT(*) FROM turnos"
                    " WHERE conversa = ?", (ident,)).fetchone()[0]
    turno["fontes"] = json.dumps(turno["fontes"],
                                 ensure_ascii=False)
    turno["pedacos"] = json.dumps(turno["pedacos"],
                                  ensure_ascii=False)
    campos = {"conversa": ident, "n": n + 1, **turno,
              "quando": agora()}
    with con:
        cur = con.execute(
            f"INSERT INTO turnos ({', '.join(campos)}) VALUES"
            f" ({', '.join('?' * len(campos))})",
            tuple(campos.values()))
    return cur.lastrowid


def avaliar(con, turno: int, util: bool, comentario: str) -> None:
    with con:
        con.execute("INSERT OR REPLACE INTO avaliacoes"
                    " VALUES (?, ?, ?, ?)",
                    (turno, int(util), comentario, agora()))
