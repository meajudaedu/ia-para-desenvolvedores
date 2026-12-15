"""O painel no terminal.

    uv run python -m cap24.relatorio
    uv run python -m cap24.relatorio --empresa aurora
    uv run python -m cap24.relatorio --viabilidade
    uv run python -m cap24.relatorio --roteamento
    uv run python -m cap24.relatorio --controles
"""
import argparse
import os
from datetime import date
from decimal import Decimal

from cap24 import consumo, viabilidade
from cap24.controles import LimiteDeTaxa, Orcamento, reprocessar
from cap24.painel import unidades
from cap24.precos import Uso, carregar

DE, ATE = date(2026, 11, 1), date(2026, 12, 1)

SOMAS = """
SELECT sum(tokens_entrada) AS entrada, sum(tokens_saida) AS saida,
       sum(cache_lido) AS lido, sum(cache_gravado) AS gravado,
       sum(buscas) AS buscas, sum(custo_usd) AS custo
FROM consumo WHERE empresa = %s AND funcionalidade = %s
  AND momento >= %s AND momento < %s
"""


def empresas(con) -> None:
    print(f"{'empresa':8} {'chamadas':>8} {'usuários':>8} "
          f"{'custo US$':>10} {'por usuário':>11} {'cache':>8}")
    linhas = consumo.consultar(con, consumo.POR_EMPRESA, DE, ATE)
    for e in linhas:
        pu = viabilidade.por(e["custo"], e["usuarios"])
        eco = e["sem_cache"] - e["custo"]
        print(f"{e['empresa']:8} {e['chamadas']:>8} "
              f"{e['usuarios']:>8} {e['custo']:>10.2f} "
              f"{pu:>11.2f} {eco:>8.2f}")


def detalhe(con, empresa: str) -> None:
    print(f"{'funcionalidade':14} {'chamadas':>8} "
          f"{'processos':>9} {'custo US$':>10} "
          f"{'por processo':>12}")
    for f in consumo.consultar(con, consumo.POR_FUNCIONALIDADE,
                               DE, ATE, empresa):
        pp = f["por_processo"]
        pp = f"{pp:.5f}" if pp is not None else "-"
        print(f"{f['funcionalidade']:14} {f['chamadas']:>8} "
              f"{f['processos']:>9} {f['custo']:>10.2f} "
              f"{pp:>12}")
    print()
    for u in consumo.consultar(con, consumo.POR_USUARIO,
                               DE, ATE, empresa):
        print(f"{u['usuario']:14} {u['chamadas']:>8} "
              f"{u['custo']:>10.2f}")


def viab(con) -> None:
    neg = viabilidade.carregar_negocio()
    func = consumo.consultar(con, consumo.POR_FUNCIONALIDADE,
                             DE, ATE, "aurora")
    res = viabilidade.avaliar(
        neg, consumo.consultar(con, consumo.POR_EMPRESA, DE, ATE),
        unidades(func))
    print(f"{'empresa':8} {'variável':>9} {'fixo':>8} "
          f"{'total':>8} {'receita':>9} {'margem':>9} "
          f"{'retorno':>7}")
    for r in res:
        print(f"{r.empresa:8} {r.variavel_brl:>9.2f} "
              f"{r.fixo_brl:>8.2f} {r.total_brl:>8.2f} "
              f"{r.receita_brl:>9.2f} {r.margem_brl:>9.2f} "
              f"{r.retorno:>7.2f}")
    print("Valores em R$; cotação de exemplo em negocio.toml.")


def roteamento(con) -> None:
    """O portal da Aurora com outros modelos, mesmos tokens."""
    tab = carregar()
    s = con.execute(SOMAS,
                    ("aurora", "portal", DE, ATE)).fetchone()
    uso = Uso(s["entrada"], s["saida"], s["lido"], s["gravado"],
              s["buscas"])
    print(f"portal da Aurora em novembro: US$ {s['custo']:.2f}")
    for m in ("claude-sonnet-5-5", "claude-haiku-5-5",
              "gpt-6.2-sol", "gpt-6-luna"):
        print(f"  com {m:18} US$ {tab.custo(m, uso):>8.2f}")
    sem = tab.custo_sem_cache("claude-sonnet-5-5", uso)
    print(f"  sem cache (Sonnet)      US$ {sem:>8.2f}")


def controles(con) -> None:
    linhas = con.execute(
        "SELECT momento, empresa, custo_usd FROM consumo "
        "WHERE momento >= %s AND momento < %s",
        (DE, ATE)).fetchall()
    orc = {"cerrado": Orcamento(Decimal(20)),
           "aurora": Orcamento(Decimal(400))}
    placar = reprocessar(linhas, orc, LimiteDeTaxa(60))
    print(f"{'empresa':8} {'aceitas':>8} {'por taxa':>9} "
          f"{'por orçamento':>13} {'custo US$':>10}")
    for emp, p in sorted(placar.items()):
        print(f"{emp:8} {p.aceitas:>8} {p.taxa:>9} "
              f"{p.orcamento:>13} {p.custo:>10.2f}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--empresa")
    ap.add_argument("--viabilidade", action="store_true")
    ap.add_argument("--roteamento", action="store_true")
    ap.add_argument("--controles", action="store_true")
    a = ap.parse_args()
    con = consumo.conectar(os.environ["DATABASE_URL"])
    if a.empresa:
        detalhe(con, a.empresa)
    elif a.viabilidade:
        viab(con)
    elif a.roteamento:
        roteamento(con)
    elif a.controles:
        controles(con)
    else:
        empresas(con)


if __name__ == "__main__":
    main()
