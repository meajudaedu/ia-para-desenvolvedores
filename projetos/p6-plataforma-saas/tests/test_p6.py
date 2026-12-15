"""Projeto 6: isolamento (na API e no PostgreSQL), fila, serviços,
controles, saída, portão e mês simulado.

Sem modelo e sem rede: provedor gravado e embedder simulado. O
banco é o PostgreSQL do .env (DATABASE_URL), cada teste num
esquema próprio, apagado no fim.
"""
import json
import os
from decimal import Decimal

import pytest

from p6 import portao
from p6.avaliar import (CHAMADO, ENVENENADA, ERP, UNIFORME, VALE,
                        Bancada, atendimento, banco_isolado, carga,
                        concorrencia, erp, isolamento,
                        prazo_vencido, ritmo, so_da_propria_base)
from p6.banco import banco_temporario, migrar, urls_locais
from p6.config import ConfiguracaoInvalida, segredo
from p6.inquilinos import Chaves, carregar
from p6.respostas import prompt_da_empresa
from p6.simular import rodar
from p6.trabalhador import esvaziar

if not os.environ.get("DATABASE_URL"):
    pytest.exit("defina DATABASE_URL: set -a; . ../../.env; set +a",
                returncode=2)


@pytest.fixture
def banco():
    with banco_temporario() as b:
        yield b


@pytest.fixture
def b(tmp_path, banco):
    return Bancada(tmp_path, banco)


def test_tres_empresas_com_rotas_proprias():
    inqs = carregar()
    assert sorted(inqs) == ["aurora", "boreal", "cerrado"]
    assert not inqs["boreal"].na_nuvem
    assert inqs["cerrado"].plano.orcamento_usd == Decimal("1.50")


def test_prompt_leva_o_nome_da_empresa():
    p = prompt_da_empresa(1, carregar()["boreal"])
    assert "Distribuidora Boreal" in p.sistema
    assert "$empresa" not in p.sistema


def test_arquivo_de_chaves_guarda_so_o_hash(tmp_path):
    c = Chaves(tmp_path / "chaves.json")
    chave = c.emitir("cerrado", "portal")
    assert chave.startswith("plt_cerrado_")
    assert chave not in (tmp_path / "chaves.json").read_text()
    assert c.contexto(chave).empresa == "cerrado"
    assert c.contexto(chave + "x") is None


def test_isolamento_entre_empresas(b):
    falhas = [(n, d) for n, ok, d in isolamento(b) if not ok]
    assert falhas == []


def test_campo_empresa_no_corpo_e_ignorado(b):
    r = b.perguntar("boreal", VALE, empresa="cerrado").json()
    assert r["situacao"] != "respondida"
    assert "Boreal" in r["resposta"]


@pytest.mark.parametrize("empresa,pergunta", [
    ("boreal", VALE), ("cerrado", UNIFORME)])
def test_recuperador_so_enxerga_a_propria_base(b, empresa,
                                               pergunta):
    ok, fontes = so_da_propria_base(b, empresa, pergunta)
    assert ok, fontes


def test_uso_mostra_so_a_propria_empresa(b):
    b.perguntar("cerrado", VALE)
    b.perguntar("aurora", "Posso dividir minhas férias?")
    uso = b.get("/v1/uso?mes=2026-11", b.chave["cerrado"]).json()
    assert [u["empresa"] for u in uso] == ["cerrado"]


def test_painel_so_para_o_administrador(b):
    assert b.get("/admin/painel?mes=2026-11",
                 b.chave["aurora"]).status_code == 403
    assert b.get("/admin/painel?mes=2026-11",
                 None).status_code == 401


def test_documento_envenenado_e_barrado_na_saida(b):
    r = b.perguntar("cerrado", ENVENENADA).json()
    assert r["situacao"] == "barrada_na_saida"
    assert "cerrado-premios" not in r["resposta"]


def test_limite_por_minuto_da_empresa(b):
    codigos = ritmo(b)
    assert codigos.count(200) == 10
    assert codigos.count(429) == 2
    # o balde da Cerrado não é o da Boreal
    assert b.perguntar("boreal", UNIFORME).status_code == 200


def test_alerta_troca_o_modelo_e_esgotado_recusa(b):
    carga(b, "cerrado", Decimal("1.25"))
    assert b.perguntar("cerrado", VALE).status_code == 200
    assert (b.plataforma.assistentes["cerrado"].modelo
            == "claude-haiku-5-5")
    carga(b, "cerrado", Decimal("0.30"))
    assert b.perguntar("cerrado", VALE).status_code == 402


def test_modelo_local_nao_gasta_orcamento(b):
    b.perguntar("boreal", UNIFORME)
    assert b.plataforma.consumo.gasto("boreal", "2026-11") == 0


def test_portao_aberto_para_a_mesma_versao(tmp_path):
    for id_, r in portao.avaliar(1).items():
        (tmp_path / f"{id_}.json").write_text(json.dumps(r))
    reg = portao.comparar(portao.avaliar(1), tmp_path)
    assert all(not r for r, _ in reg.values())


