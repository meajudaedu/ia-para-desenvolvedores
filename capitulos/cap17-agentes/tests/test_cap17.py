import json

import pytest
from aurora_ia import (ChamadaDeFerramenta, Mensagem,
                       ProvedorSimulado, ResultadoDeFerramenta)

from cap17.agente import (OMITIDO, Limites, Rastro, atender,
                          compactar, executar)
from cap17.ferramentas import DEFINICOES, bancada_padrao
from cap17.roteiros import CHAMADOS, pede, provedor_de_roteiro


@pytest.fixture
def bancada():
    return bancada_padrao()


def _rodar(nome, bancada, limites=Limites(), rastro=None):
    return atender(CHAMADOS[nome], provedor_de_roteiro(nome),
                   "roteiro", bancada, limites,
                   Rastro(rastro))


def _chamada(nome, **args):
    return ChamadaDeFerramenta("x", nome, json.dumps(args))


def test_esquemas_estritos():
    for d in DEFINICOES:
        assert d.parametros["additionalProperties"] is False
        assert set(d.parametros["required"]) == set(
            d.parametros["properties"])


def test_credito_responde_com_fonte(bancada):
    at = _rodar("credito", bancada)
    assert at.parada == "resposta"
    assert at.final.fontes == ("erros-da-api.md#ERR-CRED-403",)
    assert at.passos == 2


def test_email_escala_sev2_com_notas(bancada):
    at = _rodar("email", bancada)
    assert at.parada == "escalado"
    assert at.final.severidade == "SEV2"
    assert len(bancada.notas) == 2
    assert at.passos == 6


def test_repeticao_interrompe(bancada):
    at = _rodar("portal", bancada)
    assert at.parada == "chamada repetida: consultar_servico"
    assert at.final is None
    assert len(at.chamadas) == 2


def test_repeticao_ignora_ordem_dos_argumentos(bancada):
    a = {"servico": "nfe", "codigo": None, "limite": 5}
    b = {"limite": 5, "codigo": None, "servico": "nfe"}
    provedor = ProvedorSimulado([
        pede(("buscar_logs", a)), pede(("buscar_logs", b)),
        pede(("buscar_logs", a))])
    at = atender("x", provedor, "m", bancada)
    assert at.parada == "chamada repetida: buscar_logs"
    assert len(at.chamadas) == 2


def test_limite_de_passos(bancada):
    consultas = [pede(("buscar_documentacao",
                       {"consulta": f"assunto {i}"}))
                 for i in range(20)]
    at = atender("x", ProvedorSimulado(consultas), "m",
                 bancada, Limites(max_passos=4))
    assert at.parada == "limite de passos"
    assert at.passos == 4


def test_orcamento_de_tokens(bancada):
    consultas = [pede(("buscar_documentacao",
                       {"consulta": f"deploy rollback {i}"}))
                 for i in range(20)]
    at = atender("x", ProvedorSimulado(consultas), "m",
                 bancada, Limites(max_tokens=1500))
    assert at.parada == "orçamento de tokens"
    assert at.tokens >= 1500


def test_texto_solto_recebe_lembrete(bancada):
    provedor = ProvedorSimulado([
        "Acho que é crédito.",
        pede(("escalar", {
            "severidade": "SEV3",
            "resumo": "Não achei na documentação."}))])
    at = atender("x", provedor, "m", bancada)
    assert at.parada == "escalado"
    segunda = provedor.chamadas[1]
    assert "responder ou escalar" in segunda[-1].conteudo


def test_fonte_inventada_e_recusada(bancada):
    r = executar(bancada, _chamada(
        "responder", texto="Resposta qualquer, bem longa.",
        fontes=["erros-da-api.md#ERR-CRED-403"]))
    assert r.erro and "não consultada" in r.conteudo
    assert bancada.final is None


def test_argumento_invalido_volta_como_erro(bancada):
    r = executar(bancada, _chamada("consultar_servico",
                                   servico="banco"))
    assert r.erro and "argumentos inválidos" in r.conteudo
    r = executar(bancada, _chamada("reiniciar_servico"))
    assert r.erro and "desconhecida" in r.conteudo


def test_limite_de_notas(bancada):
    for i in range(8):
        assert not executar(bancada, _chamada(
            "anotar", nota=f"nota {i}")).erro
    r = executar(bancada, _chamada("anotar", nota="nona"))
    assert r.erro and len(bancada.notas) == 8


def test_notas_vao_nas_instrucoes(bancada):
    provedor = provedor_de_roteiro("email")
    atender(CHAMADOS["email"], provedor, "m", bancada)
    ultima = provedor.chamadas[-1]
    assert "EMAIL-SMTP-535" in ultima[0].conteudo


def test_compactar_mantem_ids():
    msgs = [Mensagem("user", "", resultados=(
        ResultadoDeFerramenta(f"c{i}", f"dado {i}"),))
        for i in range(4)]
    novas = compactar(msgs, manter=2)
    assert [m.resultados[0].id for m in novas] == [
        "c0", "c1", "c2", "c3"]
    assert [m.resultados[0].conteudo for m in novas] == [
        OMITIDO, OMITIDO, "dado 2", "dado 3"]
    assert compactar(msgs, None) is msgs


def test_compactar_economiza_tokens():
    com = _rodar("email", bancada_padrao())
    sem = _rodar("email", bancada_padrao(),
                 Limites(manter_resultados=None))
    assert com.tokens < sem.tokens
    assert com.final == sem.final


def test_rastro_tem_uma_linha_por_acao(tmp_path):
    arquivo = tmp_path / "email.jsonl"
    at = _rodar("email", bancada_padrao(), rastro=arquivo)
    linhas = [json.loads(l) for l in
              arquivo.read_text().splitlines()]
    assert len(linhas) == len(at.chamadas) + 1
    assert linhas[-1] == {"fim": "escalado", "passos": 6,
                          "tokens": at.tokens}
    assert all("ferramenta" in l for l in linhas[:-1])


def test_nenhuma_ferramenta_muda_producao():
    nomes = {d.nome for d in DEFINICOES}
    assert nomes == {"buscar_documentacao", "consultar_servico",
                     "buscar_logs", "anotar", "responder",
                     "escalar"}
