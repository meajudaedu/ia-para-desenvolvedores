from decimal import Decimal

import pytest

from aurora_ia import (ErroPermanente, ErroTransitorio, Mensagem, Preco, ProvedorLLM,
                       ProvedorSimulado, RegistroDeConsumo, Resposta, custo, erro_para_status)


def test_simulado_cumpre_o_contrato_de_provedor():
    assert isinstance(ProvedorSimulado(), ProvedorLLM)


def test_simulado_devolve_respostas_programadas_em_ordem():
    p = ProvedorSimulado(["primeira", "segunda"])
    msgs = [Mensagem("user", "Qual o estoque do item 1020?")]
    assert p.gerar(msgs).texto == "primeira"
    assert p.gerar(msgs).texto == "segunda"
    assert len(p.chamadas) == 2


def test_simulado_levanta_falhas_programadas_antes_de_responder():
    p = ProvedorSimulado(["ok"], falhas=[ErroTransitorio("429")])
    with pytest.raises(ErroTransitorio):
        p.gerar([Mensagem("user", "oi")])
    assert p.gerar([Mensagem("user", "oi")]).texto == "ok"


def test_status_http_vira_o_tipo_certo_de_erro():
    assert isinstance(erro_para_status(429, "limite"), ErroTransitorio)
    assert isinstance(erro_para_status(503, "sobrecarga"), ErroTransitorio)
    assert isinstance(erro_para_status(400, "inválida"), ErroPermanente)
    assert isinstance(erro_para_status(401, "sem chave"), ErroPermanente)


def test_custo_por_milhao_de_tokens():
    # Preços fictícios, só para o teste: US$ 2 a entrada, US$ 0,20 o cache e US$ 8 a saída.
    preco = Preco(entrada=Decimal("2"), saida=Decimal("8"), cache=Decimal("0.2"))
    r = Resposta("ok", "modelo-x", tokens_entrada=1_000, tokens_saida=500, tokens_cache=10_000)
    # 1.000 x 2 + 10.000 x 0,2 + 500 x 8 = 8.000 -> 8.000 / 1.000.000 = 0,008
    assert custo(r, preco) == Decimal("0.008")


def test_registro_soma_custo_por_empresa():
    preco = Preco(entrada=Decimal("1"), saida=Decimal("1"))
    reg = RegistroDeConsumo()
    r = Resposta("ok", "modelo-x", tokens_entrada=500_000, tokens_saida=500_000)
    reg.registrar("aurora", "ana", r, preco)
    reg.registrar("aurora", "bruno", r, preco)
    reg.registrar("outra", "carla", r, preco)
    assert reg.total_por_empresa() == {"aurora": Decimal("2"), "outra": Decimal("1")}


def test_resposta_rejeita_tokens_negativos():
    with pytest.raises(ValueError):
        Resposta("x", "m", tokens_entrada=-1, tokens_saida=0)


def test_total_da_empresa_conta_so_a_partir_do_instante():
    from datetime import UTC, datetime, timedelta
    from decimal import Decimal

    from aurora_ia import Preco, RegistroDeConsumo, Resposta
    reg = RegistroDeConsumo()
    preco = Preco(Decimal("1"), Decimal("1"))
    reg.registrar("aurora", "lucas", Resposta("x", "m", 1_000_000, 0), preco)
    reg.registrar("outra", "ana", Resposta("x", "m", 1_000_000, 0), preco)
    assert reg.total_da_empresa("aurora", datetime.now(UTC) - timedelta(hours=1)) == Decimal(1)
    assert reg.total_da_empresa("aurora", datetime.now(UTC) + timedelta(hours=1)) == Decimal(0)
