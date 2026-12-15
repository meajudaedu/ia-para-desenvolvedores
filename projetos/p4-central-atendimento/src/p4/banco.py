"""Banco da central: as tabelas do capítulo 16 e mais três.

rascunhos guarda a sugestão de resposta de cada chamado, uma só,
para sempre: reprocessar a tarefa não gera outra (nem paga outra
chamada de modelo). envios é a caixa de saída para o cliente, e
um gatilho impede qualquer linha ali sem a aprovação de um
atendente, venha o INSERT de onde vier. eventos registra quem fez
o quê em cada chamado.
"""
import sqlite3
from pathlib import Path

from cap16 import banco as banco16

ESQUEMA = """
CREATE TABLE IF NOT EXISTS rascunhos (
    referencia TEXT PRIMARY KEY,
    situacao TEXT NOT NULL,      -- sugestao, sem_base, remetente
    texto TEXT,
    fontes TEXT NOT NULL DEFAULT '[]',
    alertas TEXT NOT NULL DEFAULT '[]',
    prompt TEXT NOT NULL,
    gerado_em REAL NOT NULL,
    decisao TEXT NOT NULL DEFAULT 'pendente',
    decidido_por TEXT,
    decidido_em REAL
);
CREATE TABLE IF NOT EXISTS envios (
    referencia TEXT PRIMARY KEY REFERENCES rascunhos(referencia),
    texto TEXT NOT NULL,
    aprovado_por TEXT NOT NULL,
    em REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS eventos (
    id INTEGER PRIMARY KEY,
    referencia TEXT NOT NULL,
    evento TEXT NOT NULL,
    quem TEXT NOT NULL,
    em REAL NOT NULL
);
CREATE TRIGGER IF NOT EXISTS envio_so_aprovado
BEFORE INSERT ON envios
WHEN (SELECT decisao FROM rascunhos
      WHERE referencia = NEW.referencia)
     IS NOT 'aprovado'
  OR (SELECT decidido_por FROM rascunhos
      WHERE referencia = NEW.referencia) IS NOT NEW.aprovado_por
BEGIN
    SELECT RAISE(ABORT, 'resposta sem aprovação de atendente');
END;
"""


def abrir(caminho: str | Path) -> sqlite3.Connection:
    con = banco16.abrir(caminho)
    con.executescript(ESQUEMA)
    return con


def evento(con: sqlite3.Connection, ref: str, nome: str,
           quem: str, agora: float) -> None:
    con.execute("INSERT INTO eventos (referencia, evento, quem,"
                " em) VALUES (?, ?, ?, ?)", (ref, nome, quem, agora))
