"""Desconto por volume nos pedidos da Aurora.

TAREFA DO LABORATÓRIO 6 (para o agente):
  Implementar desconto_por_volume(quantidade) com as faixas:
    até 9 unidades: 0%; de 10 a 49: 5%; de 50 a 99: 8%; 100 ou mais: 12%.
  Quantidade menor que 1 levanta ValueError.
  E total_com_desconto(sku, quantidade) = preço da tabela x quantidade, menos o desconto,
  arredondado para centavos (ROUND_HALF_UP).
"""
from decimal import ROUND_HALF_UP, Decimal

from .tabela_oficial import PRECOS

FAIXAS = ((100, Decimal("0.12")), (50, Decimal("0.08")), (10, Decimal("0.05")))


def desconto_por_volume(quantidade: int) -> Decimal:
    if quantidade < 1:
        raise ValueError("quantidade deve ser pelo menos 1")
    for minimo, percentual in FAIXAS:
        if quantidade >= minimo:
            return percentual
    return Decimal("0")


def total_com_desconto(sku: str, quantidade: int) -> Decimal:
    bruto = PRECOS[sku] * quantidade
    return (bruto * (1 - desconto_por_volume(quantidade))).quantize(Decimal("0.01"), ROUND_HALF_UP)
