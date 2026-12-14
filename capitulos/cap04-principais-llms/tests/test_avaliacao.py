from decimal import Decimal

from aurora_ia import Preco, ProvedorSimulado
from cap04.avaliar import avaliar_extracao, avaliar_programacao
from cap04.comparar import avaliar_modelo

CODIGO_CERTO = '''```python
import math

def calcular_frete(peso_kg: float, uf: str) -> float:
    if peso_kg <= 0:
        raise ValueError("peso inválido")
    frete = 25.0 + max(0, math.ceil(peso_kg) - 5) * 4.0
    if uf.upper() not in ("GO", "DF"):
        frete *= 1.2
    return round(frete, 2)
```'''

CODIGO_ERRADO = CODIGO_CERTO.replace("math.ceil(peso_kg)", "peso_kg")   # esquece de arredondar o peso

JSON_CERTO = ('{"cliente": "Hotel Serra Azul", "entrega_ate": "2026-12-18", "itens": ['
              '{"sku": "LIM-001", "quantidade": 12}, {"sku": "PAP-001", "quantidade": 6}, '
              '{"sku": "DES-003", "quantidade": 6}]}')


def test_codigo_certo_passa_nos_testes_ocultos():
    nota, aderente, _ = avaliar_programacao(CODIGO_CERTO)
    assert nota == 1.0 and aderente


def test_codigo_com_regra_errada_e_reprovado():
    nota, _, obs = avaliar_programacao(CODIGO_ERRADO)
    assert nota == 0.0 and "AssertionError" in obs


def test_explicacao_fora_do_bloco_baixa_a_aderencia():
    _, aderente, _ = avaliar_programacao("Claro! Aqui está:\n" + CODIGO_CERTO)
    assert not aderente


def test_codigo_que_trava_e_interrompido():
    nota, _, obs = avaliar_programacao("```python\nwhile True:\n    pass\n```", timeout=1)
    assert nota == 0.0 and obs == "tempo esgotado"


def test_extracao_completa_e_parcial():
    assert avaliar_extracao(JSON_CERTO)[0] == 1.0
    # "meia dúzia" lida como 1: perde um campo
    parcial = JSON_CERTO.replace('"DES-003", "quantidade": 6', '"DES-003", "quantidade": 1')
    assert avaliar_extracao(parcial)[0] == 0.8


def test_json_cercado_de_texto_vale_mas_perde_aderencia():
    nota, aderente, _ = avaliar_extracao("Segue o JSON:\n" + JSON_CERTO)
    assert nota == 1.0 and not aderente


def test_comparacao_calcula_custo_medio():
    p = ProvedorSimulado([CODIGO_CERTO, CODIGO_CERTO])
    linha = avaliar_modelo(p, "simulado-1", "programação", 2, Preco(Decimal("1"), Decimal("4")))
    assert linha["nota"] == 1.0 and linha["aderencia"] == 1.0 and linha["custo_usd"] > 0
