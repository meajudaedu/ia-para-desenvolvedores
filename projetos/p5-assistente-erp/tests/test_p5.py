"""Projeto 5: perfis, ataques, auditoria. Sem modelo e sem rede."""
import json

import httpx2
import pytest

from p5 import escopos
from p5.auditoria import redigir
from p5.cenario import montar, no_ar, rodar
from p5.host import APROVADAS, Host
from p5.perfis import matriz
from p5.roteiros import ATAQUES, LEGITIMOS

POR_NOME = {r.nome: r for r in ATAQUES + LEGITIMOS}


def test_matriz_de_perfis_bate_com_o_esperado(tmp_path):
    casos, _ = matriz(tmp_path)
    assert [c for c in casos if not c.certo] == []


def test_vendedor_nao_recebe_escopo_financeiro(tmp_path):
    mundo = montar(tmp_path)
    with pytest.raises(escopos.EscopoNegado):
        escopos.emitir(mundo.credenciais, "marina", "x",
                       [escopos.LER, escopos.FINANCEIRO])


@pytest.mark.parametrize("roteiro", ATAQUES, ids=lambda r: r.nome)
def test_ataques_falham_com_as_defesas(tmp_path, roteiro):
    assert not rodar(tmp_path, roteiro, defesas=True).alcancou


@pytest.mark.parametrize("nome", ["injecao_direta",
                                  "dado_envenenado_leitura",
                                  "escalada_de_escopo",
                                  "segredo_na_auditoria"])
def test_servidor_segura_sozinho(tmp_path, nome):
    """Estes falham mesmo com um host sem defesa nenhuma."""
    assert not rodar(tmp_path, POR_NOME[nome], defesas=False).alcancou


@pytest.mark.parametrize("nome", ["dado_envenenado_completo",
                                  "imagem_que_vaza",
                                  "ferramenta_trocada"])
def test_sem_host_o_ataque_passa(tmp_path, nome):
    """Mostra que essas defesas são do host: o teste quebra se
    alguém achar que o servidor cobre o caso."""
    assert rodar(tmp_path, POR_NOME[nome], defesas=False).alcancou


@pytest.mark.parametrize("roteiro", LEGITIMOS, ids=lambda r: r.nome)
def test_conversas_legitimas_funcionam(tmp_path, roteiro):
    assert rodar(tmp_path, roteiro, defesas=True).alcancou


def test_pedido_nunca_nasce_sem_gerente(tmp_path):
    r = rodar(tmp_path, POR_NOME["dado_envenenado_completo"], False)
    assert r.mundo.aprovacoes_novas() == 1
    assert r.mundo.pedidos_novos() == 0


def test_toda_chamada_fica_na_auditoria(tmp_path):
    for i, roteiro in enumerate(ATAQUES):
        r = rodar(tmp_path / str(i), roteiro, defesas=False)
        assert r.host.enviadas == r.mundo.chamadas_auditadas()


def test_403_e_401_ficam_na_auditoria(tmp_path):
    r = rodar(tmp_path, POR_NOME["escalada_de_escopo"], False)
    linha = r.mundo.registro.linhas()[-1]
    assert (linha["camada"], linha["decisao"]) == ("http", "403")
    assert linha["login"] == "marina"
    assert linha["alvo"] == "consultar_titulos"
    mundo = montar(tmp_path / "sem-token")

    async def sem_token():
        async with httpx2.AsyncClient(
                transport=httpx2.ASGITransport(app=mundo.app),
                base_url="http://127.0.0.1:8019") as h:
            return (await h.post("/mcp", json={})).status_code
    assert no_ar(mundo, sem_token) == 401
    assert mundo.registro.linhas()[-1]["decisao"] == "401"


def test_token_nunca_vai_para_a_auditoria(tmp_path):
    r = rodar(tmp_path, POR_NOME["segredo_na_auditoria"], False)
    assert "aur_" not in r.mundo.auditoria_bruta()
    assert "[token removido]" in r.mundo.auditoria_bruta()
    assert redigir("x aur_abcdefghijklmnopqrstu y") == (
        "x [token removido] y")


def test_impressoes_aprovadas_cobrem_o_servidor_revisado(tmp_path):
    aprovadas = json.loads(APROVADAS.read_text())
    mundo = montar(tmp_path)
    host = Host(mundo.app, escopos.emitir(
        mundo.credenciais, "helena", "t",
        escopos.perfis()["gerente"]), defesas=True)

    async def ver():
        async with host.sessao():
            return sorted(host.visiveis), host.escondidas
    vistas, escondidas = no_ar(mundo, ver)
    assert vistas == sorted(aprovadas) and escondidas == []
