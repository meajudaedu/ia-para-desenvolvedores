"""As duas tarefas do laboratório: uma de programação e uma de extração de dados."""

PROGRAMACAO = """Escreva uma função Python com esta assinatura:

def calcular_frete(peso_kg: float, uf: str) -> float

Regras de frete da Distribuidora Aurora:
1. Até 5 kg, o frete é R$ 25,00.
2. Acima de 5 kg, soma R$ 4,00 por kg adicional; frações de kg contam como 1 kg inteiro.
3. Entregas em GO e DF não têm acréscimo; nas demais UFs, o frete total tem acréscimo de 20%.
4. A UF pode vir em minúsculas.
5. Peso menor ou igual a zero levanta ValueError.
6. O resultado é arredondado para 2 casas decimais.

Responda só com o código, num bloco ```python, sem explicações."""

# Casos de teste ocultos: o modelo não os vê.
TESTES_FRETE = """
import math
assert calcular_frete(3, "GO") == 25.0
assert calcular_frete(5, "DF") == 25.0
assert calcular_frete(5.2, "GO") == 29.0
assert calcular_frete(7, "go") == 33.0
assert calcular_frete(7, "TO") == 39.6
assert calcular_frete(0.5, "MG") == 30.0
for invalido in (0, -1):
    try:
        calcular_frete(invalido, "GO")
    except ValueError:
        pass
    else:
        raise AssertionError("peso inválido aceito")
print("OK")
"""

EXTRACAO = """Extraia os dados do pedido abaixo e responda só com um JSON neste formato:
{"cliente": str, "itens": [{"sku": str, "quantidade": int}], "entrega_ate": "AAAA-MM-DD"}

E-mail recebido em 14/12/2026:
---
Bom dia, aqui é a Carla, do Hotel Serra Azul.
Precisamos repor para o fim de semana: 12 galões de detergente neutro (LIM-001),
6 fardos de papel toalha PAP-001 e meia dúzia de pacotes de saco de lixo 100 L, código DES-003.
Se possível, entregar até sexta-feira, dia 18.
Obrigada!
---"""

GABARITO_EXTRACAO = {
    "cliente": "Hotel Serra Azul",
    "itens": [{"sku": "LIM-001", "quantidade": 12}, {"sku": "PAP-001", "quantidade": 6},
              {"sku": "DES-003", "quantidade": 6}],
    "entrega_ate": "2026-12-18",
}
