"""Frete das entregas da Distribuidora Aurora."""
from decimal import Decimal

TABELA = {
    "Goiânia": Decimal("45.00"),
    "Anápolis": Decimal("60.00"),
    "Brasília": Decimal("80.00"),
}

# Valor mínimo do pedido para frete grátis, por cidade (D-42).
FRETE_GRATIS = {
    "Goiânia": Decimal("1500.00"),
    "Brasília": Decimal("2000.00"),
}


class CidadeSemEntrega(ValueError):
    pass


def calcular_frete(cidade: str, valor_pedido: Decimal) -> Decimal:
    """Frete de um pedido pela cidade de entrega."""
    if cidade not in TABELA:
        raise CidadeSemEntrega(cidade)
    minimo = FRETE_GRATIS.get(cidade)
    if minimo is not None and valor_pedido > minimo:
        return Decimal("0.00")
    return TABELA[cidade]
