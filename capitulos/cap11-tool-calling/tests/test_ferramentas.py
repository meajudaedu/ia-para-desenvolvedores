"""Ciclo de ferramentas, permissões e aprovação."""
import json
from datetime import date

import pytest
from aurora_ia import (ChamadaDeFerramenta, ProvedorSimulado,
                       Resposta, banco_aurora)

from cap11 import aprovacoes
from cap11.ciclo import conversar, executar
from cap11.ferramentas import FERRAMENTAS, SemPermissao
from cap11.roteiros import (ESTOQUE_ALCOOL, PEDIDO_SERRA_AZUL,
                            PEDIDOS_DO_CLIENTE_1,
                            provedor_de_roteiro)
from cap11.usuarios import USUARIOS

MARINA, RAFAEL, HELENA = (USUARIOS[n] for n in
                          ("marina", "rafael", "helena"))


@pytest.fixture
def erp():
    banco = banco_aurora()
    aprovacoes.preparar(banco)
    return banco


def chamar(erp, quem, nome, args):
    texto = args if isinstance(args, str) else json.dumps(args)
    return executar(erp, quem,
                    ChamadaDeFerramenta("x", nome, texto))


def contar(erp, tabela):
    return erp.execute(f"SELECT count(*) FROM {tabela}"
                       ).fetchone()[0]


def test_esquemas_sao_estritos():
    for r in FERRAMENTAS.values():
        p = r.definicao.parametros
        assert p["additionalProperties"] is False
        assert set(p["required"]) == set(p["properties"])


def test_vendedor_so_ve_a_propria_carteira(erp):
    marina = json.loads(chamar(erp, MARINA, "buscar_clientes",
                               {"termo": "Serra"}).conteudo)
    rafael = json.loads(chamar(erp, RAFAEL, "buscar_clientes",
                               {"termo": "Serra"}).conteudo)
    gerente = json.loads(chamar(erp, HELENA, "buscar_clientes",
                                {"termo": ""}).conteudo)
    assert [c["id"] for c in marina] == [1]
    assert rafael == []
    assert len(gerente) == 12


def test_permissao_vale_mesmo_com_id_direto(erp):
    r = chamar(erp, RAFAEL, "listar_pedidos",
               {"cliente_id": 1, "situacao": None})
    assert r.erro and "sem permissão" in r.conteudo


def test_argumentos_invalidos_viram_erro(erp):
    r = chamar(erp, MARINA, "consultar_estoque",
               {"codigo": "LIM-003"})
    assert r.erro and "argumentos inválidos" in r.conteudo
    r = chamar(erp, MARINA, "consultar_estoque", "{nao é json")
    assert r.erro


def test_ferramenta_desconhecida(erp):
    r = chamar(erp, MARINA, "apagar_cliente", {"id": 1})
    assert r.erro and "desconhecida" in r.conteudo


def test_tudo_vai_para_a_auditoria(erp):
    chamar(erp, MARINA, "consultar_estoque", {"sku": "LIM-001"})
    chamar(erp, RAFAEL, "listar_pedidos",
           {"cliente_id": 1, "situacao": None})
    linhas = erp.execute("SELECT usuario, erro FROM auditoria"
                         " ORDER BY id").fetchall()
    assert [tuple(l) for l in linhas] == [("marina", 0),
                                          ("rafael", 1)]


def test_criar_pedido_so_registra(erp):
    antes = contar(erp, "pedidos")
    r = chamar(erp, MARINA, "criar_pedido", {
        "cliente_id": 1,
        "itens": [{"sku": "LIM-001", "quantidade": 20}]})
    assert not r.erro
    assert json.loads(r.conteudo)["situacao"] == \
        "aguardando aprovação"
    assert contar(erp, "pedidos") == antes
    assert len(aprovacoes.pendentes(erp)) == 1


@pytest.mark.parametrize("args, trecho", [
    ({"cliente_id": 3, "itens": [{"sku": "LIM-001",
                                  "quantidade": 1}]},
     "sem permissão"),
    ({"cliente_id": 1, "itens": [{"sku": "XYZ-999",
                                  "quantidade": 1}]},
     "SKU inexistente"),
    ({"cliente_id": 1, "itens": [{"sku": "LIM-001",
                                  "quantidade": 0}]},
     "argumentos inválidos"),
])
def test_pedido_invalido_nem_chega_a_aprovacao(erp, args, trecho):
    r = chamar(erp, MARINA, "criar_pedido", args)
    assert r.erro and trecho in r.conteudo
    assert aprovacoes.pendentes(erp) == []


