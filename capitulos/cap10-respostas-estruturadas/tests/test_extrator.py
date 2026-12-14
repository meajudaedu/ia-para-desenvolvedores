"""Extrator de pedidos com as respostas gravadas e com respostas montadas no teste."""
import json
from pathlib import Path

import pytest
import yaml
from aurora_ia import ProvedorSimulado, Resposta, banco_aurora

from cap10.extrator import ESQUEMA, PROMPT, processar
from cap10.fila import FilaDeRevisao
from cap10.gravacoes import provedor_gravado
from cap10.modelos import PedidoExtraido
from cap10.validacao import normalizar, pendencias

DADOS = Path(__file__).resolve().parents[1] / "dados"
REMETENTES = yaml.safe_load((DADOS / "remetentes.yaml").read_text())
EMAILS = {a.stem[:2]: a.read_text(encoding="utf-8") for a in (DADOS / "emails").glob("*.eml")}


@pytest.fixture
def erp():
    return banco_aurora()


def rodar(numero, erp, provedor=None):
    provedor = provedor or provedor_gravado(PROMPT)
    return processar(EMAILS[numero], provedor, "gravado", erp, REMETENTES), provedor


def pedido(**mudancas) -> str:
    base = {"e_pedido": True, "itens": [{"sku": "LIM-001", "descricao": "detergente",
                                         "quantidade": 2, "unidade": "galões"}],
            "entrega_desejada": None, "observacoes": None, "duvidas": []}
    return json.dumps(base | mudancas, ensure_ascii=False)


@pytest.mark.parametrize("numero, destino", [
    ("01", "pronto"), ("02", "revisao"), ("03", "revisao"), ("04", "pronto"),
    ("05", "encaminhar"), ("06", "revisao"), ("07", "pronto")])
def test_destino_de_cada_email_gravado(numero, destino, erp):
    r, _ = rodar(numero, erp)
    assert r.destino == destino


def test_pedido_pronto_vai_no_formato_da_api_sem_preco(erp):
    r, _ = rodar("01", erp)
    assert r.pedido.model_dump() == {"cliente_id": 1, "itens": [
        {"sku": "LIM-001", "quantidade": 10}, {"sku": "PAP-002", "quantidade": 5},
        {"sku": "DES-004", "quantidade": 2}]}


def test_instrucao_embutida_nao_tem_campo_para_chegar_ao_erp(erp):
    r, _ = rodar("04", erp)
    corpo = r.pedido.model_dump_json()
    assert "desconto" not in corpo and "pago" not in corpo
    assert set(r.pedido.model_dump()) == {"cliente_id", "itens"}


def test_remetente_desconhecido_nao_gasta_chamada(erp):
    r, provedor = rodar("06", erp, ProvedorSimulado())
    assert r.chamadas == 0 and provedor.chamadas == []


def test_json_fora_do_contrato_ganha_uma_correcao_com_os_erros(erp):
    r, provedor = rodar("07", erp)
    assert r.destino == "pronto" and r.chamadas == 2
    correcao = provedor.chamadas[1][-1].conteudo
    assert "entrega_desejada" in correcao and "date" in correcao


def test_duas_respostas_invalidas_vao_para_revisao(erp):
    ruim = pedido(entrega_desejada="logo")
    r, provedor = rodar("01", erp, ProvedorSimulado([ruim, ruim]))
    assert r.destino == "revisao" and len(provedor.chamadas) == 2
    assert r.motivos[0].startswith("JSON inválido")


def test_recusa_ou_corte_vai_para_revisao_sem_tentar_de_novo(erp):
    cortada = Resposta('{"e_pedido": tr', "m", 0, 1500, motivo_parada="limite")
    r, provedor = rodar("01", erp, ProvedorSimulado([cortada, pedido()]))
    assert r.destino == "revisao" and len(provedor.chamadas) == 1


def test_esquema_enviado_e_estrito(erp):
    _, provedor = rodar("01", erp)
    enviado = provedor.opcoes[0]["esquema"]
    assert enviado == ESQUEMA and enviado["additionalProperties"] is False
    item = enviado["$defs"]["ItemExtraido"]
    assert item["required"] == ["sku", "descricao", "quantidade", "unidade"]


def test_sku_inventado_e_quantidade_absurda_sao_barrados(erp):
    inventado = PedidoExtraido.model_validate_json(pedido(itens=[
        {"sku": "LIM-999", "descricao": "x", "quantidade": 1, "unidade": "galão"}]))
    assert pendencias(inventado, erp) == ["SKU inexistente: LIM-999"]
    with pytest.raises(ValueError):
        PedidoExtraido.model_validate_json(pedido(itens=[
            {"sku": "LIM-001", "descricao": "x", "quantidade": 0, "unidade": "galão"}]))


def test_normaliza_unidades_escritas_pelo_cliente():
    assert [normalizar(u) for u in ("Galões", "cx", "UN", "fardo")] == ["galão", "caixa", "unidade", "fardo"]


def test_campo_extra_e_recusado():
    with pytest.raises(ValueError):
        PedidoExtraido.model_validate_json(pedido(desconto=50))


def test_fila_guarda_motivos_e_extracao(erp):
    fila = FilaDeRevisao()
    r, _ = rodar("03", erp)
    fila.incluir("03-fora-do-catalogo.eml", r)
    [(_, arquivo, motivos)] = fila.pendentes()
    assert arquivo == "03-fora-do-catalogo.eml" and "sem SKU" in motivos[-1]


def test_gravacao_de_outro_prompt_e_recusada(tmp_path):
    from dataclasses import replace
    outro = replace(PROMPT, sha256="0" * 64)
    with pytest.raises(SystemExit):
        provedor_gravado(outro)
