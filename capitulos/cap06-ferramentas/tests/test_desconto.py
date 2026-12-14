from decimal import Decimal

import pytest

from aurora_precos.desconto import desconto_por_volume, total_com_desconto


@pytest.mark.parametrize("quantidade, esperado", [(1, "0"), (9, "0"), (10, "0.05"), (49, "0.05"),
                                                  (50, "0.08"), (99, "0.08"), (100, "0.12")])
def test_faixas_de_desconto(quantidade, esperado):
    assert desconto_por_volume(quantidade) == Decimal(esperado)


def test_quantidade_invalida():
    with pytest.raises(ValueError):
        desconto_por_volume(0)


def test_total_com_desconto_em_centavos():
    # 12 x 38,90 = 466,80; menos 5% = 443,46
    assert total_com_desconto("LIM-001", 12) == Decimal("443.46")
