"""Controles de custo: orçamento, limite de taxa e roteamento.

Os três ficam antes da chamada ao modelo. O orçamento olha o
gasto do mês; o limite de taxa olha o ritmo do último minuto; o
roteamento escolhe o modelo mais barato que dá conta da tarefa.
"""
import time
from dataclasses import dataclass, field
from decimal import Decimal

ALERTA = Decimal("0.8")

# Tarefa -> modelo normal e modelo de economia. O de economia
# entra quando a empresa passa de 80% do orçamento.
ROTAS = {
    "extracao": ("gpt-6-luna", "gpt-6-luna"),
    "classificacao": ("claude-haiku-5-5", "claude-haiku-5-5"),
    "resposta": ("claude-sonnet-5-5", "claude-haiku-5-5"),
    "agente": ("claude-sonnet-5-5", "claude-sonnet-5-5"),
}


class OrcamentoEsgotado(Exception):
    pass


class TaxaExcedida(Exception):
    pass


@dataclass(frozen=True)
class Orcamento:
    limite: Decimal          # dólares por mês

    def situacao(self, gasto: Decimal) -> str:
        if gasto >= self.limite:
            return "bloqueado"
        if gasto >= self.limite * ALERTA:
            return "alerta"
        return "normal"


@dataclass
class LimiteDeTaxa:
    """Balde de fichas por empresa: `por_minuto` fichas, que se
    repõem aos poucos. Uma empresa não gasta as da outra."""
    por_minuto: int
    _baldes: dict = field(default_factory=dict)

    def permitir(self, empresa: str,
                 agora: float | None = None) -> bool:
        agora = time.monotonic() if agora is None else agora
        cheio = self.por_minuto
        fichas, antes = self._baldes.get(empresa, (cheio, agora))
        fichas = min(cheio, fichas + (agora - antes) * cheio / 60)
        if fichas < 1:
            self._baldes[empresa] = (fichas, agora)
            return False
        self._baldes[empresa] = (fichas - 1, agora)
        return True


def escolher_modelo(tarefa: str, situacao: str) -> str:
    if situacao == "bloqueado":
        raise OrcamentoEsgotado(tarefa)
    normal, economia = ROTAS[tarefa]
    return economia if situacao == "alerta" else normal


@dataclass
class Placar:
    aceitas: int = 0
    taxa: int = 0
    orcamento: int = 0
    custo: Decimal = Decimal(0)


def reprocessar(linhas, orcamentos: dict[str, Orcamento],
                limite: LimiteDeTaxa) -> dict[str, Placar]:
    """Passa o mês gravado pelos controles, em ordem de horário,
    e conta o que teria sido aceito e recusado."""
    placares: dict[str, Placar] = {}
    for ln in sorted(linhas, key=lambda x: x["momento"]):
        emp = ln["empresa"]
        p = placares.setdefault(emp, Placar())
        orc = orcamentos.get(emp)
        if orc and orc.situacao(p.custo) == "bloqueado":
            p.orcamento += 1
        elif not limite.permitir(emp,
                                 ln["momento"].timestamp()):
            p.taxa += 1
        else:
            p.aceitas += 1
            p.custo += ln["custo_usd"]
    return placares
