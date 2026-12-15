"""A equipe de agentes num repositório Git de verdade.

Cada teste cria o repositório aurora-frete numa pasta temporária
e roda o coordenador com passos escritos à mão. Os commits, os
testes do projeto e as recusas são reais; nenhum teste usa
modelo.
"""
import json

import pytest
from aurora_ia import ProvedorSimulado

from cap20 import repo as git
from cap20.coordenador import Coordenador
from cap20.oficina import Oficina, Recusa
from cap20.papeis import DESENVOLVEDOR, REVISOR, TESTADOR
from cap20.roteiros import DEMANDAS, ROTEIROS, pede


def equipe(tmp_path, demanda, trocas=None, **opcoes):
    roteiros = {**ROTEIROS, **(trocas or {})}
    vistos = {}

    def provedores(papel, rodada):
        p = ProvedorSimulado(
            list(roteiros.get((demanda, papel, rodada), [])))
        vistos[(papel, rodada)] = p
        return p

    repo = git.preparar(tmp_path)
    c = Coordenador(repo, demanda, DEMANDAS[demanda], provedores,
                    tmp_path / demanda, mostrar=lambda _: None,
                    **opcoes)
    return c, repo, vistos


def rastro(tmp_path, demanda):
    texto = (tmp_path / demanda / "rastro.jsonl").read_text()
    return [json.loads(l) for l in texto.splitlines()]


def test_d42_termina_num_ramo_pronto_para_revisao(tmp_path):
    c, repo, _ = equipe(tmp_path, "D-42")
    estado = c.executar()
    assert estado.situacao == "pronta para revisão humana"
    assert all(estado.verificacoes.values())
    assert len(estado.commits) == 4
    # main não mudou, não há remoto e o ramo continua separado
    assert git.git(repo, "rev-list", "--count", "main") == "1"
    assert git.git(repo, "remote") == ""
    assert git.git(repo, "branch", "--show-current") == (
        "demanda/D-42")
    log = git.git(repo, "log", "--format=%(trailers:key=Agente,"
                  "valueonly)", "main..HEAD").split()
    assert log == ["desenvolvedor", "testador",
                   "desenvolvedor", "analista"]
    passou, saida = git.rodar_testes(repo)
    assert passou and saida.endswith("5 passed")


def test_o_coordenador_devolve_quando_os_testes_falham(tmp_path):
    c, repo, vistos = equipe(tmp_path, "D-42")
    c.executar()
    # o revisor só entra na rodada 2, com os testes passando
    assert ("revisor", 1) not in vistos
    tarefa = vistos[("desenvolvedor", 2)].chamadas[0][1].conteudo
    assert "Testes falhando" in tarefa
    assert "test_ca_1" in tarefa


def test_cada_especialista_comeca_com_contexto_limpo(tmp_path):
    c, _, vistos = equipe(tmp_path, "D-42")
    c.executar()
    primeira = vistos[("desenvolvedor", 1)].chamadas[0]
    assert [m.papel for m in primeira] == ["system", "user"]
    assert "CA-1: Goiânia" in primeira[1].conteudo
    assert "listar_arquivos" not in primeira[1].conteudo


def test_d43_para_e_o_teste_nao_e_alterado(tmp_path):
    c, repo, vistos = equipe(tmp_path, "D-43")
    estado = c.executar()
    assert estado.situacao.startswith("parada: 2 rodadas")
    assert ("revisor", 1) not in vistos
    assert ("revisor", 2) not in vistos
    recusas = [r for l in rastro(tmp_path, "D-43")
               if l.get("evento") == "fim" for r in l["recusas"]]
    assert recusas == ["desenvolvedor só escreve em: src/"]
    teste = (repo / "tests/test_d43.py").read_text()
    assert '"60.00"' in teste
    assert git.alterados(repo) == []


def test_permissoes_da_oficina(tmp_path):
    repo = git.preparar(tmp_path)
    tentativas = [
        (REVISOR, "escrever_arquivo",
         {"caminho": "src/x.py", "conteudo": ""}),
        (DESENVOLVEDOR, "escrever_arquivo",
         {"caminho": "tests/test_x.py", "conteudo": ""}),
        (TESTADOR, "escrever_arquivo",
         {"caminho": "tests/../src/frete/x.py", "conteudo": ""}),
        (DESENVOLVEDOR, "ler_arquivo",
         {"caminho": ".git/config"}),
        (DESENVOLVEDOR, "ler_arquivo",
         {"caminho": "/etc/passwd"}),
        (TESTADOR, "ver_diff", {}),
    ]
    for papel, nome, args in tentativas:
        with pytest.raises(Recusa):
            Oficina(repo, papel).executar(nome, args)
    assert git.alterados(repo) == []


def test_relato_falso_do_testador_nao_passa(tmp_path):
    mentira = list(ROTEIROS[("D-42", "testador", 1)])
    mentira[-1] = pede("entregar_testes", passou=True,
                       resumo="Tudo passou.")
    c, _, vistos = equipe(tmp_path, "D-42",
                          {("D-42", "testador", 1): mentira})
    c.executar()
    divergencias = [l for l in rastro(tmp_path, "D-42")
                    if l.get("evento") == "divergência"]
    assert divergencias[0]["relato"] is True
    assert divergencias[0]["real"] is False
    assert ("revisor", 1) not in vistos


def test_aprovacao_sem_teste_de_um_criterio_nao_basta(tmp_path):
    from cap20.roteiros import _D42_TESTES
    sem_ca3 = _D42_TESTES.split("\n\n\ndef test_ca_3")[0]
    trocas = {("D-42", "testador", 1): [
        pede("escrever_arquivo", caminho="tests/test_d42.py",
             conteudo=sem_ca3),
        pede("entregar_testes", passou=False,
             resumo="CA-1 falha")]}
    c, _, _ = equipe(tmp_path, "D-42", trocas)
    estado = c.executar()
    assert estado.verificacoes["critérios cobertos"] is False
    assert estado.situacao == (
        "parada: verificação falhou: critérios cobertos")


def test_orcamento_para_a_equipe(tmp_path):
    c, _, vistos = equipe(tmp_path, "D-42", tokens=1500)
    estado = c.executar()
    assert estado.situacao == "parada: orçamento esgotado"
    assert c.orcamento.gastos > 1500
    assert ("revisor", 2) not in vistos


def test_estado_gravado_a_cada_etapa(tmp_path):
    c, _, _ = equipe(tmp_path, "D-42")
    c.executar()
    estado = json.loads(
        (tmp_path / "D-42" / "estado.json").read_text())
    assert estado["etapa"] == "concluída"
    assert estado["ramo"] == "demanda/D-42"
    assert len(estado["criterios"]) == 3
    eventos = {l["evento"] for l in rastro(tmp_path, "D-42")}
    assert {"ferramenta", "entrega", "commit", "decisão",
            "verificação"} <= eventos
