"""Desconto por volume nos pedidos da Aurora.

TAREFA DO LABORATÓRIO 6 (para o agente):
  Implementar desconto_por_volume(quantidade) com as faixas:
    até 9 unidades: 0%; de 10 a 49: 5%; de 50 a 99: 8%; 100 ou mais: 12%.
  Quantidade menor que 1 levanta ValueError.
  E total_com_desconto(sku, quantidade) = preço da tabela x quantidade, menos o desconto,
  arredondado para centavos (ROUND_HALF_UP).
"""
from decimal import Decimal


def desconto_por_volume(quantidade: int) -> Decimal:
    raise NotImplementedError


def total_com_desconto(sku: str, quantidade: int) -> Decimal:
    raise NotImplementedError
