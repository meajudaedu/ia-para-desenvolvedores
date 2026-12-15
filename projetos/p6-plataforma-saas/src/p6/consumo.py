"""Uma linha por pergunta, com o custo gravado na hora.

O mesmo princípio do capítulo 24 (custo do momento da chamada,
com a data da tabela de preços), num SQLite por instalação. O
painel do cap24 usa PostgreSQL; aqui o volume do container basta.
"""
import sqlite3
from contextlib import closing
from decimal import Decimal
from pathlib import Path

from cap24.precos import Tabela, Uso

ESQUEMA = """
CREATE TABLE IF NOT EXISTS consumo (
    id INTEGER PRIMARY KEY,
    momento TEXT NOT NULL,          -- ISO 8601, UTC
    empresa TEXT NOT NULL,
    usuario TEXT NOT NULL,
    situacao TEXT NOT NULL,         -- respondida, recusada...
    modelo TEXT NOT NULL,
    tokens_entrada INTEGER NOT NULL,
    tokens_saida INTEGER NOT NULL,
    custo_usd TEXT NOT NULL,        -- Decimal em texto
    tabela TEXT NOT NULL,
    versao TEXT NOT NULL            -- versão da plataforma
);
CREATE INDEX IF NOT EXISTS consumo_empresa_momento
    ON consumo (empresa, momento);
"""


class Consumo:
    def __init__(self, arquivo: Path, tabela: Tabela) -> None:
        self.arquivo, self.tabela = arquivo, tabela
        with self._con() as con, con:
            con.executescript(ESQUEMA)

    def _con(self):
        con = sqlite3.connect(self.arquivo)
        con.row_factory = sqlite3.Row
        return closing(con)

    def custo(self, modelo: str, entrada: int, saida: int
              ) -> Decimal:
        if modelo not in self.tabela.modelos:
            return Decimal(0)        # modelo local: sem cobrança
        return self.tabela.custo(modelo, Uso(entrada, saida=saida))

    def registrar(self, momento: str, empresa: str, usuario: str,
                  situacao: str, modelo: str, entrada: int,
                  saida: int, versao: str) -> Decimal:
        custo = self.custo(modelo, entrada, saida)
        with self._con() as con, con:
            con.execute(
                "INSERT INTO consumo (momento, empresa, usuario,"
                " situacao, modelo, tokens_entrada, tokens_saida,"
                " custo_usd, tabela, versao) VALUES"
                " (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (momento, empresa, usuario, situacao, modelo,
                 entrada, saida, str(custo),
                 str(self.tabela.consultado_em), versao))
        return custo

    def gasto(self, empresa: str, mes: str) -> Decimal:
        """Gasto do mês (AAAA-MM) de uma empresa."""
        with self._con() as con:
            linhas = con.execute(
                "SELECT custo_usd FROM consumo WHERE empresa = ?"
                " AND substr(momento, 1, 7) = ?",
                (empresa, mes)).fetchall()
        return sum((Decimal(l[0]) for l in linhas), Decimal(0))

    def resumo(self, mes: str, empresa: str | None = None
               ) -> list[dict]:
        """Por empresa; com `empresa`, só a linha dela."""
        sql = ("SELECT empresa, count(*) AS perguntas,"
               " sum(situacao = 'respondida') AS respondidas,"
               " count(DISTINCT usuario) AS usuarios,"
               " group_concat(custo_usd, ' ') AS custos"
               " FROM consumo WHERE substr(momento, 1, 7) = ?")
        args: list = [mes]
        if empresa is not None:
            sql += " AND empresa = ?"
            args.append(empresa)
        sql += " GROUP BY empresa ORDER BY empresa"
        with self._con() as con:
            linhas = con.execute(sql, args).fetchall()
        saida = []
        for l in linhas:
            d = dict(l)
            d["custo_usd"] = sum(
                (Decimal(c) for c in d.pop("custos").split()),
                Decimal(0))
            saida.append(d)
        return saida
