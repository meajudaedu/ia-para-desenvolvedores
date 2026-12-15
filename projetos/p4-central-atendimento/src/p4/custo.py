"""Custo estimado por chamado e por mês (capítulo 24).

    uv run python -m p4.custo

Mede os tokens do prompt sugerir-resposta no dia simulado
(rascunhos gravados; a contagem é a aproximação do aurora_ia) e
aplica os preços consultados no capítulo 24. Só gera quem passa
do limiar e tem cliente identificado; repetir tarefa não gera.
"""
import tempfile
from decimal import Decimal
from pathlib import Path

from cap24.precos import carregar as carregar_precos
from cap24.viabilidade import estimar_mensal

from . import cenario

CHAMADOS_DIA = 150
DIAS = 22
MODELOS = ["claude-sonnet-5-5", "claude-haiku-5-5", "gpt-6.2-sol",
           "gpt-6-luna"]


class Contador:
    def __init__(self, provedor) -> None:
        self.provedor = provedor
        self.n = self.entrada = self.saida = 0

    def gerar(self, mensagens, **kw):
        r = self.provedor.gerar(mensagens, **kw)
        self.n += 1
        self.entrada += r.tokens_entrada
        self.saida += r.tokens_saida
        return r


def medir() -> tuple[Contador, int]:
    with tempfile.TemporaryDirectory() as pasta:
        c = cenario.montar(Path(pasta), falhas=0)
        c.sugeridor.provedor = conta = Contador(c.sugeridor.provedor)
        cenario.receber_tudo(c, Path(pasta))
        c.esvaziar()
        total = cenario.um(c.con, "SELECT count(*) FROM chamados")
    return conta, total


def main() -> None:
    tabela = carregar_precos()
    conta, total = medir()
    e, s = conta.entrada // conta.n, conta.saida // conta.n
    fracao = Decimal(conta.n) / total
    print(f"{conta.n} gerações em {total} chamados; média {e} tokens"
          f" de entrada e {s} de saída por geração")
    print(f"volume: {CHAMADOS_DIA} chamados por dia, {DIAS} dias;"
          f" preços de {tabela.consultado_em}")
    for modelo in MODELOS:
        mes = fracao * estimar_mensal(tabela.modelos[modelo],
                                      CHAMADOS_DIA, DIAS, e, s)
        print(f"  {modelo:18} US$ {mes:6.2f} por mês, "
              f"US$ {mes / (CHAMADOS_DIA * DIAS):.5f} por chamado")


if __name__ == "__main__":
    main()
