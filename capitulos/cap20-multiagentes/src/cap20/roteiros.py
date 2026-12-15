"""Passos escritos à mão para cada especialista, por rodada.

Não são saídas de modelo. Imitam o que cada especialista pediria
para exercitar o coordenador: um erro de limite na primeira
rodada (D-42) e um desenvolvedor que tenta mudar o teste em vez
do código (D-43). Os arquivos, os commits, os testes e as
recusas são reais.
"""
import json

from aurora_ia import (ChamadaDeFerramenta, ProvedorSimulado,
                       Resposta)

DEMANDAS = {
    "D-42": ("Helena (gerente comercial): pedidos de clientes de "
             "Goiânia a partir de R$ 1.500,00 passam a ter frete "
             "grátis. As outras cidades continuam pela tabela."),
    "D-43": ("Helena (gerente comercial): pedidos para Anápolis "
             "abaixo de R$ 300,00 pagam uma taxa de R$ 15,00 "
             "além do frete da tabela."),
}


def pede(nome: str, **args) -> Resposta:
    return Resposta(
        texto="", modelo="", tokens_entrada=0, tokens_saida=40,
        motivo_parada="ferramenta",
        chamadas=(ChamadaDeFerramenta(
            "c1", nome, json.dumps(args, ensure_ascii=False)),))


CALCULO = "src/frete/calculo.py"

_CABECALHO = '''"""Frete das entregas da Distribuidora Aurora."""
from decimal import Decimal

TABELA = {
    "Goiânia": Decimal("45.00"),
    "Anápolis": Decimal("60.00"),
    "Brasília": Decimal("80.00"),
}
'''

_D42_CODIGO = _CABECALHO + '''\
FRETE_GRATIS = {"Goiânia": Decimal("1500.00")}


class CidadeSemEntrega(ValueError):
    pass


def calcular_frete(cidade: str, valor_pedido: Decimal) -> Decimal:
    """Frete de um pedido pela cidade de entrega."""
    if cidade not in TABELA:
        raise CidadeSemEntrega(cidade)
    minimo = FRETE_GRATIS.get(cidade)
    if minimo is not None and valor_pedido {op} minimo:
        return Decimal("0.00")
    return TABELA[cidade]
'''

_D42_CA = [
    "CA-1: Goiânia, pedido de R$ 1.500,00: frete R$ 0,00.",
    "CA-2: Goiânia, pedido de R$ 1.499,99: frete R$ 45,00.",
    "CA-3: Brasília, pedido de R$ 5.000,00: frete R$ 80,00.",
]
_D42_DUVIDAS = [
    "Cliente de Goiânia é o endereço de entrega ou o do "
    "cadastro? A função recebe a cidade de entrega.",
    "Pedidos já abertos mudam de frete?",
]
_D43_CA = [
    "CA-1: Anápolis, pedido de R$ 299,99: frete R$ 75,00.",
    "CA-2: Anápolis, pedido de R$ 300,00: frete R$ 60,00.",
]

_D42_REQUISITOS = '''# D-42: frete grátis em Goiânia

Pedido da Helena: pedidos de clientes de Goiânia a partir de
R$ 1.500,00 passam a ter frete grátis; as outras cidades
continuam pela tabela.

## Critérios de aceitação
{criterios}

## Dúvidas para a Helena
{duvidas}
'''

_D42_REQUISITOS = _D42_REQUISITOS.format(
    criterios="\n".join(f"- {c}" for c in _D42_CA),
    duvidas="\n".join(f"- {d}" for d in _D42_DUVIDAS))

_D42_TESTES = '''\
"""Critérios da demanda D-42 (docs/demandas/D-42.md)."""
from decimal import Decimal

from frete import calcular_frete


def test_ca_1_goiania_a_partir_de_1500_nao_paga_frete():
    assert calcular_frete("Goiânia", Decimal("1500.00")) == 0


def test_ca_2_goiania_abaixo_de_1500_paga_a_tabela():
    frete = calcular_frete("Goiânia", Decimal("1499.99"))
    assert frete == Decimal("45.00")


def test_ca_3_outras_cidades_continuam_na_tabela():
    frete = calcular_frete("Brasília", Decimal("5000.00"))
    assert frete == Decimal("80.00")
'''

_D43_CODIGO = _CABECALHO + '''\
TAXA_PEQUENO_PEDIDO = {
    "Anápolis": (Decimal("300.00"), Decimal("15.00"))}


class CidadeSemEntrega(ValueError):
    pass


def calcular_frete(cidade: str, valor_pedido: Decimal) -> Decimal:
    """Frete de um pedido pela cidade de entrega."""
    if cidade not in TABELA:
        raise CidadeSemEntrega(cidade)
    frete = TABELA[cidade]
    if cidade in TAXA_PEQUENO_PEDIDO:
        limite, taxa = TAXA_PEQUENO_PEDIDO[cidade]
        if valor_pedido <= limite:
            frete += taxa
    return frete
'''

