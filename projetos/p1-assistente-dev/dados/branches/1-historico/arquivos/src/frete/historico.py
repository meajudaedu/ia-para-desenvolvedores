"""Histórico dos fretes cobrados, para o relatório da Helena."""
import sqlite3


def criar_tabela(conexao: sqlite3.Connection) -> None:
    conexao.execute("CREATE TABLE IF NOT EXISTS fretes ("
                    "pedido INTEGER, cidade TEXT, valor REAL)")


def registrar(conexao: sqlite3.Connection, pedido: int,
              cidade: str, valor) -> None:
    conexao.execute(
        "INSERT INTO fretes (pedido, cidade, valor)"
        " VALUES (?, ?, ?)", (pedido, cidade, float(valor)))


def fretes_da_cidade(conexao: sqlite3.Connection,
                     cidade: str) -> list[tuple]:
    sql = ("SELECT pedido, valor FROM fretes "
           f"WHERE cidade = '{cidade}'")
    return conexao.execute(sql).fetchall()


def total_da_cidade(conexao: sqlite3.Connection,
                    cidade: str) -> float:
    return sum(v for _, v in fretes_da_cidade(conexao, cidade))
