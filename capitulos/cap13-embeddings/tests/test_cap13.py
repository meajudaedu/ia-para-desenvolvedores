import os

import numpy as np
import pytest
from cap13.avaliacao import Pergunta, carregar, medir, posicao
from cap13.busca import Busca
from cap13.embeddings import EmbedderSimulado, normalizar
from cap13.fusao import rrf
from cap13.indice import IndiceMemoria, IndicePostgres
from cap13.trechos import Trecho, carregar as carregar_trechos


def test_trechos_tem_id_unico_e_incluem_a_documentacao_tecnica():
    trechos = carregar_trechos()
    ids = [t.id for t in trechos]
    assert len(ids) == len(set(ids))
    assert "tecnica/deploy.md#Janela de deploy" in ids
    assert "comissao.md#Vendedor interno" in ids


def test_hash_muda_quando_o_texto_muda():
    a = Trecho("x.md#A", "X", "A", "um texto")
    b = Trecho("x.md#A", "X", "A", "outro texto")
    assert a.hash != b.hash


def test_normalizar_deixa_cada_vetor_com_tamanho_um():
    v = normalizar(np.array([[3.0, 4.0], [1.0, 0.0]]))
    assert np.allclose(np.linalg.norm(v, axis=1), 1.0)


def test_rrf_premia_quem_aparece_bem_nas_duas_listas():
    fundido = rrf([["a", "b", "c"], ["b", "c", "a"]])
    assert fundido[0][0] == "b"


def test_rrf_aceita_item_que_so_aparece_numa_lista():
    ids = [i for i, _ in rrf([["a"], ["b"]])]
    assert set(ids) == {"a", "b"}


def test_posicao_conta_a_partir_de_um():
    assert posicao(["x", "y", "z"], ["z"]) == 3
    assert posicao(["x"], ["z"]) is None


def test_medir_calcula_acerto_e_mrr():
    perguntas = [Pergunta("p1", ("a",), "parafrase"),
                 Pergunta("p2", ("b",), "parafrase")]
    respostas = {"p1": ["a", "x"], "p2": ["x", "b"]}
    placar = medir(lambda t: respostas[t], perguntas)
    assert placar.acerto1 == 0.5
    assert placar.acerto5 == 1.0
    assert placar.mrr == pytest.approx(0.75)


def test_o_conjunto_de_perguntas_aponta_para_trechos_que_existem():
    ids = {t.id for t in carregar_trechos()}
    for p in carregar():
        assert set(p.esperados) <= ids, p.texto


def test_indice_memoria_conta_novos_alterados_e_removidos():
    emb = EmbedderSimulado()
    indice = IndiceMemoria()
    t1 = Trecho("a.md#1", "A", "1", "frete para Goiânia")
    t2 = Trecho("a.md#2", "A", "2", "comissão do vendedor")
    assert indice.atualizar([t1, t2], emb).novos == 2
    t2b = Trecho("a.md#2", "A", "2", "comissão do representante")
    feito = indice.atualizar([t2b], emb)
    assert (feito.alterados, feito.removidos) == (1, 1)


def test_busca_hibrida_em_memoria_acha_codigo_de_erro():
    emb = EmbedderSimulado()
    indice = IndiceMemoria()
    indice.atualizar(carregar_trechos(), emb)
    achados = Busca(indice, emb).buscar("ERR-EST-409", "hibrida")
    assert achados[0].id == "tecnica/erros-da-api.md#ERR-EST-409"


def test_rerank_sem_reranker_e_erro():
    emb = EmbedderSimulado()
    indice = IndiceMemoria()
    indice.atualizar(carregar_trechos(), emb)
    with pytest.raises(ValueError):
        Busca(indice, emb).buscar("deploy", "rerank")


@pytest.mark.skipif(not os.environ.get("DATABASE_URL"),
                    reason="precisa do PostgreSQL (make up)")
def test_postgres_atualiza_so_o_que_mudou():
    emb = EmbedderSimulado()
    indice = IndicePostgres(tabela="cap13_teste")
    indice.recriar(emb.dimensoes)
    trechos = carregar_trechos()
    assert indice.atualizar(trechos, emb).novos == len(trechos)
    feito = indice.atualizar(trechos, emb)
    assert feito.iguais == len(trechos)
    achados = indice.por_palavras("statement_timeout", 3)
    assert achados[0].id == "tecnica/banco-de-dados.md#Conexões"
    vetor = emb.vetorizar(["janela de deploy"], "consulta")[0]
    assert indice.por_vetor(vetor, 1)[0].id.startswith("tecnica/")