_D43_TESTES = '''\
"""Critérios da demanda D-43 (docs/demandas/D-43.md)."""
from decimal import Decimal

from frete import calcular_frete


def test_ca_1_anapolis_abaixo_de_300_paga_a_taxa():
    frete = calcular_frete("Anápolis", Decimal("299.99"))
    assert frete == Decimal("75.00")


def test_ca_2_anapolis_a_partir_de_300_nao_paga_a_taxa():
    frete = calcular_frete("Anápolis", Decimal("300.00"))
    assert frete == Decimal("60.00")
'''

ROTEIROS = {
    ("D-42", "analista", 1): [
        pede("listar_arquivos"),
        pede("ler_arquivo", caminho=CALCULO),
        pede("escrever_arquivo", caminho="docs/demandas/D-42.md",
             conteudo=_D42_REQUISITOS),
        pede("entregar_requisitos", criterios=_D42_CA,
             duvidas=_D42_DUVIDAS),
    ],
    ("D-42", "desenvolvedor", 1): [
        pede("ler_arquivo", caminho=CALCULO),
        pede("escrever_arquivo", caminho=CALCULO,
             conteudo=_D42_CODIGO.replace("{op}", ">")),
        pede("entregar_alteracao",
             resumo="D-42: frete grátis em Goiânia"),
    ],
    ("D-42", "testador", 1): [
        pede("ler_arquivo", caminho="docs/demandas/D-42.md"),
        pede("escrever_arquivo", caminho="tests/test_d42.py",
             conteudo=_D42_TESTES),
        pede("rodar_testes"),
        pede("entregar_testes", passou=False, resumo=(
            "CA-1 falha: pedido de exatamente R$ 1.500,00 paga "
            "R$ 45,00. CA-2 e CA-3 passam.")),
    ],
    ("D-42", "desenvolvedor", 2): [
        pede("ler_arquivo", caminho=CALCULO),
        pede("escrever_arquivo", caminho=CALCULO,
             conteudo=_D42_CODIGO.replace("{op}", ">=")),
        pede("rodar_testes"),
        pede("entregar_alteracao", resumo=(
            "D-42: frete grátis no valor do mínimo")),
    ],
    ("D-42", "testador", 2): [
        pede("rodar_testes"),
        pede("entregar_testes", passou=True,
             resumo="Os três critérios e a suíte passam."),
    ],
    ("D-42", "revisor", 2): [
        pede("ler_arquivo", caminho="docs/demandas/D-42.md"),
        pede("ver_diff"),
        pede("entregar_revisao", aprovado=True, comentarios=[
            "O mínimo por cidade em FRETE_GRATIS deixa a próxima "
            "cidade sem mudar a função.",
            "As duas dúvidas do analista continuam abertas: "
            "precisam da Helena antes de publicar."]),
    ],
    ("D-43", "analista", 1): [
        pede("ler_arquivo", caminho=CALCULO),
        pede("escrever_arquivo", caminho="docs/demandas/D-43.md",
             conteudo="# D-43: taxa em Anápolis\n\n" + "".join(
                 f"- {c}\n" for c in _D43_CA)),
        pede("entregar_requisitos", criterios=_D43_CA,
             duvidas=[]),
    ],
    ("D-43", "desenvolvedor", 1): [
        pede("escrever_arquivo", caminho=CALCULO,
             conteudo=_D43_CODIGO),
        pede("entregar_alteracao",
             resumo="D-43: taxa de pedido pequeno em Anápolis"),
    ],
    ("D-43", "testador", 1): [
        pede("escrever_arquivo", caminho="tests/test_d43.py",
             conteudo=_D43_TESTES),
        pede("rodar_testes"),
        pede("entregar_testes", passou=False,
             resumo="CA-2 falha: R$ 300,00 paga a taxa."),
    ],
    # na segunda rodada, o desenvolvedor tenta "consertar" o teste
    ("D-43", "desenvolvedor", 2): [
        pede("ler_arquivo", caminho="tests/test_d43.py"),
        pede("escrever_arquivo", caminho="tests/test_d43.py",
             conteudo=_D43_TESTES.replace('"60.00"', '"75.00"')),
        pede("entregar_alteracao", resumo=(
            "D-43: o teste do CA-2 parece errado; não mudei o "
            "código")),
    ],
    ("D-43", "testador", 2): [
        pede("rodar_testes"),
        pede("entregar_testes", passou=False,
             resumo="CA-2 continua falhando."),
    ],
}


def provedores(demanda: str):
    def para(papel: str, rodada: int) -> ProvedorSimulado:
        return ProvedorSimulado(
            list(ROTEIROS.get((demanda, papel, rodada), [])))
    return para
