"""Frete das entregas da Distribuidora Aurora."""
from decimal import Decimal

TABELA = {
    "Goiânia": Decimal("45.00"),
    "Anápolis": Decimal("60.00"),
    "Brasília": Decimal("80.00"),
}


class CidadeSemEntrega(ValueError):
    pass


def calcular_frete(cidade: str, valor_pedido: Decimal) -> Decimal:
    """Frete de um pedido pela cidade de entrega."""
    if cidade not in TABELA:
        raise CidadeSemEntrega(cidade)
    return TABELA[cidade]
