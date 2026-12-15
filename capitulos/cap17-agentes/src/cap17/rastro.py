"""Uso: python -m cap17.rastro rastros/email.jsonl

Mostra o rastro de um atendimento, uma linha por ação.
"""
import json
import sys
from pathlib import Path


def principal() -> None:
    linhas = Path(sys.argv[1]).read_text(encoding="utf-8")
    for linha in linhas.splitlines():
        e = json.loads(linha)
        if "fim" in e:
            print(f"fim: {e['fim']} ({e['passos']} passos,"
                  f" {e['tokens']} tokens)")
        elif "texto_solto" in e:
            print(f"{e['passo']:>2}  texto solto, sem ferramenta")
        else:
            marca = "ERRO" if e["erro"] else "ok"
            print(f"{e['passo']:>2}  {e['ferramenta']:<20}"
                  f" {marca:<4} {e['tokens']:>6} tokens"
                  f"  {e['resultado'][:20]}")


if __name__ == "__main__":
    principal()
