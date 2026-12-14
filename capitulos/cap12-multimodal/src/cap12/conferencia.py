"""Decide o destino de um documento lido, venha a leitura de um
modelo multimodal ou de OCR. O modelo lê; quem decide é o código.

  lancar      tudo conferido
  conciliar   comprovante: vai para a conciliação com o extrato
  revisao     alguma conferência falhou
  encaminhar  não é nota, boleto nem comprovante
"""
import re
from datetime import date
from decimal import Decimal, InvalidOperation

from .empresas import AURORA
from .modelos import DocumentoLido
from .validadores import (cnpj_valido, ler_chave,
                          ler_linha_digitavel, limpar_cnpj)


def _decimal(texto: str | None) -> Decimal | None:
    try:
        valor = Decimal(texto) if texto else None
    except InvalidOperation:
        return None
    return valor if valor is not None and valor > 0 else None


def _nota(d: DocumentoLido, motivos: list[str]) -> None:
    k = ler_chave(d.chave_acesso or "")
    if k is None:
        motivos.append("chave de acesso não confere")
        return
    if limpar_cnpj(d.emitente_cnpj or "") != k.cnpj:
        motivos.append("CNPJ do emitente diferente do da chave")
    if not cnpj_valido(k.cnpj):
        motivos.append("CNPJ da chave é inválido")
    if re.sub(r"\D", "", d.numero or "").lstrip("0") != \
            str(k.numero):
        motivos.append("número da nota diferente do da chave")
    if d.data is None or f"{d.data:%y%m}" != k.ano_mes:
        motivos.append("mês de emissão diferente do da chave")
    if limpar_cnpj(d.destinatario_cnpj or "") != AURORA:
        motivos.append("destinatário não é a Aurora")


def _boleto(d: DocumentoLido, valor: Decimal | None,
            hoje: date, motivos: list[str]) -> None:
    b = ler_linha_digitavel(d.linha_digitavel or "", hoje)
    if b is None:
        motivos.append("linha digitável não confere")
        return
    if valor is not None and valor != b.valor:
        motivos.append(f"valor impresso {valor} diferente do "
                       f"valor no código de barras {b.valor}")
    if d.vencimento != b.vencimento:
        motivos.append("vencimento impresso diferente do "
                       "vencimento no código de barras")
    if d.emitente_cnpj and not cnpj_valido(d.emitente_cnpj):
        motivos.append("CNPJ do beneficiário é inválido")


def conferir(d: DocumentoLido,
             hoje: date) -> tuple[str, list[str]]:
    if d.tipo == "outro" and d.legibilidade == "ruim":
        return "revisao", ["documento ilegível"]
    if d.tipo == "outro":
        return "encaminhar", ["não é nota, boleto nem "
                              "comprovante"]
    motivos: list[str] = []
    if d.legibilidade != "boa":
        motivos.append(f"legibilidade {d.legibilidade}")
    valor = _decimal(d.valor)
    if valor is None:
        motivos.append("valor ausente ou ilegível")
    if d.tipo == "nota_fiscal":
        _nota(d, motivos)
    elif d.tipo == "boleto":
        _boleto(d, valor, hoje, motivos)
    elif d.data is None:
        motivos.append("comprovante sem data")
    if motivos:
        return "revisao", motivos
    return ("conciliar" if d.tipo == "comprovante"
            else "lancar"), []
