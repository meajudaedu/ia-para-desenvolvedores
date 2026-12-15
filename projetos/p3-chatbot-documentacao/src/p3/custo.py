"""Custo estimado por pergunta e por mês (capítulo 24).

    uv run python -m p3.custo

Mede os tokens de cada prompt rodando a avaliação (respostas
gravadas; a contagem é a aproximação do aurora_ia) e aplica os
preços consultados no capítulo 24. A reescrita só roda quando a
conversa já tem histórico; a resposta só roda quando a busca
passa do limiar e o acesso confere.
"""
from collections import defaultdict
from decimal import Decimal

from cap07.biblioteca import renderizar
from cap24.precos import carregar as carregar_precos
from cap24.viabilidade import estimar_mensal

from .avaliar import rodar
from .montagem import criar_chatbot

PERGUNTAS_DIA = 150       # uns 300 colaboradores, metade pergunta
DIAS = 22
COMBINACOES = [
    ("claude-sonnet-5-5", "claude-haiku-5-5"),
    ("claude-haiku-5-5", "claude-haiku-5-5"),
    ("gpt-6.2-sol", "gpt-6-luna"),
]


class Contador:
    """Repassa as chamadas e soma tokens por prompt."""

    def __init__(self, provedor, sistema_condensar: str) -> None:
        self.provedor, self.sistema = provedor, sistema_condensar
        self.uso = defaultdict(lambda: [0, 0, 0])

    def gerar(self, mensagens, **kw):
        r = self.provedor.gerar(mensagens, **kw)
        papel = ("condensar" if mensagens[0].conteudo == self.sistema
                 else "responder")
        u = self.uso[papel]
        u[0] += 1
        u[1] += r.tokens_entrada
        u[2] += r.tokens_saida
        return r


def medir() -> tuple[dict, int]:
    bot = criar_chatbot()
    sistema = renderizar(bot.condensar, historico="",
                         pergunta="")[0].conteudo
    bot.provedor = Contador(bot.provedor, sistema)
    turnos = len(rodar(bot))
    return dict(bot.provedor.uso), turnos


def main() -> None:
    tabela = carregar_precos()
    uso, turnos = medir()
    for papel, (n, e, s) in sorted(uso.items()):
        print(f"{papel:10} {n:2d} chamadas em {turnos} turnos; "
              f"média {e // n} tokens de entrada, {s // n} de saída")
    print(f"volume: {PERGUNTAS_DIA} perguntas por dia, {DIAS} dias;"
          f" preços de {tabela.consultado_em}")
    for responde, reescreve in COMBINACOES:
        total = Decimal(0)
        for papel, modelo in (("responder", responde),
                              ("condensar", reescreve)):
            n, e, s = uso[papel]
            fracao = Decimal(n) / turnos  # nem todo turno chama
            total += fracao * estimar_mensal(
                tabela.modelos[modelo], PERGUNTAS_DIA, DIAS,
                e // n, s // n)
        print(f"  responde {responde:18} reescreve {reescreve:17}"
              f" US$ {total:6.2f} por mês, "
              f"US$ {total / (PERGUNTAS_DIA * DIAS):.5f} por pergunta")


if __name__ == "__main__":
    main()
