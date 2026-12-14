"""Conferências que não dependem de modelo nenhum.

Chave de acesso, CNPJ e linha digitável têm dígitos verificadores.
Se a leitura trocou um caractere, a conta não fecha. É a forma
mais barata de pegar erro de leitura, seja de OCR, seja de modelo.
"""
import re
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

PESOS_CNPJ = (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)


def _valor(c: str) -> int:
    """Código ASCII menos 48: 0 vale 0 e A vale 17."""
    return ord(c) - 48


def _dv_cnpj(base: str) -> str:
    soma = sum(_valor(c) * p
               for c, p in zip(base, PESOS_CNPJ[-len(base):]))
    resto = soma % 11
    return "0" if resto < 2 else str(11 - resto)


def limpar_cnpj(texto: str) -> str:
    return re.sub(r"[./-]", "", texto.strip().upper())


def cnpj_valido(texto: str) -> bool:
    """Aceita o CNPJ numérico e o alfanumérico (de 2026)."""
    c = limpar_cnpj(texto)
    if not re.fullmatch(r"[0-9A-Z]{12}[0-9]{2}", c):
        return False
    if len(set(c)) == 1:
        return False
    dv1 = _dv_cnpj(c[:12])
    return c[12:] == dv1 + _dv_cnpj(c[:12] + dv1)


@dataclass(frozen=True)
class Chave:
    uf: str
    ano_mes: str        # AAMM
    cnpj: str
    modelo: str         # 55 = NF-e, 65 = NFC-e
    serie: int
    numero: int
    emissao: str        # tipo de emissão
    codigo: str
    dv: str


def dv_chave(base: str) -> str:
    soma = 0
    for i, c in enumerate(reversed(base)):
        soma += _valor(c) * (2 + i % 8)
    resto = soma % 11
    return "0" if resto < 2 else str(11 - resto)


def ler_chave(texto: str) -> Chave | None:
    """Decompõe a chave de 44 posições; None se não fechar."""
    c = re.sub(r"\s", "", texto).upper()
    if not re.fullmatch(r"[0-9]{6}[0-9A-Z]{12}[0-9]{26}", c):
        return None
    if dv_chave(c[:43]) != c[43]:
        return None
    return Chave(c[0:2], c[2:6], c[6:20], c[20:22],
                 int(c[22:25]), int(c[25:34]), c[34], c[35:43],
                 c[43])


# Boleto: código de barras de 44 posições e linha digitável.

def _dv_mod10(numero: str) -> str:
    soma = 0
    for i, c in enumerate(reversed(numero)):
        produto = int(c) * (2 if i % 2 == 0 else 1)
        soma += produto // 10 + produto % 10
    return str((10 - soma % 10) % 10)


def _dv_mod11_barras(codigo43: str) -> str:
    soma = 0
    for i, c in enumerate(reversed(codigo43)):
        soma += int(c) * (2 + i % 8)
    dv = 11 - soma % 11
    return "1" if dv in (0, 10, 11) else str(dv)


BASE_ANTIGA = date(1997, 10, 7)
BASE_NOVA = date(2025, 2, 22)   # fator volta a 1000 nesta data


def vencimento(fator: int, perto_de: date) -> date | None:
    """O fator se repete por ciclo; fica a data mais próxima."""
    if fator == 0:
        return None
    candidatas = [BASE_ANTIGA + timedelta(days=fator)]
    if fator >= 1000:
        candidatas.append(
            BASE_NOVA + timedelta(days=fator - 1000))
    return min(candidatas,
               key=lambda d: abs(d - perto_de))


@dataclass(frozen=True)
class Boleto:
    banco: str
    vencimento: date | None
    valor: Decimal
    codigo_de_barras: str


def ler_linha_digitavel(texto: str, hoje: date) -> Boleto | None:
    """Confere os quatro dígitos verificadores; None se falhar."""
    n = re.sub(r"\D", "", texto)
    if len(n) != 47:
        return None
    campos = [n[0:10], n[10:21], n[21:32]]
    for campo in campos:
        if _dv_mod10(campo[:-1]) != campo[-1]:
            return None
    livre = n[4:9] + n[10:20] + n[21:31]
    barras = n[0:4] + n[32] + n[33:47] + livre
    if _dv_mod11_barras(barras[:4] + barras[5:]) != barras[4]:
        return None
    return Boleto(n[0:3], vencimento(int(n[33:37]), hoje),
                  Decimal(n[37:47]).scaleb(-2), barras)
