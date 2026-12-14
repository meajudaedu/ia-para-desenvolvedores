"""Cálculo e registro do custo de cada chamada, por empresa e por usuário.

Os preços NÃO ficam no código: mudam com frequência. Cada laboratório lê
um arquivo de preços preenchido pelo leitor com a data de consulta
(veja modelos/precos.example.toml).
"""
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from .modelos import Resposta

MILHAO = Decimal(1_000_000)


@dataclass(frozen=True, slots=True)
class Preco:
    """Preço em dólares por milhão de tokens."""

    entrada: Decimal
    saida: Decimal
    cache: Decimal = Decimal(0)


def custo(resposta: Resposta, preco: Preco) -> Decimal:
    return (resposta.tokens_entrada * preco.entrada
            + resposta.tokens_cache * preco.cache
            + resposta.tokens_saida * preco.saida) / MILHAO


class RegistroDeConsumo:
    """Grava cada chamada numa tabela SQLite e soma o custo por empresa."""

    def __init__(self, caminho: str | Path = ":memory:") -> None:
        self._db = sqlite3.connect(caminho)
        self._db.execute(
            """CREATE TABLE IF NOT EXISTS consumo (
                   id INTEGER PRIMARY KEY,
                   momento TEXT NOT NULL,
                   empresa TEXT NOT NULL,
                   usuario TEXT NOT NULL,
                   modelo TEXT NOT NULL,
                   tokens_entrada INTEGER NOT NULL,
                   tokens_cache INTEGER NOT NULL,
                   tokens_saida INTEGER NOT NULL,
                   custo_usd TEXT NOT NULL)""")

    def registrar(self, empresa: str, usuario: str, resposta: Resposta, preco: Preco) -> Decimal:
        valor = custo(resposta, preco)
        with self._db:
            self._db.execute(
                "INSERT INTO consumo (momento, empresa, usuario, modelo, tokens_entrada,"
                " tokens_cache, tokens_saida, custo_usd) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (datetime.now(UTC).isoformat(), empresa, usuario, resposta.modelo,
                 resposta.tokens_entrada, resposta.tokens_cache, resposta.tokens_saida, str(valor)))
        return valor

    def total_por_empresa(self) -> dict[str, Decimal]:
        totais: dict[str, Decimal] = {}
        for empresa, valor in self._db.execute("SELECT empresa, custo_usd FROM consumo"):
            totais[empresa] = totais.get(empresa, Decimal(0)) + Decimal(valor)
        return totais
