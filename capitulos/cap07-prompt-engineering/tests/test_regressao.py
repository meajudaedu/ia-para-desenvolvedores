import pytest
from aurora_ia import ProvedorSimulado

from cap07.biblioteca import ErroDePrompt, carregar
from cap07.regressao import casos, executar, gravacao
from cap07.verificacoes import verificar

ULTIMAS = ["classificar-chamado", "revisar-diff",
           "planejar-tarefa", "gerar-testes"]


@pytest.mark.parametrize("nome", ULTIMAS)
def test_ultima_versao_passa_nos_casos_gravados(nome):
    prompt = carregar(nome)
    resultados, _ = executar(prompt, casos(nome),
                             gravacao(prompt), "simulado-1")
    assert [r.falhas for r in resultados if not r.passou] == []


def test_regressao_pega_resposta_fora_do_contrato():
    prompt = carregar("revisar-diff", 1)
    resultados, _ = executar(prompt, casos("revisar-diff"),
                             gravacao(prompt), "simulado-1")
    assert not any(r.passou for r in resultados)
    assert resultados[0].falhas[0] == "json: JSONDecodeError"


def test_gravacao_so_vale_para_o_texto_gravado():
    v1 = carregar("revisar-diff", 1)
    v2 = carregar("revisar-diff", 2)
    falsa = v2.__class__(**{**v2.__dict__, "sha256": v1.sha256})
    with pytest.raises(ErroDePrompt, match="outro texto"):
        gravacao(falsa)


def test_prompt_vai_para_o_provedor_com_o_max_tokens_dele():
    prompt = carregar("classificar-chamado")
    provedor = ProvedorSimulado(["sistema"])
    um_caso = casos("classificar-chamado")[2:3]
    resultados, respostas = executar(prompt, um_caso, provedor,
                                     "simulado-1")
    assert resultados[0].passou
    assert respostas == {"nota-fora-do-portal": "sistema"}
    sistema, usuario = provedor.chamadas[0]
    assert "<chamado>" in usuario.conteudo


@pytest.mark.parametrize("texto, regra, esperado", [
    ('```json\n{"a": [1]}\n```', {"min_itens": ["a", 1]}, None),
    ('{"a": {"b": 2}}', {"igual": ["a.b", 2]}, None),
    ('{"a": 1}', {"igual": ["a", 2]}, "igual ['a', 2]"),
    ("texto livre", {"json": True}, "json: JSONDecodeError"),
    ("Use DECIMAL", {"contem": "decimal"}, None),
    (" sistema\n", {"uma_de": ["sistema"]}, None),
    ("um dois três", {"max_palavras": 2}, "max_palavras 2"),
    ("x", {"parece_bom": True},
     "verificação desconhecida: parece_bom"),
])
def test_verificacoes(texto, regra, esperado):
    assert verificar(texto, regra) == esperado
