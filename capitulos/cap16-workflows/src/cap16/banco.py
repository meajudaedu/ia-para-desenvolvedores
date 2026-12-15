"""Banco do laboratório 16: chamados, tarefas, triagens, revisões.

O webhook grava o chamado e a tarefa na mesma transação. Quem
processa a tarefa é o trabalhador, depois, no tempo dele.
"""
import os
import sqlite3
from pathlib import Path

ARQUIVO = Path(os.environ.get("AURORA_TRIAGEM", "triagem.sqlite"))

ESQUEMA = """
CREATE TABLE IF NOT EXISTS chamados (
    id INTEGER PRIMARY KEY,
    origem TEXT NOT NULL,
    id_externo TEXT NOT NULL,
    cliente TEXT NOT NULL,
    texto TEXT NOT NULL,
    recebido_em REAL NOT NULL,
    UNIQUE (origem, id_externo)
);
CREATE TABLE IF NOT EXISTS tarefas (
    id INTEGER PRIMARY KEY,
    chamado_id INTEGER NOT NULL UNIQUE REFERENCES chamados(id),
    situacao TEXT NOT NULL DEFAULT 'pendente',
    tentativas INTEGER NOT NULL DEFAULT 0,
    disponivel_em REAL NOT NULL,
    ultimo_erro TEXT
);
CREATE TABLE IF NOT EXISTS triagens (
    referencia TEXT PRIMARY KEY,
    fila TEXT,
    prioridade TEXT NOT NULL,
    confianca REAL NOT NULL,
    origem TEXT NOT NULL,
    destino TEXT NOT NULL,
    em REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS revisoes (
    referencia TEXT PRIMARY KEY,
    texto TEXT NOT NULL,
    sugestao TEXT,
    prioridade TEXT NOT NULL,
    situacao TEXT NOT NULL DEFAULT 'aberta',
    fila TEXT,
    decidido_por TEXT,
    decidido_em REAL
);
CREATE TABLE IF NOT EXISTS encaminhamentos (
    chave TEXT PRIMARY KEY,
    fila TEXT NOT NULL,
    prioridade TEXT NOT NULL,
    em REAL NOT NULL
);
"""


def abrir(caminho: str | Path = ARQUIVO) -> sqlite3.Connection:
    con = sqlite3.connect(caminho, timeout=10,
                          check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.executescript(ESQUEMA)
    return con


def referencia(origem: str, id_externo: str) -> str:
    return f"{origem}:{id_externo}"


def receber(con: sqlite3.Connection, origem: str,
            id_externo: str, cliente: str, texto: str,
            agora: float) -> tuple[int, bool]:
    """Grava chamado e tarefa juntos. Devolve (id, duplicado)."""
    with con:
        novo = con.execute(
            "INSERT INTO chamados (origem, id_externo, cliente,"
            " texto, recebido_em) VALUES (?, ?, ?, ?, ?)"
            " ON CONFLICT (origem, id_externo) DO NOTHING"
            " RETURNING id",
            (origem, id_externo, cliente, texto, agora)
        ).fetchone()
        if novo is None:
            antigo = con.execute(
                "SELECT id FROM chamados"
                " WHERE origem = ? AND id_externo = ?",
                (origem, id_externo)).fetchone()
            return antigo["id"], True
        con.execute("INSERT INTO tarefas"
                    " (chamado_id, disponivel_em) VALUES (?, ?)",
                    (novo["id"], agora))
    return novo["id"], False
