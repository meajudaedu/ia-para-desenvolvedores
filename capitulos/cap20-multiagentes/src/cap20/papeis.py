"""Os quatro especialistas: o que cada um faz e onde pode mexer.

Cada papel recebe só as ferramentas de que precisa e só escreve
nas pastas dele. O desenvolvedor não escreve testes; o testador
não escreve código; o revisor não escreve nada além da decisão.
Nenhum papel roda Git.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Papel:
    nome: str
    instrucoes: str
    ferramentas: tuple[str, ...]
    escreve_em: tuple[str, ...]   # prefixos de caminho
    final: str                    # a ferramenta que entrega
    max_passos: int = 8


LER = ("listar_arquivos", "ler_arquivo")

ANALISTA = Papel(
    "analista",
    "Você é o analista de requisitos. Leia a demanda e o código, "
    "escreva os critérios de aceitação em docs/demandas/ (um "
    "por linha, com id CA-n, dado e resultado esperado) e liste "
    "as dúvidas que só a pessoa que pediu pode responder. Não "
    "decida o que a demanda não diz.",
    LER + ("escrever_arquivo",), ("docs/demandas/",),
    "entregar_requisitos")

DESENVOLVEDOR = Papel(
    "desenvolvedor",
    "Você é o desenvolvedor. Altere o código em src/ para "
    "atender aos critérios. Não altere testes nem requisitos. "
    "Se receber falhas ou comentários, corrija o código.",
    LER + ("escrever_arquivo", "rodar_testes"), ("src/",),
    "entregar_alteracao")

TESTADOR = Papel(
    "testador",
    "Você é o testador. Escreva em tests/ um teste por critério "
    "de aceitação, com o id no nome (test_ca_1_...), rode a "
    "suíte inteira e relate o resultado como ele é.",
    LER + ("escrever_arquivo", "rodar_testes"), ("tests/",),
    "entregar_testes")

REVISOR = Papel(
    "revisor",
    "Você é o revisor. Leia os requisitos e o diff do ramo e "
    "decida: aprovar ou pedir mudanças, com comentários "
    "objetivos. Você não altera arquivos.",
    LER + ("ver_diff",), (), "entregar_revisao")
