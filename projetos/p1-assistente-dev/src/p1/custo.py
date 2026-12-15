"""Custo estimado do assistente por mês (capítulo 24).

    uv run python -m p1.custo

Mede os tokens médios por branch nos cinco cenários e multiplica
pelo volume da Aurora. Os tokens das gravações são aproximados
(caracteres / 4); com um modelo real, use o uso que a API devolve.
"""
import tempfile
from decimal import Decimal
from pathlib import Path

from cap24.precos import carregar
from cap24.viabilidade import estimar_mensal

from . import cenarios
from .assistente import revisar_branch
from .gravado import ProvedorGravado
from .revisor import Cache

BRANCHES_DIA = 12      # 3 pessoas e a equipe de agentes
DIAS = 22
MODELOS = ("claude-sonnet-5-5", "gpt-6.2-sol",
           "claude-haiku-5-5", "gpt-6-luna")


def medir() -> tuple[int, int]:
    """Tokens de entrada e de saída médios por branch."""
    provedor = ProvedorGravado(cenarios.DADOS / "gravacoes.yaml")
    tabela = carregar()
    entrada = saida = 0
    nomes = cenarios.nomes()
    with tempfile.TemporaryDirectory() as tmp:
        for nome in nomes:
            repo = cenarios.preparar(Path(tmp), nome)
            r = revisar_branch(repo, provedor, "gravado", Cache(),
                               tabela, MODELOS[0],
                               cenarios.descricao(nome))
            entrada += r.tokens_entrada
            saida += r.tokens_saida
    return entrada // len(nomes), saida // len(nomes)


def main() -> None:
    tabela = carregar()
    entrada, saida = medir()
    print(f"média por branch: {entrada} tokens de entrada, "
          f"{saida} de saída")
    print(f"volume: {BRANCHES_DIA} branches por dia, {DIAS} dias")
    print(f"preços consultados em {tabela.consultado_em}")
    print(f"  {'modelo':18} {'por mês':>10} {'branch 10x maior':>18}")
    for modelo in MODELOS:
        mes = estimar_mensal(tabela.modelos[modelo], BRANCHES_DIA,
                             DIAS, entrada, saida)
        grande = estimar_mensal(tabela.modelos[modelo],
                                BRANCHES_DIA, DIAS, entrada * 10,
                                saida * 3)
        print(f"  {modelo:18} US$ {mes:6.2f} {'US$':>11} "
              f"{grande:6.2f}")
    print("Arquivo sem mudança sai do cache e não volta ao modelo.")


if __name__ == "__main__":
    main()
