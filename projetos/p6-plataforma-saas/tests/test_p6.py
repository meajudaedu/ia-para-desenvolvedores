"""Projeto 6: isolamento, controles, saída, portão, mês simulado.

Sem modelo e sem rede: provedor gravado e embedder simulado.
"""
import json
from decimal import Decimal

import pytest

from p6 import portao
from p6.avaliar import (ENVENENADA, UNIFORME, VALE, Bancada, carga,
                        isolamento, ritmo, so_da_propria_base)
from p6.config import ConfiguracaoInvalida, segredo
from p6.inquilinos import Chaves, carregar
from p6.respostas import prompt_da_empresa
from p6.simular import rodar


@pytest.fixture
def b(tmp_path):
    return Bancada(tmp_path)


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


def test_mes_simulado_chega_ao_alerta_da_cerrado(tmp_path):
    m = rodar(tmp_path, {"aurora": 2, "boreal": 2, "cerrado": 70})
    assert ("cerrado", "alerta") in m.viradas
    assert m.modelos[("cerrado", "claude-haiku-5-5")] > 0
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
