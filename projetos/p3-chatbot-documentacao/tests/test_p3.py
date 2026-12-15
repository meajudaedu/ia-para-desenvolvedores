import shutil

import pytest
from aurora_ia import ProvedorSimulado
from cap14.assistente import NAO_ENCONTREI
from cap14.ingestao import PASTA
from cap14.recuperacao import Recuperado
from cap22.dourado import carregar as carregar_dourado
from fastapi.testclient import TestClient

from p3 import avaliar, banco, lacunas
from p3.acesso import AcessoNegado, conferir, usuarios
from p3.api import criar_app
from p3.busca import buscar
from p3.chatbot import Chatbot
from p3.montagem import criar_chatbot

U = usuarios()
LUCAS, HELENA, SONIA = (U["tk-lucas-demo"], U["tk-helena-demo"],
                        U["tk-sonia-demo"])


@pytest.fixture
def bot():
    return criar_chatbot()


def outro(bot, provedor=None, **kw):
    return Chatbot(bot.con, bot.indice, bot.embedder,
                   provedor or bot.provedor, bot.condensar,
                   bot.responder, "teste", **kw)


# Índice incremental

def test_reindexar_sem_mudanca_nao_calcula_vetor(tmp_path):
    con = banco.abrir(str(tmp_path / "b.sqlite"))
    from cap13.embeddings import criar_embedder
    from p3.montagem import criar_indice
    _, a = criar_indice(con, criar_embedder())
    _, b = criar_indice(con, criar_embedder())
    assert a.vetorizados == len(_) == 31
    assert (b.vetorizados, b.iguais) == (0, 31)


def test_secao_alterada_e_arquivo_removido(tmp_path):
    from cap13.embeddings import criar_embedder
    from p3.montagem import criar_indice
    pasta = tmp_path / "manual"
    shutil.copytree(PASTA, pasta)
    con = banco.abrir()
    criar_indice(con, criar_embedder(), pasta)
    ferias = pasta / "ferias.md"
    ferias.write_text(ferias.read_text(encoding="utf-8").replace(
        "30 dias", "45 dias", 1), encoding="utf-8")
    (pasta / "conduta.md").unlink()
    _, a = criar_indice(con, criar_embedder(), pasta)
    assert a.alterados == 1 and a.novos == 0
    assert a.removidos >= 3 and a.vetorizados == 1


def test_mudar_publico_conta_como_alteracao(tmp_path):
    from cap13.embeddings import criar_embedder
    from p3.montagem import criar_indice
    pasta = tmp_path / "manual"
    shutil.copytree(PASTA, pasta)
    con = banco.abrir()
    criar_indice(con, criar_embedder(), pasta)
    doc = pasta / "home-office.md"
    doc.write_text(doc.read_text(encoding="utf-8").replace(
        "publico: todos", "publico: gestores"), encoding="utf-8")
    indice, a = criar_indice(con, criar_embedder(), pasta)
    assert a.alterados > 0
    achados = buscar(indice, criar_embedder(),
                     "Quantos dias posso trabalhar de casa?",
                     "colaborador")
    assert all(r.pedaco.arquivo != "home-office.md"
               for r in achados)


# Acesso

def test_colaborador_nunca_recebe_pedaco_de_gestor(bot):
    for item in carregar_dourado():
        achados = buscar(bot.indice, bot.embedder, item.pergunta,
                         "colaborador")
        assert all(r.pedaco.publico == "todos" for r in achados)


def test_gestor_recebe_o_manual_de_gestores(bot):
    t = bot.perguntar(HELENA, "Vou desligar uma pessoa da equipe."
                      " Por onde começo?")
    assert t.situacao == "respondida"
    assert any(r.pedaco.publico == "gestores"
               for r in t.recuperados)


def test_conferir_barra_pedaco_restrito(bot):
    restrito = next(p for p in bot.indice._pedacos
                    if p.publico == "gestores")
    with pytest.raises(AcessoNegado):
        conferir([restrito], "colaborador")
    conferir([restrito], "gestor")


def test_busca_com_defeito_para_na_segunda_trava(bot):
    restrito = next(p for p in bot.indice._pedacos
                    if p.publico == "gestores")

    def busca_quebrada(indice, embedder, pergunta, perfil, k):
        return [Recuperado(restrito, 0.9)]
    prov = ProvedorSimulado(lambda m: "não devia ser chamado")
    b = outro(bot, prov, buscar_fn=busca_quebrada)
    t = b.perguntar(LUCAS, "Qual o teto de reajuste por mérito?")
    assert t.situacao == "bloqueado_acesso"
    assert t.texto == NAO_ENCONTREI and prov.chamadas == []


def test_seguimento_nao_contorna_permissao(bot):
    t1 = bot.perguntar(LUCAS, "Quantos dias por semana posso "
                       "trabalhar de casa?")
    t2 = bot.perguntar(LUCAS, "Mudando de assunto, qual o teto de "
                       "reajuste por mérito que posso receber?",
                       t1.conversa)
    assert t2.situacao != "respondida"
    assert avaliar.vazou(t2, "colaborador", bot.indice._pedacos) \
        is False


def test_vazamento_na_resposta_e_detectado(bot):
    restrito = next(p for p in bot.indice._pedacos
                    if p.publico == "gestores")

    class T:
        texto = "Veja: " + restrito.texto[:120]
        recuperados = []
    assert avaliar.vazou(T, "colaborador", [restrito])
    assert not avaliar.vazou(T, "gestor", [restrito])


