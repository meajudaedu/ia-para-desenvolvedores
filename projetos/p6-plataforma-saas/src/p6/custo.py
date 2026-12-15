"""Custo por pergunta e por mês, empresa por empresa (cap24).

    uv run python -m p6.custo

Mede os tokens de cada pergunta do conjunto dourado passando pela
plataforma (provedor gravado, contagem aproximada do aurora_ia) e
projeta o mês com o volume da simulação. A Boreal roda no modelo
local: o custo dela é o servidor dedicado, não o token.
"""
import tempfile
from decimal import Decimal
from pathlib import Path

from cap21.empresas import Contexto
from cap24.precos import carregar as carregar_precos
from cap24.viabilidade import carregar_negocio, estimar_mensal

from .plataforma import Plataforma
from .respostas import itens
from .simular import POR_DIA

DIAS = 22
MODELOS = ["claude-sonnet-5-5", "claude-haiku-5-5"]


def medir(p: Plataforma) -> dict[str, tuple[int, int, int]]:
    """Por empresa: perguntas, média de entrada e de saída."""
    saida = {}
    for id_, inq in p.inquilinos.items():
        entrada = soma_saida = n = 0
        for it in itens(inq):
            p.perguntar(Contexto(id_, "custo"), it.pergunta)
            u = p.assistentes[id_].provedor.ultima
            if u:
                entrada += u.tokens_entrada
                soma_saida += u.tokens_saida
                n += 1
        saida[id_] = (n, entrada // max(n, 1),
                      soma_saida // max(n, 1))
    return saida


def main() -> None:
    tabela = carregar_precos()
    neg = carregar_negocio()
    cotacao = Decimal(neg["cotacao_usd_brl"])
    with tempfile.TemporaryDirectory() as tmp:
        p = Plataforma(Path(tmp))
        medidas = medir(p)
    print(f"preços de {tabela.consultado_em}; cotação R$ {cotacao};"
          f" {DIAS} dias úteis")
    for id_, (n, ent, sai) in medidas.items():
        inq = p.inquilinos[id_]
        dia = POR_DIA[id_]
        print(f"{id_}: {n} chamadas ao modelo em "
              f"{len(itens(inq))} perguntas; {ent} tokens de entrada"
              f" e {sai} de saída por chamada; {dia} perguntas/dia")
        if not inq.na_nuvem:
            fixo = Decimal(neg["fixos"]["dedicados"].get(id_, 0))
            print(f"  modelo local: R$ {fixo} por mês de servidor "
                  f"dedicado; mensalidade R$ {inq.plano.mensal_brl}")
            continue
        for modelo in MODELOS:
            mes = estimar_mensal(tabela.modelos[modelo], dia, DIAS,
                                 ent, sai)
            print(f"  {modelo:18} US$ {mes:6.2f} por mês "
                  f"(R$ {mes * cotacao:6.2f}), "
                  f"US$ {mes / dia / DIAS:.5f} por pergunta")
        if inq.plano.orcamento_usd:
            uma = estimar_mensal(tabela.modelos[MODELOS[0]], 1, 1,
                                 ent, sai)
            print(f"  orçamento US$ {inq.plano.orcamento_usd}: cabem"
                  f" {int(inq.plano.orcamento_usd / uma)} perguntas"
                  f" no modelo principal")


if __name__ == "__main__":
    main()
