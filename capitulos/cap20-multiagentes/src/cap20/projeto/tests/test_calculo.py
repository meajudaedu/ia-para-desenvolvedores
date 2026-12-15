from decimal import Decimal

import pytest

from frete import CidadeSemEntrega, calcular_frete


def test_tabela_por_cidade():
    assert calcular_frete("Brasília", Decimal("100")) == Decimal(
        "80.00")


def test_cidade_sem_entrega():
    with pytest.raises(CidadeSemEntrega):
        calcular_frete("Palmas", Decimal("100"))
