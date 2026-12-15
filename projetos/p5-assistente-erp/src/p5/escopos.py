"""Escopos e perfis: quem pode receber qual token.

O capítulo 19 publica dois escopos. O projeto acrescenta um
terceiro, financeiro:ler, para a ferramenta de títulos, e uma
regra na emissão: o token nunca leva escopo que o papel do
usuário não tem. O cap19 guarda os escopos em dicionários do
módulo; registrar() os estende na partida, antes de criar o
servidor.
"""
from pathlib import Path

import yaml
from cap11.usuarios import USUARIOS
from cap19 import credenciais, servidor

DADOS = Path(__file__).resolve().parents[2] / "dados"
LER, SOLICITAR = servidor.LER, servidor.SOLICITAR
FINANCEIRO = "financeiro:ler"


def registrar() -> None:
    credenciais.ESCOPOS[FINANCEIRO] = "consultar títulos a receber"
    servidor.ESCOPO_DA_FERRAMENTA["consultar_titulos"] = FINANCEIRO


def perfis() -> dict[str, list[str]]:
    return yaml.safe_load((DADOS / "perfis.yaml")
                          .read_text(encoding="utf-8"))


class EscopoNegado(Exception):
    pass


def emitir(cred: credenciais.Credenciais, login: str,
           cliente: str, escopos: list[str],
           dias: int = 7) -> str:
    if login not in USUARIOS:
        raise EscopoNegado(f"usuário desconhecido: {login}")
    permitidos = set(perfis()[USUARIOS[login].papel])
    if extra := set(escopos) - permitidos:
        raise EscopoNegado(f"{login} não pode receber "
                           f"{', '.join(sorted(extra))}")
    return cred.emitir(login, cliente, escopos, dias)
