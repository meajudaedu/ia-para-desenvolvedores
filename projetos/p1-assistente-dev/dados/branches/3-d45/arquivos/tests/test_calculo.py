from decimal import Decimal

import pytest

from frete import CidadeSemEntrega, calcular_frete


def test_tabela_por_cidade():
    assert calcular_frete("Brasília", Decimal("100")) == Decimal(
        "80.00")


def test_cidade_sem_entrega():
    with pytest.raises(CidadeSemEntrega):
        calcular_frete("Palmas", Decimal("100"))


def test_goiania_a_partir_de_1500_tem_frete_gratis():
    assert calcular_frete("Goiânia", Decimal("1500.01")) == Decimal(
        "0.00")
    assert calcular_frete("Goiânia", Decimal("1499.99")) == Decimal(
        "45.00")
