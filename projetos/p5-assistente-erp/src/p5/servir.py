"""Sobe o servidor do projeto em http://127.0.0.1:8019/mcp.

    uv run python -m p5.servir
    uv run python -m p5.servir --emitir marina erp:ler

Os arquivos ficam em trabalho/ (ou AURORA_P5_PASTA). O token só
aparece uma vez, na emissão; o arquivo guarda o hash.
"""
import argparse

import uvicorn

from . import escopos
from .servidor import do_ambiente


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--emitir", nargs="+", metavar="LOGIN ESCOPO")
    a = p.parse_args()
    app, credenciais, _ = do_ambiente()
    if a.emitir:
        login, *esc = a.emitir
        try:
            print(escopos.emitir(credenciais, login, "cli", esc))
        except (escopos.EscopoNegado, ValueError) as e:
            raise SystemExit(f"não emitido: {e}")
        return
    uvicorn.run(app, host="127.0.0.1", port=8019)


if __name__ == "__main__":
    main()