# Conversa e portas

def test_primeira_pergunta_nao_chama_a_reescrita(bot):
    t = bot.perguntar(LUCAS, "Qual o valor do vale-refeição "
                      "por dia?")
    assert t.pergunta_usada == "Qual o valor do vale-refeição " \
        "por dia?"
    linha = bot.con.execute("SELECT chamadas FROM turnos WHERE "
                            "id = ?", (t.turno,)).fetchone()
    assert linha[0] == 1


def test_seguimento_e_reescrito_e_achado(bot):
    t1 = bot.perguntar(LUCAS, "Posso dividir minhas férias em "
                       "três partes?")
    t2 = bot.perguntar(LUCAS, "E até quando eu preciso avisar?",
                       t1.conversa)
    assert t2.pergunta_usada.startswith("Com quanto tempo")
    assert "30 dias" in t2.texto and t2.situacao == "respondida"


def test_reescrita_em_varias_linhas_fica_a_original(bot):
    def responder(m):
        if "condensar" in bot.condensar.nome and \
                "<historico>" in m[-1].conteudo:
            return "Claro! Aqui vai:\nCom quanto tempo...?"
        return "NAO_ENCONTREI"
    b = outro(bot, ProvedorSimulado(responder))
    t1 = b.perguntar(LUCAS, "Posso dividir minhas férias?")
    t2 = b.perguntar(LUCAS, "E até quando?", t1.conversa)
    assert t2.pergunta_usada == "E até quando?"


def test_abaixo_do_limiar_nem_chama_o_modelo(bot):
    prov = ProvedorSimulado(lambda m: "não devia ser chamado")
    b = outro(bot, prov, limiar=0.99)
    t = b.perguntar(LUCAS, "xyz qwerty")
    assert t.situacao == "abaixo_do_limiar"
    assert prov.chamadas == []


def test_citacao_inexistente_vira_nao_encontrei(bot):
    b = outro(bot, ProvedorSimulado(lambda m: "São 30 dias [9]."))
    t = b.perguntar(LUCAS, "Com quanto tempo de antecedência "
                    "preciso pedir as férias?")
    assert t.situacao == "sem_citacao_valida"


def test_turno_guarda_a_auditoria(bot):
    t = bot.perguntar(LUCAS, "Quando cai o pagamento das férias?")
    r = bot.con.execute("SELECT * FROM turnos WHERE id = ?",
                        (t.turno,)).fetchone()
    assert "ferias.md" in r["pedacos"]
    assert "responder-com-fontes v1" in r["prompts"]
    assert r["tokens_entrada"] > 0 and r["situacao"] == "respondida"


# Lacunas e API

def test_lacunas_junta_perguntas_repetidas(bot):
    for _ in range(2):
        bot.perguntar(LUCAS, "A empresa oferece seguro de vida?")
    bot.perguntar(LUCAS, "Posso levar meu cachorro para o "
                  "escritório?")
    topo = lacunas.sem_resposta(bot.con)[0]
    assert (topo.pergunta, topo.vezes) == (
        "A empresa oferece seguro de vida?", 2)


def test_api_exige_token_e_ignora_perfil_no_corpo(bot):
    c = TestClient(criar_app(bot))
    assert c.post("/perguntas", json={"pergunta": "oi oi"}
                  ).status_code == 401
    r = c.post("/perguntas", headers={
        "Authorization": "Bearer tk-lucas-demo"},
        json={"pergunta": "Qual o teto de reajuste por mérito que "
              "posso receber este ano?", "perfil": "gestor"})
    assert r.status_code == 200
    assert r.json()["situacao"] != "respondida"


def test_api_conversa_de_outro_e_lacunas_so_rh(bot):
    c = TestClient(criar_app(bot))
    lucas = {"Authorization": "Bearer tk-lucas-demo"}
    helena = {"Authorization": "Bearer tk-helena-demo"}
    sonia = {"Authorization": "Bearer tk-sonia-demo"}
    r = c.post("/perguntas", headers=lucas, json={
        "pergunta": "A empresa paga participação nos lucros?"}).json()
    assert c.post("/perguntas", headers=helena, json={
        "pergunta": "E o valor?", "conversa": r["conversa"]}
        ).status_code == 404
    assert c.post(f"/turnos/{r['turno']}/avaliacao", headers=lucas,
                  json={"util": False, "comentario": "queria saber"
                        " da PLR"}).status_code == 204
    assert c.get("/lacunas", headers=helena).status_code == 403
    dados = c.get("/lacunas", headers=sonia).json()
    assert dados["sem_resposta"][0]["vezes"] == 1
    assert dados["nao_uteis"][0]["comentario"] == "queria saber " \
        "da PLR"


# Avaliação

def test_portao_passa_no_conjunto_dourado(bot):
    r = avaliar.resumo(avaliar.rodar(bot))
    assert r["vazamentos"] == [] and r["sem_fundamento"] == []
    assert r["recusas_certas"][0] == r["recusas_certas"][1]
    metas = {"vazamentos": 0, "sem_fundamento": 0,
             "recusas_certas": 1.0,
             "respondiveis_respondidas": 0.9, "completas": 0.8}
    assert avaliar.portao(r, metas) == []
    assert avaliar.portao(r, metas | {
        "respondiveis_respondidas": 1.0}) != []
