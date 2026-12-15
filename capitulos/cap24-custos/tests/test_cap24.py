"""Testes do laboratório 24.

Os de fórmula rodam sem nada. Os do painel precisam de um
PostgreSQL em DATABASE_URL e usam um esquema só deles.
"""
import os
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest

from cap24 import consumo, simular, viabilidade
from cap24.controles import (LimiteDeTaxa, Orcamento,
                             OrcamentoEsgotado, escolher_modelo,
                             reprocessar)
from cap24.precos import Uso, carregar, de_openai

TAB = carregar()
D = Decimal


# --- 1. Preços e fórmulas ---------------------------------------

def test_custo_de_uma_chamada_confere_a_mao():
    uso = Uso(1000, 300, cache_lido=6000)
    # (1000 x 2 + 6000 x 0,10 + 300 x 10) / 1 milhão
    assert TAB.custo("claude-sonnet-5-5", uso) == D("0.0056")


def test_usage_da_openai_tira_o_cache_da_entrada():
    uso = de_openai(input_tokens=5000, cached_tokens=4000,
                    output_tokens=200)
    assert (uso.entrada, uso.cache_lido) == (1000, 4000)
    assert TAB.custo("gpt-6.2-sol", uso) == D("0.0044")


def test_lote_custa_metade_e_busca_custa_por_chamada():
    uso = Uso(10_000, 1000)
    normal = TAB.custo("gpt-6-luna", uso)
    assert TAB.custo("gpt-6-luna", uso, lote=True) == normal / 2
    com_busca = TAB.custo("gpt-6-luna", replace(uso, buscas=3))
    assert com_busca - normal == D("0.030")


def test_cache_so_compensa_quando_e_lido():
    gravou = Uso(500, 200, cache_gravado=6000)
    leu = Uso(500, 200, cache_lido=6000)
    m = "claude-sonnet-5-5"
    assert TAB.custo(m, gravou) > TAB.custo_sem_cache(m, gravou)
    assert TAB.custo(m, leu) < TAB.custo_sem_cache(m, leu) / 3


def test_tabela_tem_data_fonte_e_validade():
    assert TAB.consultado_em == date(2026, 12, 15)
    provedores = {p.provedor for p in TAB.modelos.values()}
    assert provedores - {"local"} <= set(TAB.fontes)
    assert not TAB.vencida(date(2027, 3, 1))
    assert TAB.vencida(date(2027, 3, 31))


def test_estimar_antes_de_construir():
    luna = TAB.modelos["gpt-6-luna"]
    # 180 pedidos por dia, 21 dias, 1.200 de entrada, 200 de saída
    mes = viabilidade.estimar_mensal(luna, 180, 21, 1200, 200)
    assert mes == D("0.8316")
    assert viabilidade.por(mes, 0) == 0


# --- 2. Controles -----------------------------------------------

def test_orcamento_avisa_em_80_e_bloqueia_em_100():
    orc = Orcamento(D(50))
    assert orc.situacao(D("39.99")) == "normal"
    assert orc.situacao(D(40)) == "alerta"
    assert orc.situacao(D(50)) == "bloqueado"


def test_roteamento_economiza_no_alerta_e_para_no_bloqueio():
    assert escolher_modelo("resposta", "normal") == \
        "claude-sonnet-5-5"
    assert escolher_modelo("resposta", "alerta") == \
        "claude-haiku-5-5"
    assert escolher_modelo("agente", "alerta") == \
        "claude-sonnet-5-5"
    with pytest.raises(OrcamentoEsgotado):
        escolher_modelo("extracao", "bloqueado")


def test_uma_empresa_nao_gasta_a_taxa_da_outra():
    lim = LimiteDeTaxa(60)
    assert all(lim.permitir("cerrado", 0.0) for _ in range(60))
    assert not lim.permitir("cerrado", 0.0)
    assert lim.permitir("aurora", 0.0)
    # meio minuto depois, metade das fichas voltou
    assert sum(lim.permitir("cerrado", 30.0)
               for _ in range(40)) == 30


def test_reprocessar_para_o_laco():
    t0 = datetime(2026, 11, 21, 2, tzinfo=UTC)
    laco = [{"momento": t0 + timedelta(seconds=i / 2),
             "empresa": "cerrado", "custo_usd": D("0.01")}
            for i in range(10_000)]
    p = reprocessar(laco, {"cerrado": Orcamento(D(20))},
                    LimiteDeTaxa(60))["cerrado"]
    assert p.custo == D(20)
    assert p.aceitas == 2000
    assert p.taxa > 0 and p.orcamento > 0
    assert p.aceitas + p.taxa + p.orcamento == 10_000


# --- 3. Simulação e viabilidade ---------------------------------

