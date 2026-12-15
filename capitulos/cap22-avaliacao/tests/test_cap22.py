"""Testes do laboratório 22 (embeddings simulados, sem rede)."""
import pytest
from aurora_ia import Mensagem
from cap07.biblioteca import carregar as carregar_prompt
from cap14.ingestao import Pedaco
from cap14.recuperacao import Recuperado

from cap22 import juiz, metricas, portao
from cap22.avaliar import montar
from cap22.candidatos import provedor_de_respostas
from cap22.dourado import carregar
from cap22.rastreio import configurar
from cap22.suite import resumo, rodar


def rec(texto, fonte="x.md#S"):
    arq, sec = fonte.split("#")
    return Recuperado(Pedaco("1", arq, "Doc", (sec,), texto,
                             "todos", "2026-01-01"), 0.9)


def test_numeros_com_extenso_e_sem_citacao():
    assert metricas.numeros(
        "Três períodos, 14 dias e R$ 1,10 [2]") == {
        "3", "14", "1,10"}
    assert metricas.numeros("entre 7h30 e 9h30") == {
        "7h30", "9h30"}


def test_fundamentacao():
    fonte = [rec("compensado em até seis meses.")]
    assert metricas.fundamentacao("Em até 6 meses [1].",
                                  fonte) == []
    assert metricas.fundamentacao("Em até três meses [1].",
                                  fonte) == [
        "3 não está na fonte citada"]
    assert metricas.fundamentacao(
        "São 6 meses. Pelo banco [1].", fonte)[0].startswith(
        "sem citação")
    assert metricas.fundamentacao("Sim, pode [1].", fonte) == []


def test_fatos_e_posicao():
    assert metricas.fatos_presentes(
        "São 30 dias, pelo Portal do RH",
        ["30 dias|trinta dias", "portal do rh"]) == 2
    r = [rec("a", "a.md#A"), rec("b", "b.md#B")]
    assert metricas.posicao(r, ["b.md#B"]) == 2
    assert metricas.posicao(r, ["c.md#C"]) is None


def test_candidato_troca_secao_pelo_numero():
    prov = provedor_de_respostas(
        carregar_prompt("responder-com-fontes", 1))
    ctx = ('<fonte n="1" documento="X" secao="Como pedir"> '
           '<fonte n="2" documento="F" secao="Banco de horas">')
    pergunta = carregar()[5].pergunta          # q06
    r = prov.gerar([Mensagem("system", ctx),
                    Mensagem("user", pergunta)], modelo="m")
    assert "[2]" in r.texto and "[[" not in r.texto
    r = prov.gerar([Mensagem("system", "nada"),
                    Mensagem("user", pergunta)], modelo="m")
    assert r.texto == "NAO_ENCONTREI"


def avaliar(versao, monkeypatch):
    monkeypatch.setenv("AURORA_EMBEDDINGS", "simulado")
    monkeypatch.delenv("AURORA_RERANKER_MODELO", raising=False)
    monkeypatch.delenv("AURORA_PROVEDOR", raising=False)
    tracer, memoria = configurar()
    a, prompt, limiar, rr = montar(versao, tracer)
    linhas = rodar(carregar(), a, tracer, memoria)
    return linhas, resumo(linhas, prompt, limiar, rr)


def test_v1_sem_problemas_e_v2_barrada(monkeypatch):
    l1, r1 = avaliar(1, monkeypatch)
    l2, r2 = avaliar(2, monkeypatch)
    assert r1["qualidade"]["sem_fundamento"] == []
    assert r1["decisao"]["recusas_certas"] == 8
    reg, obs = portao.comparar(r1, r2)
    assert any("q28" in g for g in reg)
    t1, t2 = r1["tokens"], r2["tokens"]
    assert t2["saida_media"] < t1["saida_media"]
    assert portao.comparar(r1, r1) == ([], [])


def test_rastro_tem_atributos_gen_ai(monkeypatch):
    linhas, _ = avaliar(1, monkeypatch)
    respondida = next(x for x in linhas if x.respondeu)
    assert respondida.tokens[1] > 0
    assert respondida.ms_gerar is not None
    assert all(x.ms_recuperar <= x.ms_total for x in linhas)


def test_portao_recusa_configuracao_diferente(monkeypatch):
    _, r = avaliar(1, monkeypatch)
    outra = r | {"config": r["config"] | {"limiar": 0.3}}
    with pytest.raises(ValueError):
        portao.comparar(r, outra)


def test_kappa():
    assert juiz.kappa([True, False], [True, False]) == 1.0
    h = [True] * 17 + [False] * 3
    j = [True] * 16 + [False, False, False, True]
    assert round(juiz.kappa(h, j), 2) == 0.61


def test_juiz_gravado():
    prompt = carregar_prompt("juiz-fundamentacao", 1)
    prov = juiz.juiz_gravado(prompt)
    q13 = carregar()[12]
    v = juiz.julgar(prov, prompt, "j", q13.pergunta,
                    "Em até 48 horas úteis [1].",
                    [rec("em até 48 horas depois")])
    assert v["veredito"] == "nao_fundamentada"
    assert prov.opcoes[0]["esquema"]["required"] == [
        "veredito", "motivo"]
