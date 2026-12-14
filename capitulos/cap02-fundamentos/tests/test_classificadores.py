from aurora_ia import ProvedorSimulado
from cap02.classificador_llm import classificar
from cap02.classificador_ml import criar_modelo

# Critério de aceitação: com frases-modelo nunca vistas, pelo menos 60% de acerto.
LIMITE = 0.60
from cap02.dados import CATEGORIAS, carregar_chamados, dividir_por_modelo


def test_base_tem_as_quatro_categorias():
    textos, rotulos, _ = carregar_chamados()
    assert len(textos) == len(rotulos) >= 600
    assert set(rotulos) == set(CATEGORIAS)


def test_teste_nao_compartilha_frases_modelo_com_o_treino():
    textos, rotulos, grupos = carregar_chamados()
    d = dividir_por_modelo(textos, rotulos, grupos)
    modelo_de = dict(zip(textos, grupos))
    assert not {modelo_de[t] for t in d.x_treino} & {modelo_de[t] for t in d.x_teste}
    assert set(d.y_teste) == set(CATEGORIAS)


def test_classificador_tradicional_passa_do_criterio_de_aceitacao():
    textos, rotulos, grupos = carregar_chamados()
    d = dividir_por_modelo(textos, rotulos, grupos)
    previstos = criar_modelo().fit(d.x_treino, d.y_treino).predict(d.x_teste)
    acuracia = sum(p == y for p, y in zip(previstos, d.y_teste)) / len(d.y_teste)
    assert acuracia >= LIMITE


def test_llm_resposta_valida_e_normalizada():
    p = ProvedorSimulado(["Logística."])
    categoria, _ = classificar(p, "Pedido não chegou", modelo="x")
    assert categoria == "logistica"


def test_llm_resposta_fora_da_lista_vira_indefinido():
    p = ProvedorSimulado(["Acho que é um problema de cobrança e entrega"])
    categoria, _ = classificar(p, "texto qualquer", modelo="x")
    assert categoria == "indefinido"
