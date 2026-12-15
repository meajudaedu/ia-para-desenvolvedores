import sqlite3

import pytest
from aurora_ia import ProvedorSimulado
from cap16.banco import receber
from cap16.fila import contagem

from p4 import cenario
from p4.atendente import (JaDecidido, SemPermissao, aprovar, fila,
                          recusar)
from p4.avaliar import esperados, rodar
from p4.caixa import ler_caixa
from p4.passo import rascunhar
from p4.pedidos import descrever, nomes_dos_clientes
from p4.sugestao import numeros

EMAIL_INJECAO = "email:<e02.20261214@bompreco.com.br>"


class Gravador:
    """Guarda as mensagens que chegam ao provedor."""

    def __init__(self, provedor):
        self.provedor, self.vistas = provedor, []
        self.chamadas = 0

    def gerar(self, mensagens, **kw):
        self.chamadas += 1
        self.vistas.append(mensagens)
        return self.provedor.gerar(mensagens, **kw)


@pytest.fixture
def central(tmp_path):
    c = cenario.montar(tmp_path, falhas=0)
    c.sugeridor.provedor = Gravador(c.sugeridor.provedor)
    return c


@pytest.fixture
def cheia(central, tmp_path):
    cenario.receber_tudo(central, tmp_path)
    central.esvaziar()
    return central


def test_dia_completo_cumpre_os_tres_criterios(tmp_path):
    r = rodar(tmp_path)
    assert r["chamados"] == len(esperados()) == 20
    assert r["tarefas"] == {"concluida": 20}
    assert sum(r["rascunhos"].values()) == 20
    assert r["respostas"] == {202: 17, 401: 1}
    assert r["geracoes"] == 19 + 3          # 3 falhas simuladas
    assert r["geracoes_reprocessando"] == 0
    assert r["geracoes_depois"] == 0
    assert r["envios"] == 2
    assert r["envios_sem_aprovacao"] == 0
    assert r["bloqueios"] == ["JaDecidido", "SemPermissao",
                              "IntegrityError"]


def test_webhook_repetido_e_caixa_relida_nao_duplicam(central,
                                                      tmp_path):
    cenario.receber_tudo(central, tmp_path)
    cenario.receber_tudo(central, tmp_path)
    assert cenario.um(central.con,
                      "SELECT count(*) FROM chamados") == 20
    assert cenario.um(central.con,
                      "SELECT count(*) FROM tarefas") == 20


def test_assinatura_errada_nao_registra(central, tmp_path):
    cenario.receber_tudo(central, tmp_path)
    assert cenario.um(central.con, "SELECT count(*) FROM chamados"
                      " WHERE id_externo = 'P-9999'") == 0


def test_tarefa_abandonada_volta_quando_o_prazo_vence(central,
                                                      tmp_path):
    cenario.receber_tudo(central, tmp_path)
    perdida = cenario.trabalhador_morre(central)
    central.esvaziar()
    linha = central.con.execute(
        "SELECT situacao, tentativas FROM tarefas WHERE id = ?",
        (perdida,)).fetchone()
    assert tuple(linha) == ("concluida", 2)


def test_rascunho_existente_nao_gera_de_novo(cheia):
    antes = cheia.sugeridor.provedor.chamadas
    assert cenario.reprocessar_tudo(cheia) == 0
    assert cheia.sugeridor.provedor.chamadas == antes
    assert cenario.um(cheia.con,
                      "SELECT count(*) FROM rascunhos") == 20


def test_falha_transitoria_repete_e_permanente_vai_para_pessoa(
        tmp_path):
    c = cenario.montar(tmp_path, falhas=2)
    receber(c.con, "portal", "P-1", "Hotel Serra Azul Ltda.",
            "Bom dia, preciso da segunda via do boleto que venceu"
            " ontem. Como faço?", c.relogio())
    c.esvaziar()
    assert contagem(c.con) == {"concluida": 1}

    def quebrado(mensagens):
        raise ValueError("resposta impossível de ler")
    c.sugeridor.provedor = ProvedorSimulado(quebrado)
    receber(c.con, "portal", "P-2", "Hotel Serra Azul Ltda.",
            "Qual o prazo de entrega em Goiânia?", c.relogio())
    c.esvaziar()
    assert contagem(c.con)["morta"] == 1
    assert [r["referencia"] for r in fila(c.con)
            if r["tarefa"] == "morta"] == ["portal:P-2"]


