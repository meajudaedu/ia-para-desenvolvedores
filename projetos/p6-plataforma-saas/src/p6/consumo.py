"""Uma linha por chamada ao modelo, com o custo gravado na hora.

O mesmo princípio do capítulo 24 (custo do momento da chamada,
com a data da tabela de preços), agora no PostgreSQL da
plataforma. As consultas de uma empresa não repetem o filtro por
empresa: quem filtra é a política de linha. Se alguém esquecer o
WHERE, o banco não entrega a linha de outra empresa (os testes
conferem isso).
"""
from datetime import datetime
from decimal import Decimal

from cap24.precos import Tabela, Uso

from .banco import Banco

MES = "to_char(momento AT TIME ZONE 'UTC', 'YYYY-MM') = %s"
ATENDIDAS = "('respondida', 'sugestao', 'executado')"


class Consumo:
    def __init__(self, banco: Banco, tabela: Tabela) -> None:
        self.banco, self.tabela = banco, tabela

    def custo(self, modelo: str, entrada: int, saida: int
              ) -> Decimal:
        if modelo not in self.tabela.modelos:
            return Decimal(0)        # modelo local: sem cobrança
        return self.tabela.custo(modelo, Uso(entrada, saida=saida))

    def registrar(self, momento: datetime, empresa: str,
                  servico: str, usuario: str, situacao: str,
                  modelo: str, entrada: int, saida: int,
                  versao: str) -> Decimal:
        custo = self.custo(modelo, entrada, saida)
        with self.banco.da_empresa(empresa) as con:
            con.execute(
                "INSERT INTO consumo (momento, servico, usuario,"
                " situacao, modelo, tokens_entrada, tokens_saida,"
                " custo_usd, tabela, versao) VALUES"
                " (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (momento, servico, usuario, situacao, modelo,
                 entrada, saida, custo,
                 str(self.tabela.consultado_em), versao))
        return custo

    def gasto(self, empresa: str, mes: str) -> Decimal:
        """Gasto do mês (AAAA-MM) de uma empresa, somando todos
        os serviços: o orçamento é um só."""
        with self.banco.da_empresa(empresa) as con:
            linha = con.execute(
                "SELECT coalesce(sum(custo_usd), 0) AS total"
                f" FROM consumo WHERE {MES}", (mes,)).fetchone()
        return Decimal(linha["total"])

    RESUMO = ("SELECT empresa, count(*) AS chamadas,"
              " count(*) FILTER (WHERE situacao IN"
              f" {ATENDIDAS}) AS atendidas,"
              " count(DISTINCT usuario) AS usuarios,"
              " coalesce(sum(custo_usd), 0) AS custo_usd"
              f" FROM consumo WHERE {MES}"
              " GROUP BY empresa ORDER BY empresa")

    def resumo(self, mes: str, empresa: str | None = None
               ) -> list[dict]:
        """Com `empresa`, a linha dela; sem, todas (painel)."""
        if empresa is None:
            with self.banco.painel() as con:
                return con.execute(self.RESUMO, (mes,)).fetchall()
        with self.banco.da_empresa(empresa) as con:
            return con.execute(self.RESUMO, (mes,)).fetchall()

    def por_servico(self, mes: str) -> list[dict]:
        """Chamadas e custo por empresa e serviço (painel)."""
        with self.banco.painel() as con:
            return con.execute(
                "SELECT empresa, servico, count(*) AS chamadas,"
                " coalesce(sum(custo_usd), 0) AS custo_usd"
                f" FROM consumo WHERE {MES}"
                " GROUP BY empresa, servico"
                " ORDER BY empresa, servico", (mes,)).fetchall()
