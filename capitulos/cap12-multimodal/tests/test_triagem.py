"""Validadores, conferência e triagem com as leituras gravadas."""
import json
from datetime import date
from pathlib import Path

import pytest
import yaml
from aurora_ia import ProvedorSimulado, Resposta

from cap12 import empresas as e
from cap12.conferencia import conferir
from cap12.gravacoes import provedor_gravado
from cap12.modelos import DocumentoLido
from cap12.ocr import ler
from cap12.sinteticos import chave, cnpj, linha_digitavel
from cap12.triagem import ESQUEMA, PROMPT, triar
from cap12.validadores import (cnpj_valido, ler_chave,
                               ler_linha_digitavel, vencimento)

DOCS = (Path(__file__).resolve().parents[1] / "dados"
        / "documentos")
HOJE = date(2026, 12, 14)


def test_cnpj_do_exemplo_da_receita():
    assert cnpj("12ABC34501DE") == "12ABC34501DE35"
    assert cnpj_valido("12.ABC.345/01DE-35")
    assert not cnpj_valido("12.ABC.345/01DE-36")


@pytest.mark.parametrize("numero", [
    "11.222.333/0001-81", "00.000.000/0001-91"])
def test_cnpj_numerico_continua_valendo(numero):
    assert cnpj_valido(numero)


def test_cnpj_repetido_e_minusculo():
    assert not cnpj_valido("00.000.000/0000-00")
    assert cnpj_valido("12.abc.345/01de-35")


def test_chave_decomposta_e_um_caractere_trocado():
    k = chave("52", "2612", e.QUIMICA_CERRADO, 4521)
    lida = ler_chave(k)
    assert (lida.uf, lida.ano_mes, lida.numero, lida.modelo) == \
        ("52", "2612", 4521, "55")
    for i in range(43):
        trocado = "0" if k[i] != "0" else "1"
        assert ler_chave(k[:i] + trocado + k[i + 1:]) is None


def test_chave_com_cnpj_alfanumerico():
    k = chave("53", "2612", e.PAPELARIA_NOVA_ERA, 77)
    assert ler_chave(k).cnpj == "12ABC34501DE35"


def test_linha_digitavel_ida_e_volta():
    linha = linha_digitavel("999", date(2026, 12, 22), 158000,
                            "9" * 25)
    b = ler_linha_digitavel(linha, HOJE)
    assert b.vencimento == date(2026, 12, 22)
    assert str(b.valor) == "1580.00"
    assert ler_linha_digitavel(linha.replace("1580", "1850"),
                               HOJE) is None


def test_fator_de_vencimento_reiniciado():
    assert vencimento(1000, date(2025, 3, 1)) == date(2025, 2, 22)
    assert vencimento(1000, date(2000, 7, 1)) == date(2000, 7, 3)
    assert vencimento(0, HOJE) is None


ESPERADO = {
    "01": ("lancar", []),
    "02": ("lancar", []),
    "03": ("conciliar", []),
    "04": ("revisao", ["legibilidade parcial",
                       "chave de acesso não confere"]),
    "05": ("revisao", ["valor impresso 1850.00 diferente do "
                       "valor no código de barras 1580.00"]),
    "06": ("lancar", []),
    "07": ("encaminhar", ["não é nota, boleto nem comprovante"]),
}


@pytest.mark.parametrize("prefixo", sorted(ESPERADO))
def test_destinos_com_gravacoes(prefixo):
    arquivo = next(DOCS.glob(f"{prefixo}-*"))
    t = triar(arquivo, provedor_gravado(PROMPT), "gravado", HOJE)
    assert (t.destino, t.motivos) == ESPERADO[prefixo]


def test_anexo_e_esquema_chegam_ao_provedor():
    p = provedor_gravado(PROMPT)
    triar(DOCS / "02-boleto-frete.pdf", p, "gravado", HOJE)
    anexo = p.chamadas[0][1].anexos[0]
    assert anexo.tipo == "application/pdf"
    assert anexo.dados[:4] == b"%PDF"
    assert p.opcoes[0]["esquema"] == ESQUEMA


def test_formato_nao_aceito_nem_chama_o_modelo(tmp_path):
    a = tmp_path / "nota.docx"
    a.write_bytes(b"x")
    p = ProvedorSimulado()
    assert triar(a, p, "x", HOJE).destino == "revisao"
    assert p.chamadas == []


def test_resposta_fora_do_contrato_vai_para_revisao():
    p = ProvedorSimulado(['{"tipo": "nota"}'])
    t = triar(DOCS / "01-nfe-quimica.png", p, "x", HOJE)
    assert t.destino == "revisao"
    assert "fora do contrato" in t.motivos[0]


def test_corte_vai_para_revisao():
    corte = Resposta(texto='{"tipo": "nota_fi', modelo="x",
                     tokens_entrada=0, tokens_saida=1200,
                     motivo_parada="limite")
    p = ProvedorSimulado([corte])
    t = triar(DOCS / "01-nfe-quimica.png", p, "x", HOJE)
    assert t.motivos == ["resposta interrompida: limite"]


def _nota(**mudancas) -> DocumentoLido:
    gravado = DOCS.parents[3] / "prompts" / "triar-documento" \
        / "gravacoes" / "v1.yaml"
    casos = yaml.safe_load(gravado.read_text(encoding="utf-8"))
    base = json.loads(casos["casos"][0]["resposta"])
    base.update(mudancas)
    return DocumentoLido.model_validate(base)


@pytest.mark.parametrize("mudanca, motivo", [
    ({"destinatario_cnpj": e.formatar(e.QUIMICA_CERRADO)},
     "destinatário não é a Aurora"),
    ({"numero": "4512"}, "número da nota diferente do da chave"),
    ({"data": "2026-11-30"},
     "mês de emissão diferente do da chave"),
    ({"emitente_cnpj": e.formatar(e.EMBALAGENS_GOIAS)},
     "CNPJ do emitente diferente do da chave"),
    ({"valor": "0"}, "valor ausente ou ilegível"),
])
def test_conferencias_da_nota(mudanca, motivo):
    destino, motivos = conferir(_nota(**mudanca), HOJE)
    assert destino == "revisao" and motivos == [motivo]


def test_ocr_vazio_vai_para_revisao():
    assert conferir(ler(""), HOJE) == ("revisao",
                                       ["documento ilegível"])
