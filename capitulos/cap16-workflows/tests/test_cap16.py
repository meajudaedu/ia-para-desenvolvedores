import json

import pytest
from aurora_ia import ErroTransitorio, ProvedorSimulado
from fastapi.testclient import TestClient

from cap16 import fila
from cap16.api import assinatura, criar_app
from cap16.avaliar import medir
from cap16.banco import abrir, receber
from cap16.central import CentralInstavel, CentralLocal
from cap16.classificador import (DADOS, Cascata, Decisao,
                                 SegundaOpiniao, Tfidf, ler)
from cap16.regras import prioridade
from cap16.revisar import JaDecidida, abertas, decidir
from cap16.triagem import processar

AMBIGUO = "Bom dia, podem me ligar?"
FISCAL = "A SEFAZ rejeitou o XML da nota 3301, urgente."


@pytest.fixture(scope="module")
def tfidf():
    return Tfidf()


@pytest.fixture
def con(tmp_path):
    return abrir(tmp_path / "t.sqlite")


def encaminhados(con):
    sql = "SELECT chave, fila FROM encaminhamentos"
    return [tuple(r) for r in con.execute(sql)]


def test_mesmo_chamado_duas_vezes_vira_uma_tarefa(con):
    a = receber(con, "portal", "P-1", "Mercado", "oi", 0.0)
    b = receber(con, "portal", "P-1", "Mercado", "oi", 5.0)
    assert a == (1, False) and b == (1, True)
    assert fila.contagem(con) == {"pendente": 1}


def test_dois_trabalhadores_nao_pegam_a_mesma_tarefa(con):
    receber(con, "portal", "P-1", "M", "a", 0.0)
    receber(con, "portal", "P-2", "M", "b", 0.0)
    t1, t2 = fila.pegar(con, 1.0), fila.pegar(con, 1.0)
    assert {t1.chamado_id, t2.chamado_id} == {1, 2}
    assert fila.pegar(con, 1.0) is None


def test_tarefa_abandonada_volta_depois_do_prazo(con):
    receber(con, "portal", "P-1", "M", "a", 0.0)
    fila.pegar(con, 1.0, prazo=60)
    assert fila.pegar(con, 30.0) is None
    t = fila.pegar(con, 61.0)
    assert t.tentativas == 2


def test_erro_transitorio_espera_e_o_permanente_morre(con):
    receber(con, "portal", "P-1", "M", "a", 0.0)
    receber(con, "portal", "P-2", "M", "b", 0.0)
    t = fila.pegar(con, 0.0)
    assert fila.falhar(con, t, "429", 0.0, True) == "pendente"
    t2 = fila.pegar(con, 0.0)
    assert t2.id != t.id      # a primeira espera 2 segundos
    assert fila.falhar(con, t2, "json", 0.0, False) == "morta"
    assert fila.pegar(con, 2.0).id == t.id


def test_depois_do_limite_de_tentativas_a_tarefa_morre(con):
    receber(con, "portal", "P-1", "M", "a", 0.0)
    agora = 0.0
    for _ in range(fila.MAX_TENTATIVAS):
        t = fila.pegar(con, agora)
        situacao = fila.falhar(con, t, "503", agora, True)
        agora += 400
    assert situacao == "morta"
    assert fila.pegar(con, agora) is None


def test_prioridade_por_palavras():
    assert prioridade(FISCAL) == "alta"
    assert prioridade("dúvida sobre o prazo") == "baixa"
    assert prioridade(AMBIGUO) == "media"


def test_regra_decide_sozinha_e_ambiguo_vai_para_revisao(tfidf):
    c = Cascata(tfidf, 0.5)
    assert c.decidir(FISCAL) == Decisao("fiscal", 1.0, "regra",
                                        True)
    d = c.decidir(AMBIGUO)
    assert d.origem == "tfidf" and not d.automatico


def test_duas_regras_diferentes_nao_decidem(tfidf):
    d = Cascata(tfidf, 0.5).decidir(
        "O boleto veio com o CFOP errado na nota.")
    assert d.origem == "tfidf"


@pytest.mark.parametrize("resposta, automatico", [
    ("{fila}", True), ("comercial", False),
    ("indefinido", False), ("Acho que é fiscal.", False)])
def test_segunda_opiniao(tfidf, resposta, automatico):
    fila_tfidf, _ = tfidf.classificar(AMBIGUO)
    provedor = ProvedorSimulado(
        [resposta.format(fila=fila_tfidf)])
    opiniao = SegundaOpiniao(provedor, "simulado-1")
    c = Cascata(tfidf, 0.99, opiniao)
    d = c.decidir(AMBIGUO)
    assert d.origem == "tfidf+modelo"
    assert d.automatico is automatico
    sistema, usuario = provedor.chamadas[0]
    assert AMBIGUO in usuario.conteudo


def test_processar_encaminha_ou_abre_revisao(con, tfidf):
    receber(con, "portal", "P-1", "M", FISCAL, 0.0)
    receber(con, "portal", "P-2", "M", AMBIGUO, 0.0)
    central, cascata = CentralLocal(con), Cascata(tfidf, 0.5)
    r1, r2 = (processar(con, fila.pegar(con, 1.0), cascata,
                        central, 1.0) for _ in range(2))
    assert (r1, r2) == ("automatico", "revisao")
    assert encaminhados(con) == [("portal:P-1", "fiscal")]
    refs = [r["referencia"] for r in abertas(con)]
    assert refs == ["portal:P-2"]
    assert fila.contagem(con) == {"concluida": 2}