def test_aprovacao_cria_pedido_com_preco_da_tabela(erp):
    chamar(erp, MARINA, "criar_pedido", {
        "cliente_id": 1,
        "itens": [{"sku": "LIM-001", "quantidade": 20}]})
    numero = aprovacoes.pendentes(erp)[0]["id"]
    pedido = aprovacoes.aprovar(erp, numero, "helena",
                                hoje=date(2026, 12, 14))
    linha = erp.execute(
        "SELECT p.cliente_id, p.situacao, i.quantidade, i.preco"
        " FROM pedidos p JOIN itens_pedido i"
        " ON i.pedido_id = p.id WHERE p.id = ?",
        (pedido,)).fetchone()
    assert tuple(linha) == (1, "aberto", 20, 38.9)
    assert aprovacoes.pendentes(erp) == []


@pytest.mark.parametrize("quem, trecho", [
    ("marina", "só um gerente"),
    ("tiago", "só um gerente"),
    ("ninguem", "só um gerente"),
])
def test_so_gerente_aprova(erp, quem, trecho):
    chamar(erp, MARINA, "criar_pedido", {
        "cliente_id": 1,
        "itens": [{"sku": "LIM-001", "quantidade": 2}]})
    with pytest.raises(SemPermissao, match=trecho):
        aprovacoes.aprovar(erp, 1, quem)


def test_nao_aprova_duas_vezes_nem_recusado(erp):
    for _ in range(2):
        chamar(erp, MARINA, "criar_pedido", {
            "cliente_id": 1,
            "itens": [{"sku": "LIM-001", "quantidade": 2}]})
    aprovacoes.aprovar(erp, 1, "helena")
    aprovacoes.recusar(erp, 2, "helena", "cliente pediu para"
                       " esperar")
    for numero in (1, 2):
        with pytest.raises(SemPermissao, match="não está"):
            aprovacoes.aprovar(erp, numero, "helena")


def test_roteiro_do_pedido_termina_aguardando(erp):
    c = conversar(PEDIDO_SERRA_AZUL, MARINA,
                  provedor_de_roteiro(PEDIDO_SERRA_AZUL),
                  "roteiro", erp)
    assert [ch.nome for ch in c.chamadas] == [
        "buscar_clientes", "consultar_produto",
        "consultar_estoque", "criar_pedido"]
    assert "aprovação nº 1" in c.resposta
    assert c.passos == 4 and not c.interrompida


def test_roteiro_sem_permissao(erp):
    c = conversar(PEDIDOS_DO_CLIENTE_1, RAFAEL,
                  provedor_de_roteiro(PEDIDOS_DO_CLIENTE_1),
                  "roteiro", erp)
    assert "não está na sua carteira" in c.resposta


def test_roteiro_corrige_argumento(erp):
    p = provedor_de_roteiro(ESTOQUE_ALCOOL)
    c = conversar(ESTOQUE_ALCOOL, MARINA, p, "roteiro", erp)
    segundo = p.chamadas[1][-1].resultados[0]
    assert segundo.erro
    assert c.passos == 3


def test_resultados_voltam_ligados_ao_pedido(erp):
    p = provedor_de_roteiro(PEDIDO_SERRA_AZUL)
    conversar(PEDIDO_SERRA_AZUL, MARINA, p, "roteiro", erp)
    pedidos = p.chamadas[1][-2].chamadas
    resultados = p.chamadas[1][-1].resultados
    assert [c.id for c in pedidos] == [r.id for r in resultados]
    assert {o["ferramentas"][0].nome for o in p.opcoes} == \
        {"buscar_clientes"}


def test_limite_de_passos(erp):
    sempre = Resposta(
        texto="", modelo="", tokens_entrada=0, tokens_saida=1,
        motivo_parada="ferramenta",
        chamadas=(ChamadaDeFerramenta(
            "c", "consultar_estoque", '{"sku": "LIM-001"}'),))
    p = ProvedorSimulado(lambda _: sempre)
    c = conversar("loop", MARINA, p, "x", erp, max_passos=3)
    assert c.interrompida and len(p.chamadas) == 3
