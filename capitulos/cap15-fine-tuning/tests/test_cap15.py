from cap15.dados import FILAS, carregar, separar
from cap15.gerar_dados import FILAS as MODELOS, gerar


def test_teste_usa_frases_que_o_treino_nao_viu():
    for modelos in MODELOS.values():
        assert not set(modelos["treino"]) & set(modelos["teste"])


def test_geracao_e_reprodutivel():
    assert gerar() == gerar()


def test_arquivos_batem_com_o_gerador():
    textos, rotulos = carregar("teste")
    esperado = gerar()["teste"]
    assert list(zip(textos, [FILAS[r] for r in rotulos])) == esperado


def test_nenhum_chamado_do_teste_aparece_no_treino():
    assert not set(carregar("treino")[0]) & set(carregar("teste")[0])


def test_separar_mantem_todas_as_filas_nos_dois_lados():
    (tt, tr), (vt, vr) = separar(*carregar("treino"))
    assert set(tr) == set(vr) == set(range(len(FILAS)))
    assert not set(tt) & set(vt)
