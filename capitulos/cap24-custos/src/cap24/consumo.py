"""Registro de consumo no PostgreSQL e as consultas do painel.

Uma linha por chamada ao modelo. O custo é gravado no momento da
chamada, com a data da tabela de preços usada, para que uma troca
de preço não reescreva o passado.
"""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

import psycopg
from psycopg.rows import dict_row

from cap24.precos import Tabela, Uso

ESQUEMA = """
CREATE TABLE IF NOT EXISTS consumo (
    id             bigserial PRIMARY KEY,
    momento        timestamptz NOT NULL,
    empresa        text NOT NULL,
    usuario        text NOT NULL,
    funcionalidade text NOT NULL,
    processo       text,
    modelo         text NOT NULL,
    tokens_entrada int NOT NULL,
    cache_lido     int NOT NULL DEFAULT 0,
    cache_gravado  int NOT NULL DEFAULT 0,
    tokens_saida   int NOT NULL,
    buscas         int NOT NULL DEFAULT 0,
    custo_usd      numeric(14, 8) NOT NULL,
    sem_cache_usd  numeric(14, 8) NOT NULL,
    tabela         date NOT NULL
);
CREATE INDEX IF NOT EXISTS consumo_empresa_momento
    ON consumo (empresa, momento);
"""

COLUNAS = ("momento", "empresa", "usuario", "funcionalidade",
           "processo", "modelo", "tokens_entrada", "cache_lido",
           "cache_gravado", "tokens_saida", "buscas", "custo_usd",
           "sem_cache_usd", "tabela")


@dataclass(frozen=True)
class Chamada:
    momento: datetime
    empresa: str
    usuario: str
    funcionalidade: str
    processo: str | None
    modelo: str
    uso: Uso


def linha(c: Chamada, tabela: Tabela) -> tuple:
    u = c.uso
    return (c.momento, c.empresa, c.usuario, c.funcionalidade,
            c.processo, c.modelo, u.entrada, u.cache_lido,
            u.cache_gravado, u.saida, u.buscas,
            tabela.custo(c.modelo, u),
            tabela.custo_sem_cache(c.modelo, u),
            tabela.consultado_em)


def conectar(url: str) -> psycopg.Connection:
    con = psycopg.connect(url, autocommit=True,
                          row_factory=dict_row)
    con.execute(ESQUEMA)
    return con


def gravar(con: psycopg.Connection, chamadas, tabela: Tabela
           ) -> int:
    """Grava em lote com COPY, o jeito rápido do PostgreSQL."""
    n = 0
    sql = f"COPY consumo ({', '.join(COLUNAS)}) FROM STDIN"
    with con.cursor() as cur, cur.copy(sql) as copia:
        for c in chamadas:
            copia.write_row(linha(c, tabela))
            n += 1
    return n


PERIODO = "momento >= %(de)s AND momento < %(ate)s"

POR_EMPRESA = f"""
SELECT empresa,
       count(*) AS chamadas,
       count(DISTINCT usuario)
           FILTER (WHERE usuario <> 'sistema') AS usuarios,
       sum(custo_usd) AS custo,
       sum(sem_cache_usd) AS sem_cache
FROM consumo WHERE {PERIODO}
GROUP BY empresa ORDER BY custo DESC
"""

POR_USUARIO = f"""
SELECT usuario, count(*) AS chamadas, sum(custo_usd) AS custo
FROM consumo WHERE empresa = %(empresa)s AND {PERIODO}
GROUP BY usuario ORDER BY custo DESC
"""

POR_FUNCIONALIDADE = f"""
SELECT funcionalidade,
       count(*) AS chamadas,
       count(DISTINCT processo) AS processos,
       sum(custo_usd) AS custo,
       sum(custo_usd) / NULLIF(count(DISTINCT processo), 0)
           AS por_processo
FROM consumo WHERE empresa = %(empresa)s AND {PERIODO}
GROUP BY funcionalidade ORDER BY custo DESC
"""

POR_DIA = f"""
SELECT momento::date AS dia, count(*) AS chamadas,
       sum(custo_usd) AS custo
FROM consumo WHERE empresa = %(empresa)s AND {PERIODO}
GROUP BY dia ORDER BY dia
"""


def consultar(con, sql: str, de: date, ate: date,
              empresa: str | None = None) -> list[dict]:
    """`ate` não entra: de 1º/11 a 1º/12 é o mês de novembro."""
    params = {"de": de, "ate": ate, "empresa": empresa}
    return con.execute(sql, params).fetchall()


def gasto_desde(con, empresa: str, desde: datetime) -> Decimal:
    r = con.execute(
        "SELECT coalesce(sum(custo_usd), 0) AS total "
        "FROM consumo WHERE empresa = %s AND momento >= %s",
        (empresa, desde)).fetchone()
    return r["total"]