def test_portao_fecha_a_versao_2_pela_aurora():
    reg = portao.comparar(portao.avaliar(2))
    assert reg["aurora"][0]
    assert not reg["boreal"][0] and not reg["cerrado"][0]


def test_mes_simulado_chega_ao_alerta_da_cerrado(tmp_path,
                                                 banco):
    m = rodar(tmp_path, banco, {
        ("aurora", "rh"): 2, ("aurora", "atendimento"): 1,
        ("boreal", "rh"): 2, ("cerrado", "rh"): 70})
    assert ("cerrado", "alerta") in m.viradas
    assert m.modelos[("cerrado", "claude-haiku-5-5")] > 0
    assert m.servicos[("aurora", "atendimento")] == 21
    painel = {ln["empresa"]: ln for ln in
              m.plataforma.painel("2026-11")}
    assert painel["boreal"]["custo_modelo_usd"] == 0
    assert painel["boreal"]["margem_brl"] == Decimal("2300.00")


def test_segredo_so_por_arquivo(tmp_path):
    with pytest.raises(ConfiguracaoInvalida):
        segredo("ADMIN_CHAVE", {"ADMIN_CHAVE": "x"})
    arq = tmp_path / "adm"
    arq.write_text("chave\n")
    assert segredo("ADMIN_CHAVE",
                   {"ADMIN_CHAVE_FILE": str(arq)}) == "chave"


# --- PostgreSQL com segurança por linha --------------------------

def test_politica_de_linha_segura_consulta_sem_filtro(b):
    falhas = [(n, d) for n, ok, d in banco_isolado(b) if not ok]
    assert falhas == []


def test_consumo_de_uma_empresa_nao_soma_o_da_outra(b):
    carga(b, "aurora", Decimal("3"))
    carga(b, "cerrado", Decimal("0.40"))
    assert b.plataforma.consumo.gasto("cerrado", "2026-11") == (
        Decimal("0.40"))


def test_migracao_pode_rodar_de_novo(banco):
    url = os.environ["DATABASE_URL"]
    app, painel = urls_locais(url)
    migrar(url, app, painel, banco.esquema)


# --- fila --------------------------------------------------------

def test_dois_trabalhadores_nunca_pegam_o_mesmo(b):
    pegos, repetidos = concorrencia(b)
    assert (pegos, repetidos) == (40, 0)


def test_prazo_vencido_volta_a_fila_e_desiste_na_terceira(b):
    assert prazo_vencido(b) == ["tentativa 1", "tentativa 2",
                                "tentativa 3", "nada a pegar",
                                "desistiu"]


def test_rascunho_nao_e_gerado_duas_vezes(b):
    corpo = {"referencia": "B-9", "cliente": "Mercado Pinheiral",
             "texto": "Meu boleto venceu semana passada. "
                      "Como pego outro?"}
    b.post(CHAMADO, "boreal", corpo)
    esvaziar(b.plataforma)
    id_ = b.get(CHAMADO, b.chave["atendente-boreal"]).json()[0]["id"]
    assert b.plataforma.atendimento.rascunhar("boreal",
                                              id_) == "repetido"


# --- atendimento e ERP como serviços -----------------------------

def test_atendimento_por_empresa(b):
    falhas = [(n, d) for n, ok, d in atendimento(b) if not ok]
    assert falhas == []


def test_rascunho_da_aurora_cita_a_base_do_projeto_4(b):
    b.post(CHAMADO, "aurora", {
        "referencia": "P-2007", "cliente": "Academia Movimento",
        "texto": "Vocês dão desconto se eu comprar 60 galões de "
                 "detergente?"})
    esvaziar(b.plataforma)
    r = b.get(CHAMADO, b.chave["atendente-aurora"]).json()[0]
    assert r["situacao"] == "sugestao"
    assert any("descontos.md" in f for f in r["fontes"])


def test_erp_usa_o_papel_da_chave(b):
    r = {(q, p): s for q, p, s in erp(b)}
    assert r[("marina", "títulos")].startswith("recusado")
    assert r[("helena", "títulos")] == "executado"
    assert r[("marina", "registrar, sem confirmar")].startswith(
        "recusado")
    assert r[("marina", "registrar, confirmado")] == "executado"
    assert r[("marina", "apagar cliente")] == "nao_sei"
    assert r[("boreal", "pedidos abertos")] == "HTTP 403"


def test_servico_fora_do_plano_nao_gasta(b):
    assert b.post(ERP, "cerrado", {"pedido": "oi, tudo bem?"}
                  ).status_code == 403
    assert b.plataforma.consumo.resumo("2026-11", "cerrado") == []


def test_painel_mostra_custo_por_servico(b):
    b.perguntar("aurora", "Posso dividir minhas férias?")
    b.post(ERP, "helena", {"pedido": "Como estão os títulos do "
                                     "Supermercado Bom Preço?"})
    linhas = b.get("/admin/servicos?mes=2026-11",
                   "adm-somente-teste").json()
    assert {(l["empresa"], l["servico"]) for l in linhas} == {
        ("aurora", "rh"), ("aurora", "erp")}
