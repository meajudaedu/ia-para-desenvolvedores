"""Emite uma chave de API para uma empresa cliente.

    uv run python -m p6.emitir boreal portal-rh --chaves arq.json

A chave aparece uma vez, na tela; o arquivo guarda só o hash.
"""
import argparse
from pathlib import Path

from .inquilinos import Chaves, carregar


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("empresa")
    a.add_argument("usuario")
    a.add_argument("--chaves", type=Path,
                   default=Path("trabalho/chaves.json"))
    op = a.parse_args()
    if op.empresa not in carregar():
        raise SystemExit(f"empresa desconhecida: {op.empresa}")
    op.chaves.parent.mkdir(parents=True, exist_ok=True)
    print(Chaves(op.chaves).emitir(op.empresa, op.usuario))


if __name__ == "__main__":
    main()
