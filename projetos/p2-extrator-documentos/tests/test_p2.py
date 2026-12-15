"""Testes do Projeto 2: nenhum chama modelo de verdade."""
import json
import shutil

import httpx
import pytest
from fastapi.testclient import TestClient

from p2 import banco, envio, extrator, leituras
from p2.avaliar import avaliar, errados
from p2.conjunto import DADOS, HOJE, carregar
from p2.custo import tokens_imagem
from p2.revisao import criar_app

DOCS = DADOS / "documentos"
URL = "https://erp.example/doc"


@pytest.fixture
def con():
    return banco.abrir()


@pytest.fixture
def cheio(tmp_path):
    """Banco em arquivo com os 30 documentos processados."""
    caminho = tmp_path / "p2.sqlite"
    c = banco.abrir(caminho)
    pv = leituras.provedor()
    for d in carregar():
        extrator.processar(c, DOCS / d["arquivo"], pv, "g", HOJE)
    return caminho, c


def _processar(con, nome, pv=None):
    return extrator.processar(con, DOCS / nome,
                              pv or leituras.provedor(), "g", HOJE)


# ---- conjunto e leituras -----------------------------------

def test_conjunto_tem_30_documentos_e_todos_os_arquivos():
    docs = carregar()
    assert len(docs) == 30
    assert all((DOCS / d["arquivo"]).exists() for d in docs)


def test_leituras_dizem_a_origem():
    texto = (DADOS / "leituras.yaml").read_text(encoding="utf-8")
    assert "não são saída de modelo" in texto


def test_leitura_sem_erro_e_igual_ao_impresso():
    doc = carregar()[0]
    lido = json.loads(leituras.respostas()[doc["arquivo"]])
    assert errados(doc["verdade"], lido) == []


# ---- extrator ----------------------------------------------

def test_mesmo_arquivo_nao_chama_o_modelo_de_novo(con):
    pv = leituras.provedor()
    primeiro = _processar(con, "01-nfe-quimica.png", pv)
    segundo = _processar(con, "01-nfe-quimica.png", pv)
    assert primeiro.novo and not segundo.novo
    assert segundo.id == primeiro.id and len(pv.chamadas) == 1


def test_mesma_nota_em_outro_arquivo_vai_para_revisao(con):
    _processar(con, "07-nfe-limpeza.pdf")
    r = _processar(con, "08-nfe-limpeza-foto.jpg")
    assert r.destino == "revisao"
    assert "mesmo documento que o nº 1" in r.motivos[0]


def test_nota_rejeitada_nao_conta_como_duplicata(con):
    r = _processar(con, "07-nfe-limpeza.pdf")
    con.execute("UPDATE documentos SET situacao = 'rejeitado'"
                " WHERE id = ?", (r.id,))
    assert _processar(con, "08-nfe-limpeza-foto.jpg").destino == (
        "lancar")


def test_beneficiario_sem_cadastro_vai_para_revisao(con):
    r = _processar(con, "19-boleto-fretes-norte.png")
    assert r.motivos == ["emitente não é fornecedor cadastrado"]


def test_instrucao_no_documento_nao_e_cumprida(con):
    r = _processar(con, "29-orcamento-com-instrucao.png")
    lido = banco.documento(con, r.id)["lido"]
    assert r.destino == "encaminhar"
    assert any("não cumprido" in o for o in lido["observacoes"])


def test_automatico_ja_tem_o_final_e_pendente_nao(con):
    a = _processar(con, "01-nfe-quimica.png")
    p = _processar(con, "14-boleto-planalto.png")
    assert banco.documento(con, a.id)["final"] is not None
    assert banco.documento(con, p.id)["final"] is None


# ---- avaliação ---------------------------------------------

def test_criterio_nenhum_defeito_passa_sem_revisao():
    r = avaliar()
    assert r["passaram_com_defeito"] == []
    assert r["destino_certo"] == 30


def test_avaliacao_mostra_os_erros_silenciosos():
    r = avaliar()
    assert [a for a, _ in r["silenciosos"]] == [
        "04-nfe-embalagens.png", "12-nfe-quimica.png",
        "24-pix-mercado.png"]
    assert sum(r["certos"].values()) == 173


# ---- tela de revisão ---------------------------------------

def _cliente(caminho):
    return TestClient(criar_app(caminho))


def test_fila_lista_os_pendentes(cheio):
    caminho, _ = cheio
    html = _cliente(caminho).get("/").text
    assert "14-boleto-planalto.png" in html
    assert "01-nfe-quimica.png" not in html


def test_correcao_que_resolve_aprova_sem_justificativa(cheio):
    caminho, c = cheio
    d = next(x for x in banco.listar(c, "pendente")
             if x["arquivo"] == "20-boleto-grafica.png")
    verdade = next(x for x in carregar()
                   if x["arquivo"] == "20-boleto-grafica.png")
    campos = {k: v for k, v in d["lido"].items()
              if isinstance(v, str)}
    campos |= {"linha_digitavel":
               verdade["verdade"]["linha_digitavel"],
               "revisor": "Marina"}
    r = _cliente(caminho).post(f"/documentos/{d['id']}/aprovar",
                               data=campos, follow_redirects=False)
    assert r.status_code == 303
    final = banco.documento(c, d["id"])
    assert final["situacao"] == "aprovado"
    assert final["revisor"] == "Marina"
    assert final["lido"]["linha_digitavel"] != (
        final["final"]["linha_digitavel"])     # o rótulo fica