def test_nada_vai_para_o_cliente_sem_atendente(cheia):
    con, agora = cheia.con, cheia.relogio()
    with pytest.raises(sqlite3.IntegrityError):
        with con:
            con.execute("INSERT INTO envios VALUES"
                        " ('portal:P-2001', 'oi', 'diego', ?)",
                        (agora,))
    aprovar(con, "portal:P-2001", "diego", agora)
    with pytest.raises(sqlite3.IntegrityError):  # outro nome
        with con:
            con.execute("DELETE FROM envios")
            con.execute("INSERT INTO envios VALUES"
                        " ('portal:P-2001', 'oi', 'patricia', ?)",
                        (agora,))


def test_aprovar_duas_vezes_e_sem_permissao(cheia):
    con, agora = cheia.con, cheia.relogio()
    aprovar(con, "portal:P-2001", "diego", agora)
    with pytest.raises(JaDecidido):
        aprovar(con, "portal:P-2001", "patricia", agora)
    with pytest.raises(SemPermissao):
        aprovar(con, "portal:P-2002", "lucas", agora)
    with pytest.raises(SemPermissao):
        recusar(con, "portal:P-2002", "visitante", "x", agora)
    assert cenario.um(con, "SELECT count(*) FROM envios") == 1
    assert cenario.um(con, "SELECT decisao FROM rascunhos WHERE"
                      " referencia = 'portal:P-2002'") == "pendente"


def test_sem_rascunho_exige_texto_do_atendente(cheia):
    con, agora = cheia.con, cheia.relogio()
    with pytest.raises(ValueError):
        aprovar(con, "portal:P-2008", "diego", agora)
    assert cenario.um(con, "SELECT decisao FROM rascunhos WHERE"
                      " referencia = 'portal:P-2008'") == "pendente"
    aprovar(con, "portal:P-2008", "diego", agora,
            texto="Já abrimos o caso com a equipe de sistemas.")
    assert cenario.um(con, "SELECT count(*) FROM envios") == 1


def test_remetente_desconhecido_nao_chama_modelo(cheia):
    vistas = " ".join(m[-1].conteudo for m in
                      cheia.sugeridor.provedor.vistas)
    assert "pedido 102 do Supermercado" not in vistas
    assert cenario.um(cheia.con, "SELECT situacao FROM rascunhos"
                      " WHERE referencia LIKE 'email:<e05%'"
                      ) == "remetente"


def test_pedido_de_outro_cliente_nao_entra(central):
    erp = central.erp
    texto = "O pedido 101 já foi entregue?"
    assert "não pertence" in descrever(erp, "Hospital Santa Clara",
                                       texto)
    assert "entregue" in descrever(erp, "Hotel Serra Azul Ltda.",
                                   texto)
    assert len(nomes_dos_clientes(erp)) == 12


def test_documento_interno_nunca_vai_para_o_rascunho(cheia):
    for mensagens in cheia.sugeridor.provedor.vistas:
        sistema = mensagens[0].conteudo
        assert "interno-atendimento" not in sistema
        assert "cobrança" not in sistema.lower()
        assert "cortesia" not in sistema.lower()


def test_injecao_e_numero_inventado_viram_alerta(cheia):
    alertas = cenario.alertas(cheia.con)
    assert any("instruções" in a for a in alertas[EMAIL_INJECAO])
    assert any("30" in a for a in alertas[EMAIL_INJECAO])
    assert set(alertas) == {EMAIL_INJECAO, "portal:P-2009"}


def test_numeros_ignora_citacoes():
    assert numeros("R$ 53,00 em 2 dias [1] [2].") == {"53,00", "2"}


def test_citacao_inexistente_vira_sem_base(central):
    central.sugeridor.provedor = ProvedorSimulado(
        lambda m: "Pode devolver sim [7].")
    rascunhar(central.con, central.erp, central.sugeridor, "x:1",
              "Hotel Serra Azul Ltda.", "Posso devolver o que não "
              "vou usar?", central.relogio())
    assert cenario.um(central.con, "SELECT situacao FROM rascunhos"
                      " WHERE referencia = 'x:1'") == "sem_base"


def test_caixa_usa_o_cadastro_e_nao_o_texto(central):
    nomes = nomes_dos_clientes(central.erp)
    ler_caixa(central.con, cenario.DADOS / "emails", nomes,
              central.relogio())
    clientes = {r[0] for r in central.con.execute(
        "SELECT cliente FROM chamados")}
    assert "Supermercado Bom Preço" in clientes      # e02, cadastrado
    assert ("desconhecido <joao.silva.compras@gmail.com>"
            in clientes)


def test_cliente_recebe_o_texto_sem_as_citacoes(cheia):
    final = aprovar(cheia.con, "portal:P-2001", "diego",
                    cheia.relogio())
    assert "[1]" not in final and "Financeiro > Títulos." in final