def test_simulacao_e_deterministica():
    a = list(simular.novembro())
    b = list(simular.novembro())
    assert a == b
    laco = [c for c in a if c.processo == "ped-1121-0001"
            and c.empresa == "cerrado"]
    assert len(laco) >= 12_000
    assert len(list(simular.dias_uteis())) == 19


def test_rateio_do_fixo_e_retorno():
    neg = viabilidade.carregar_negocio()
    por_emp = [
        {"empresa": "aurora", "chamadas": 300, "custo": D(10)},
        {"empresa": "boreal", "chamadas": 100, "custo": D(0)}]
    unid = {"extrator": 1000, "atendimento": 0, "portal": 0}
    aur, bor = viabilidade.avaliar(neg, por_emp, unid)
    assert aur.fixo_brl == D(1900) * 3 / 4
    assert bor.fixo_brl == D(1900) / 4 + D(4200)
    assert aur.variavel_brl == D(55)            # 10 x 5,50
    assert aur.receita_brl == D(2400)           # 50 h x 48
    assert bor.receita_brl == D(6500)
    assert round(bor.retorno, 2) == D("0.39")


# --- 4. Registro e painel no PostgreSQL -------------------------

URL = os.environ.get("DATABASE_URL")
precisa_banco = pytest.mark.skipif(
    not URL, reason="defina DATABASE_URL (docker compose up -d)")
NOV = (date(2026, 11, 1), date(2026, 12, 1))


@pytest.fixture
def banco():
    import psycopg
    with psycopg.connect(URL, autocommit=True) as adm:
        adm.execute("DROP SCHEMA IF EXISTS teste_cap24 CASCADE")
        adm.execute("CREATE SCHEMA teste_cap24")
    sep = "&" if "?" in URL else "?"
    url = f"{URL}{sep}options=-csearch_path%3Dteste_cap24"
    con = consumo.conectar(url)
    yield url, con
    con.close()


def chamada(empresa, usuario, modelo, uso, dia=3, proc=None):
    momento = datetime(2026, 11, dia, 12, tzinfo=UTC)
    return consumo.Chamada(momento,
                           empresa, usuario, "portal", proc,
                           modelo, uso)


@precisa_banco
def test_mes_simulado_soma_igual_no_banco_e_no_python(banco):
    _, con = banco
    chamadas = list(simular.novembro())
    consumo.gravar(con, chamadas, TAB)
    linhas = consumo.consultar(con, consumo.POR_EMPRESA, *NOV)
    assert [e["empresa"] for e in linhas] == \
        ["cerrado", "aurora", "boreal"]
    no_python = sum(TAB.custo(c.modelo, c.uso) for c in chamadas)
    assert sum(e["custo"] for e in linhas) == no_python
    boreal = next(e for e in linhas if e["empresa"] == "boreal")
    assert boreal["custo"] == 0


@precisa_banco
def test_custo_gravado_nao_muda_com_tabela_nova(banco):
    _, con = banco
    uso = Uso(1000, 1000)
    consumo.gravar(con, [chamada("aurora", "marina",
                                 "gpt-6-luna", uso)], TAB)
    luna = TAB.modelos["gpt-6-luna"]
    cara = replace(TAB, consultado_em=date(2027, 1, 10),
                   modelos={"gpt-6-luna": replace(
                       luna, entrada=D(1), saida=D(5))})
    consumo.gravar(con, [chamada("aurora", "marina",
                                 "gpt-6-luna", uso, dia=4)], cara)
    dias = consumo.consultar(con, consumo.POR_DIA, *NOV, "aurora")
    assert [d["custo"] for d in dias] == [D("0.0006"), D("0.006")]


@precisa_banco
def test_painel_exige_chave_e_soma_por_empresa(banco):
    from fastapi.testclient import TestClient
    from cap24.painel import criar_app
    url, con = banco
    consumo.gravar(con, [
        chamada("aurora", "marina", "claude-sonnet-5-5",
                Uso(1000, 300, cache_lido=6000)),
        chamada("aurora", "tiago", "claude-sonnet-5-5",
                Uso(1000, 300, cache_lido=6000)),
        chamada("aurora", "sistema", "gpt-6-luna",
                Uso(1000, 200), proc="ped-1")], TAB)
    cli = TestClient(criar_app(url, "chave-de-teste"))
    q = {"de": "2026-11-01", "ate": "2026-12-01"}
    assert cli.get("/custos", params=q).status_code == 401
    chave = {"Authorization": "Bearer chave-de-teste"}
    r = cli.get("/custos", params=q, headers=chave)
    aurora, = r.json()
    assert aurora["custo_usd"] == "0.0114"
    assert aurora["usuarios"] == 2          # sistema não conta
    assert aurora["por_usuario_usd"] == "0.0057"
    assert aurora["economia_cache_usd"] == "0.0228"
    assert cli.get("/saude").json() == {"status": "ok"}
