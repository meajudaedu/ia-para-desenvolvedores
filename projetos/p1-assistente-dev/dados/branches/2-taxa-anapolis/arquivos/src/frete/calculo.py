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
}

# Pedido pequeno: (valor limite, taxa), por cidade (D-43).
TAXA_PEDIDO_PEQUENO = {
    "Anápolis": (Decimal("300.00"), Decimal("15.00")),
}


class CidadeSemEntrega(ValueError):
    pass


def calcular_frete(cidade: str, valor_pedido: Decimal) -> Decimal:
    """Frete de um pedido pela cidade de entrega."""
    if cidade not in TABELA:
        raise CidadeSemEntrega(cidade)
    minimo = FRETE_GRATIS.get(cidade)
    if minimo is not None and valor_pedido >= minimo:
        return Decimal("0.00")
    frete = TABELA[cidade]
    taxa = TAXA_PEDIDO_PEQUENO.get(cidade)
    if taxa is not None and valor_pedido <= taxa[0]:
        frete += taxa[1]
    return frete