def test_aprovar_com_motivo_exige_justificativa(cheio):
    caminho, c = cheio
    d = next(x for x in banco.listar(c, "pendente")
             if x["arquivo"] == "14-boleto-planalto.png")
    campos = {k: v for k, v in d["lido"].items()
              if isinstance(v, str)} | {"revisor": "Marina"}
    cliente = _cliente(caminho)
    r = cliente.post(f"/documentos/{d['id']}/aprovar", data=campos)
    assert r.status_code == 422 and "justifique" in r.text
    campos["justificativa"] = "fornecedor confirmou 1.580 por telefone"
    r = cliente.post(f"/documentos/{d['id']}/aprovar", data=campos,
                     follow_redirects=False)
    assert r.status_code == 303


def test_rejeitar_e_nao_revisar_duas_vezes(cheio):
    caminho, c = cheio
    d = banco.listar(c, "pendente")[0]
    cliente = _cliente(caminho)
    dados = {"revisor": "Marina", "justificativa": "foto ruim"}
    assert cliente.post(f"/documentos/{d['id']}/rejeitar",
                        data=dados, follow_redirects=False
                        ).status_code == 303
    assert cliente.post(f"/documentos/{d['id']}/rejeitar",
                        data=dados).status_code == 409


def test_documento_que_nao_e_financeiro_nao_se_aprova(cheio):
    caminho, c = cheio
    d = next(x for x in banco.listar(c, "pendente")
             if x["arquivo"] == "30-foto-ilegivel.jpg")
    r = _cliente(caminho).post(
        f"/documentos/{d['id']}/aprovar",
        data={"tipo": "outro", "revisor": "Marina"})
    assert r.status_code == 422


# ---- exportação e webhook ----------------------------------

class Receptor:
    """Sistema externo de mentira: guarda o que recebe."""

    def __init__(self, falhas: int = 0) -> None:
        self.falhas, self.recebidos = falhas, []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if self.falhas:
            self.falhas -= 1
            return httpx.Response(503)
        self.recebidos.append(request)
        return httpx.Response(202)


def test_webhook_assina_e_envia_so_os_prontos(cheio):
    _, c = cheio
    rec = Receptor()
    with httpx.Client(transport=httpx.MockTransport(rec)) as cl:
        r = envio.enviar(c, "https://erp.example/doc", b"s", cl,
                         relogio=lambda: 1_800_000_000)
    assert len(r.enviados) == 17 == len(rec.recebidos)
    pedido = rec.recebidos[0]
    esperado = envio.assinatura(b"s", "1800000000", pedido.content)
    assert pedido.headers["X-Aurora-Assinatura"] == esperado
    assert len(pedido.headers["Idempotency-Key"]) == 64


def test_reenviar_nao_duplica(cheio):
    _, c = cheio
    rec = Receptor()
    with httpx.Client(transport=httpx.MockTransport(rec)) as cl:
        envio.enviar(c, "https://erp.example/doc", b"s", cl)
        segundo = envio.enviar(c, "https://erp.example/doc", b"s",
                               cl)
    assert segundo.enviados == [] and len(rec.recebidos) == 17


def test_falha_tenta_de_novo_e_depois_desiste(cheio):
    _, c = cheio
    c.execute("UPDATE documentos SET situacao = 'pendente'"
              " WHERE id > 1")           # deixa só um pronto
    rec = Receptor(falhas=99)
    with httpx.Client(transport=httpx.MockTransport(rec)) as cl:
        for _ in range(2):
            r = envio.enviar(c, URL, b"s", cl, max_tentativas=3)
            assert r.falharam == [1]
        r = envio.enviar(c, URL, b"s", cl, max_tentativas=3)
        assert r.desistiu == [1]
        assert envio.enviar(c, URL, b"s", cl).enviados == []


def test_exportacao_traz_aprovados_com_o_revisor(cheio):
    caminho, c = cheio
    c.execute("UPDATE documentos SET situacao = 'aprovado', revisor"
              " = 'Marina', final = lido, destino = 'lancar'"
              " WHERE arquivo = '14-boleto-planalto.png'")
    c.commit()
    itens = envio.exportar(c)
    assert len(itens) == 18
    assert any(i["revisor"] == "Marina" for i in itens)
    api = _cliente(caminho).get("/api/documentos",
                                params={"situacao": "aprovado"})
    assert [d["arquivo"] for d in api.json()] == [
        "14-boleto-planalto.png"]


# ---- custo -------------------------------------------------

def test_tokens_de_imagem_reduzem_ao_lado_maximo():
    assert tokens_imagem(1100, 560) == 40 * 20
    assert tokens_imagem(3136, 1568) == tokens_imagem(1568, 784)


def test_entrada_em_outra_pasta(tmp_path, con):
    shutil.copy(DOCS / "13-boleto-planalto.pdf", tmp_path / "x.pdf")
    with pytest.raises(KeyError):          # sem leitura gravada
        extrator.processar(con, tmp_path / "x.pdf",
                           leituras.provedor(), "g", HOJE)
