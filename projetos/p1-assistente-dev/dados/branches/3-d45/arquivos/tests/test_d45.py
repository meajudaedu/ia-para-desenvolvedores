from decimal import Decimal

from frete import calcular_frete


def test_ca_1_brasilia_acima_de_2000_tem_frete_gratis():
    assert calcular_frete("Brasília", Decimal("2500.00")) == Decimal(
        "0.00")


def test_ca_2_brasilia_abaixo_de_2000_paga_tabela():
    assert calcular_frete("Brasília", Decimal("1999.99")) == Decimal(
        "80.00")
