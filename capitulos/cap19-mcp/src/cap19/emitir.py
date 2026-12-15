"""Emite um token: python -m cap19.emitir marina erp:ler"""
import argparse
import os
from pathlib import Path

from .credenciais import ESCOPOS, Credenciais
from .servidor import URL


def principal() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("login")
    p.add_argument("escopos", nargs="+", choices=list(ESCOPOS))
    p.add_argument("--cliente", default="cliente-de-teste")
    p.add_argument("--dias", type=int, default=7)
    a = p.parse_args()
    credenciais = Credenciais(
        Path(os.environ.get("AURORA_TOKENS", "tokens.json")),
        recurso=f"{URL}/mcp")
    print(credenciais.emitir(a.login, a.cliente, a.escopos,
                             a.dias))


if __name__ == "__main__":
    principal()
