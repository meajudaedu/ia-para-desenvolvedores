"""Monta chaves e linhas digitáveis válidas para os documentos de
exemplo e para os testes. Nada aqui existe de verdade.
"""
from datetime import date

from .validadores import (BASE_NOVA, _dv_cnpj, _dv_mod10,
                          _dv_mod11_barras, dv_chave)


def cnpj(base12: str) -> str:
    dv1 = _dv_cnpj(base12)
    return base12 + dv1 + _dv_cnpj(base12 + dv1)


def chave(uf: str, ano_mes: str, cnpj14: str, numero: int,
          serie: int = 1, modelo: str = "55",
          codigo: str = "10203040") -> str:
    base = (f"{uf}{ano_mes}{cnpj14}{modelo}{serie:03d}"
            f"{numero:09d}1{codigo}")
    return base + dv_chave(base)


def linha_digitavel(banco: str, vence: date, valor_centavos: int,
                    livre25: str) -> str:
    fator = 1000 + (vence - BASE_NOVA).days
    resto = f"{fator:04d}{valor_centavos:010d}{livre25}"
    dv = _dv_mod11_barras(banco + "9" + resto)
    c1 = banco + "9" + livre25[0:5]
    c2 = livre25[5:15]
    c3 = livre25[15:25]
    campos = [c + _dv_mod10(c) for c in (c1, c2, c3)]
    return (f"{campos[0][:5]}.{campos[0][5:]} "
            f"{campos[1][:5]}.{campos[1][5:]} "
            f"{campos[2][:5]}.{campos[2][5:]} "
            f"{dv} {resto[:14]}")