def test_central_fora_do_ar_reagenda_a_tarefa(con, tfidf):
    receber(con, "portal", "P-1", "M", FISCAL, 0.0)
    central = CentralInstavel(con, falhas=1)
    cascata = Cascata(tfidf, 0.5)
    t = fila.pegar(con, 0.0)
    assert processar(con, t, cascata, central, 0.0) == "pendente"
    t = fila.pegar(con, 2.0)
    r = processar(con, t, cascata, central, 2.0)
    assert r == "automatico"
    assert len(encaminhados(con)) == 1


def test_queda_depois_de_encaminhar_nao_duplica(con, tfidf):
    receber(con, "portal", "P-1", "M", FISCAL, 0.0)
    central, cascata = CentralLocal(con), Cascata(tfidf, 0.5)
    # 1ª vez: encaminha e "morre" antes de concluir a tarefa
    fila.pegar(con, 0.0, prazo=60)
    central.encaminhar("portal:P-1", "fiscal", "alta", 0.0)
    # o prazo vence, outro trabalhador pega e repete o passo
    t = fila.pegar(con, 61.0)
    r = processar(con, t, cascata, central, 61.0)
    assert r == "automatico"
    assert len(encaminhados(con)) == 1


def test_revisao_decidida_uma_vez(con, tfidf):
    receber(con, "portal", "P-2", "M", AMBIGUO, 0.0)
    central = CentralLocal(con)
    processar(con, fila.pegar(con, 0.0), Cascata(tfidf, 0.5),
              central, 0.0)
    decidir(con, central, "portal:P-2", "logistica", "lucas", 9.0)
    with pytest.raises(JaDecidida):
        decidir(con, central, "portal:P-2", "comercial",
                "ana", 9.0)
    assert encaminhados(con) == [("portal:P-2", "logistica")]


def test_central_fora_do_ar_devolve_a_revisao(con, tfidf):
    receber(con, "portal", "P-2", "M", AMBIGUO, 0.0)
    processar(con, fila.pegar(con, 0.0), Cascata(tfidf, 0.5),
              CentralLocal(con), 0.0)
    with pytest.raises(ErroTransitorio):
        decidir(con, CentralInstavel(con, 1), "portal:P-2",
                "logistica", "lucas", 9.0)
    assert len(abertas(con)) == 1


def test_limiar_de_05_com_regras(tfidf):
    textos, filas = ler(DADOS / "teste.csv")
    n = medir(Cascata(tfidf, 0.5), textos, filas)
    assert n["auto"] >= 120 and n["erros"] <= 2


# --- API -------------------------------------------------------

SEGREDO = b"segredo-de-teste"


@pytest.fixture
def api(tmp_path, tfidf):
    app = criar_app(tmp_path / "api.sqlite", SEGREDO, "tk",
                    Cascata(tfidf, 0.5), relogio=lambda: 1000.0)
    return TestClient(app)


def postar(api, chamado, ts="1000", segredo=SEGREDO):
    corpo = json.dumps(chamado).encode()
    return api.post("/webhooks/portal/chamados", content=corpo,
                    headers={"X-Aurora-Timestamp": ts,
                             "X-Aurora-Assinatura":
                             assinatura(segredo, ts, corpo)})


CHAMADO = {"id_externo": "P-9", "cliente": "M", "texto": FISCAL}
TOKEN = {"Authorization": "Bearer tk"}


def test_webhook_aceita_e_reconhece_repeticao(api):
    r1, r2 = postar(api, CHAMADO), postar(api, CHAMADO)
    assert r1.status_code == r2.status_code == 202
    assert r1.json() == {"chamado": 1, "duplicado": False}
    assert r2.json()["duplicado"] is True


@pytest.mark.parametrize("ts, segredo", [
    ("1000", b"outro"), ("600", SEGREDO), ("abc", SEGREDO)])
def test_webhook_recusa_assinatura_ou_carimbo(api, ts, segredo):
    assert postar(api, CHAMADO, ts, segredo).status_code == 401


def test_webhook_valida_o_corpo_depois_da_assinatura(api):
    r = postar(api, {"id_externo": "", "cliente": "M",
                     "texto": "x"})
    assert r.status_code == 422


def test_triagem_exige_token(api):
    assert api.post("/triagem", json={"texto": FISCAL}
                    ).status_code == 401
    r = api.post("/triagem", json={"texto": FISCAL},
                 headers=TOKEN)
    assert r.json()["fila"] == "fiscal"
    assert r.json()["destino"] == "automatico"


def test_central_pela_api_e_idempotente(api):
    cab = {**TOKEN, "Idempotency-Key": "portal:P-9"}
    corpo = {"fila": "fiscal", "prioridade": "alta"}
    r1 = api.post("/central/encaminhamentos", json=corpo,
                  headers=cab)
    r2 = api.post("/central/encaminhamentos", json=corpo,
                  headers=cab)
    assert (r1.json()["novo"], r2.json()["novo"]) == (True, False)
    s = api.get("/situacao", headers=TOKEN).json()
    assert s["encaminhados"] == 1
